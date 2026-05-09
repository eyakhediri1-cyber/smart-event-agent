"""
Smart-Event Organizer Agent — FastAPI REST API
Exposes endpoints to trigger the agent pipeline and poll results.
"""

import os
import uuid
import asyncio
import logging
from datetime import datetime
from typing import Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# In-memory job store (replace with Redis/Firestore in production)
JOBS: dict[str, dict[str, Any]] = {}


# ── Models ─────────────────────────────────────────────────────────────────
class RunRequest(BaseModel):
    budget: float = Field(..., gt=0, le=1_000_000, example=5000)
    city: str = Field(..., min_length=2, max_length=60, example="Tunis")

class JobStatus(BaseModel):
    job_id: str
    status: str   # queued | running | completed | failed
    started_at: str | None = None
    finished_at: str | None = None
    duration_seconds: float | None = None
    progress: dict | None = None


# ── Lifespan ───────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Smart-Event API starting up...")
    yield
    logger.info("🛑 Smart-Event API shutting down")


# ── App setup ─────────────────────────────────────────────────────────────
app = FastAPI(
    title="Smart-Event Organizer Agent API",
    description="Autonomous multi-agent system for tech event planning powered by Gemini + Google Cloud",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Background runner ──────────────────────────────────────────────────────
async def run_pipeline_background(job_id: str, budget: float, city: str):
    """Run the full agent pipeline and store result in JOBS."""
    JOBS[job_id]["status"] = "running"
    JOBS[job_id]["started_at"] = datetime.utcnow().isoformat()

    try:
        # Import here to avoid circular imports at module level
        import sys, os
        sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
        from agent.main import run_pipeline

        result = await run_pipeline(budget=budget, city=city, job_id=job_id)
        JOBS[job_id].update({
            "status": "completed",
            "finished_at": result.get("finished_at"),
            "duration_seconds": result.get("duration_seconds"),
            "result": result,
        })
        logger.info("✅ Job %s completed", job_id)
    except Exception as e:
        logger.exception("❌ Job %s failed: %s", job_id, e)
        JOBS[job_id].update({
            "status": "failed",
            "finished_at": datetime.utcnow().isoformat(),
            "error": str(e),
        })


# ── Routes ─────────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def root():
    return """
    <html><head><title>Smart-Event API</title><style>
    body{background:#0a0a1a;color:#fff;font-family:sans-serif;text-align:center;padding:60px}
    h1{font-size:2.5em;background:linear-gradient(135deg,#667eea,#764ba2);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
    a{color:#667eea;text-decoration:none;font-size:1.1em;margin:0 16px}
    </style></head>
    <body>
    <h1>🚀 Smart-Event Organizer Agent</h1>
    <p>Autonomous AI-powered event planning — Gemini + Google Cloud</p>
    <br>
    <a href="/docs">📚 API Docs</a>
    <a href="/health">❤️ Health</a>
    </body></html>
    """


@app.get("/health")
async def health():
    return {"status": "ok", "service": "smart-event-agent", "timestamp": datetime.utcnow().isoformat()}


@app.post("/run", response_model=JobStatus, status_code=202)
async def start_pipeline(req: RunRequest, background_tasks: BackgroundTasks):
    """Trigger the full agent pipeline. Returns a job_id to poll."""
    job_id = str(uuid.uuid4())
    JOBS[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "input": {"budget": req.budget, "city": req.city},
        "created_at": datetime.utcnow().isoformat(),
    }
    background_tasks.add_task(run_pipeline_background, job_id, req.budget, req.city)
    logger.info("📋 Job %s queued — city: %s, budget: $%s", job_id, req.city, req.budget)
    return JOBS[job_id]


@app.get("/status/{job_id}", response_model=JobStatus)
async def get_status(job_id: str):
    """Poll the status of a running job."""
    if job_id not in JOBS:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    job = JOBS[job_id]
    return {
        "job_id": job_id,
        "status": job["status"],
        "started_at": job.get("started_at"),
        "finished_at": job.get("finished_at"),
        "duration_seconds": job.get("duration_seconds"),
        "progress": {"input": job.get("input"), "error": job.get("error")},
    }


@app.get("/result/{job_id}")
async def get_result(job_id: str):
    """Get the full pipeline result for a completed job."""
    if job_id not in JOBS:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    job = JOBS[job_id]
    if job["status"] == "running":
        return JSONResponse({"status": "running", "message": "Pipeline still executing, poll /status"}, 202)
    if job["status"] == "failed":
        raise HTTPException(status_code=500, detail=job.get("error", "Pipeline failed"))
    if job["status"] == "queued":
        return JSONResponse({"status": "queued", "message": "Pipeline not started yet"}, 202)

    result = job.get("result", {})
    # Build a clean summary response
    ep = result.get("planner", {}).get("event_plan", {})
    branding = result.get("content_generator", {}).get("branding", {})
    social = result.get("content_generator", {}).get("social_media", {})
    email = result.get("content_generator", {}).get("email_invite", {})
    logistics_r = result.get("logistics", {})
    exec_r = result.get("executor", {})
    research = result.get("researcher", {})

    return {
        "job_id": job_id,
        "status": "completed",
        "duration_seconds": result.get("duration_seconds"),
        "input": result.get("input"),
        "trends": research.get("trends", []),
        "event": {
            "title": branding.get("event_title"),
            "subtitle": branding.get("subtitle"),
            "theme": ep.get("theme"),
            "format": ep.get("format"),
            "date": ep.get("date"),
            "duration_days": ep.get("duration_days"),
            "city": ep.get("city"),
            "capacity": ep.get("capacity"),
            "budget": ep.get("budget"),
            "target_audience": ep.get("target_audience"),
            "key_topics": ep.get("key_topics", []),
            "why_this_theme": ep.get("why_this_theme"),
            "tagline": ep.get("tagline"),
            "hashtags": branding.get("hashtags", []),
            "short_description": branding.get("short_description"),
            "full_description": branding.get("full_description"),
        },
        "agenda": ep.get("agenda", []),
        "venues": logistics_r.get("venues", []),
        "recommended_venue": logistics_r.get("recommended_venue", {}),
        "budget_breakdown": logistics_r.get("budget_breakdown", {}),
        "social_media": social,
        "email_invite": {
            "subject": email.get("subject"),
            "body_paragraphs": email.get("body_paragraphs", []),
            "cta_text": email.get("cta_text"),
            "html": email.get("html", ""),
        },
        "invitations": {
            "total": exec_r.get("total_guests"),
            "sent": exec_r.get("sent"),
            "failed": exec_r.get("failed"),
            "mode": exec_r.get("mode"),
        },
    }


@app.get("/trends")
async def get_trends():
    """Get trends from the latest completed job."""
    completed = [j for j in JOBS.values() if j.get("status") == "completed"]
    if not completed:
        return {"message": "No completed jobs yet. Run POST /run first.", "trends": []}
    latest = max(completed, key=lambda j: j.get("finished_at", ""))
    trends = latest.get("result", {}).get("researcher", {}).get("trends", [])
    return {"trends": trends, "job_id": latest["job_id"]}


@app.get("/jobs")
async def list_jobs():
    """List all jobs and their statuses."""
    return [
        {"job_id": j["job_id"], "status": j["status"],
         "city": j.get("input", {}).get("city"),
         "budget": j.get("input", {}).get("budget"),
         "created_at": j.get("created_at")}
        for j in JOBS.values()
    ]
