"""
Master Orchestrator — Coordinates all 4 agents in sequence
Runs: Researcher → Planner → Content Generator + Logistics → Executor
Communicates progress via Cloud Pub/Sub and persists everything in Firestore.
"""

import os
import json
import asyncio
import logging
from datetime import datetime
from typing import Any
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s — %(message)s")
logger = logging.getLogger("orchestrator")

# Agent imports
from agent import researcher, planner, content_gen, logistics, executor


def get_firestore_client():
    """Return Firestore client or None if unavailable."""
    if os.getenv("USE_MOCK_GEMINI", "false").upper() == "TRUE":
        return None
    try:
        from google.cloud import firestore
        return firestore.Client(project=os.getenv("GOOGLE_CLOUD_PROJECT"))
    except Exception as e:
        logger.warning("Firestore unavailable (running without persistence): %s", e)
        return None


def publish_event(project_id: str, topic: str, payload: dict) -> None:
    """Fire-and-forget Pub/Sub publish."""
    if not project_id or os.getenv("USE_MOCK_GEMINI", "false").upper() == "TRUE":
        return
    try:
        from google.cloud import pubsub_v1
        publisher = pubsub_v1.PublisherClient()
        topic_path = publisher.topic_path(project_id, topic)
        publisher.publish(topic_path, json.dumps(payload).encode())
    except Exception as e:
        logger.debug("Pub/Sub publish skipped: %s", e)


async def run_pipeline(budget: float, city: str, job_id: str = None) -> dict[str, Any]:
    """
    Full agentic pipeline:
      1. Researcher  — scrape trends
      2. Planner     — select theme & build agenda
      3. Content Gen — create marketing assets
      4. Logistics   — venue + budget breakdown
      5. Executor    — queue & send invitations
    """
    start = datetime.utcnow()
    job_id = job_id or f"job_{int(start.timestamp())}"
    project_id = os.getenv("GOOGLE_CLOUD_PROJECT", "")

    logger.info("=" * 60)
    logger.info("🚀 Smart-Event Organizer Agent — Pipeline Starting")
    logger.info("   Job ID : %s", job_id)
    logger.info("   City   : %s", city)
    logger.info("   Budget : $%s USD", budget)
    logger.info("=" * 60)

    db = get_firestore_client()
    pipeline_result: dict[str, Any] = {
        "job_id": job_id,
        "input": {"budget": budget, "city": city},
        "status": "running",
        "started_at": start.isoformat(),
    }

    # ── 1. RESEARCHER ────────────────────────────────────────────────────────
    logger.info("\n🔍 [1/5] Researcher Agent — Scraping trends...")
    publish_event(project_id, "research-started", {"job_id": job_id, "city": city})
    research_result = await researcher.run(city=city, db=db)
    pipeline_result["researcher"] = research_result
    publish_event(project_id, os.getenv("PUBSUB_TOPIC_RESEARCH_DONE", "research-done"),
                  {"job_id": job_id, "trends_count": len(research_result.get("trends", []))})
    logger.info("   → %d trends identified", len(research_result.get("trends", [])))

    # ── 2. PLANNER ───────────────────────────────────────────────────────────
    logger.info("\n🧩 [2/5] Planner Agent — Selecting theme & building agenda...")
    plan_result = planner.run(research_result=research_result, city=city, budget=budget, db=db)
    pipeline_result["planner"] = plan_result
    publish_event(project_id, os.getenv("PUBSUB_TOPIC_PLAN_DONE", "plan-done"),
                  {"job_id": job_id, "theme": plan_result["event_plan"].get("theme", "")})
    logger.info("   → Theme: %s (%s)", plan_result["event_plan"].get("theme"),
                plan_result["event_plan"].get("format"))

    # ── 3. CONTENT GENERATOR + 4. LOGISTICS (parallel) ───────────────────────
    logger.info("\n✍️  [3/5] Content Generator + [4/5] Logistics Agent (running in parallel)...")
    content_result, logistics_result = await asyncio.gather(
        asyncio.to_thread(content_gen.run, plan_result=plan_result, db=db),
        asyncio.to_thread(logistics.run, plan_result=plan_result, db=db),
    )
    pipeline_result["content_generator"] = content_result
    pipeline_result["logistics"] = logistics_result
    publish_event(project_id, os.getenv("PUBSUB_TOPIC_CONTENT_DONE", "content-done"),
                  {"job_id": job_id, "event_title": content_result["branding"].get("event_title", "")})
    logger.info("   → Title: %s", content_result["branding"].get("event_title"))
    logger.info("   → Venues: %d options in %s", len(logistics_result.get("venues", [])), city)

    # ── 5. EXECUTOR ──────────────────────────────────────────────────────────
    logger.info("\n📩 [5/5] Executor Agent — Sending invitations...")
    exec_result = await asyncio.to_thread(
        executor.run, content_result=content_result, plan_result=plan_result, db=db
    )
    pipeline_result["executor"] = exec_result
    logger.info("   → %d/%d invitations sent", exec_result["sent"], exec_result["total_guests"])

    # ── FINALIZE ─────────────────────────────────────────────────────────────
    finished = datetime.utcnow()
    pipeline_result["status"] = "completed"
    pipeline_result["finished_at"] = finished.isoformat()
    pipeline_result["duration_seconds"] = round((finished - start).total_seconds(), 2)

    # Save master result to Firestore
    if db is not None:
        try:
            db.collection("pipeline_runs").document(job_id).set(pipeline_result)
            logger.info("💾 Full pipeline result saved to Firestore: pipeline_runs/%s", job_id)
        except Exception as e:
            logger.warning("Firestore master save failed: %s", e)

    logger.info("\n" + "=" * 60)
    logger.info("✅ Pipeline Complete in %.1fs", pipeline_result["duration_seconds"])
    logger.info("   Event : %s", content_result["branding"].get("event_title"))
    logger.info("   Date  : %s", plan_result["event_plan"].get("date"))
    logger.info("   Venue : %s", logistics_result.get("recommended_venue", {}).get("name"))
    logger.info("   Mails : %d sent", exec_result["sent"])
    logger.info("=" * 60 + "\n")

    return pipeline_result


def print_summary(result: dict) -> None:
    """Print a beautiful CLI summary of the pipeline result."""
    ep = result.get("planner", {}).get("event_plan", {})
    branding = result.get("content_generator", {}).get("branding", {})
    logistics_r = result.get("logistics", {})
    exec_r = result.get("executor", {})
    social = result.get("content_generator", {}).get("social_media", {})

    print("\n" + "🌟" * 30)
    print(f"\n  EVENT: {branding.get('event_title', 'N/A')}")
    print(f"  {branding.get('subtitle', '')}")
    print(f"\n  📅 Date     : {ep.get('date')} ({ep.get('duration_days')} day(s))")
    print(f"  📍 City     : {ep.get('city')}")
    print(f"  🎯 Format   : {ep.get('format', '').upper()}")
    print(f"  👥 Capacity : {ep.get('capacity')} attendees")
    print(f"  💰 Budget   : ${ep.get('budget'):,.0f} USD")

    print(f"\n  🏆 Theme: {ep.get('theme')}")
    print(f"  🎯 Audience: {ep.get('target_audience')}")
    print(f"  🏷️  Tags: {' '.join(branding.get('hashtags', []))}")

    venue = logistics_r.get("recommended_venue", {})
    if venue:
        print(f"\n  🏛️  Recommended Venue: {venue.get('name')}")
        print(f"     {venue.get('address')}")
        print(f"     Capacity: {venue.get('capacity')} | Cost/day: ${venue.get('cost_per_day_usd')}")

    budget_r = logistics_r.get("budget_breakdown", {})
    if budget_r:
        print(f"\n  💸 Budget Status: {'✅ Feasible' if budget_r.get('feasible') else '⚠️ Over budget'}")
        print(f"     Allocated: ${budget_r.get('total_allocated'):,.0f} | Surplus: ${budget_r.get('surplus'):,.0f}")

    agenda = ep.get("agenda", [])
    if agenda:
        print(f"\n  📋 Agenda Highlights ({len(agenda)} sessions):")
        for s in agenda[:4]:
            print(f"     Day {s.get('day')} {s.get('time')} — {s.get('title')} [{s.get('type')}]")
        if len(agenda) > 4:
            print(f"     ... +{len(agenda) - 4} more sessions")

    linkedin = social.get("linkedin", {}).get("post", "")
    if linkedin:
        print(f"\n  📢 LinkedIn Post Preview:")
        print("     " + linkedin[:200].replace("\n", "\n     ") + "...")

    print(f"\n  📩 Invitations: {exec_r.get('sent')}/{exec_r.get('total_guests')} sent "
          f"[{exec_r.get('mode', 'mock')} mode]")
    print(f"  ⏱️  Pipeline completed in {result.get('duration_seconds')}s")
    print("\n" + "🌟" * 30 + "\n")


if __name__ == "__main__":
    import sys

    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 5000.0
    city = sys.argv[2] if len(sys.argv) > 2 else "Tunis"

    result = asyncio.run(run_pipeline(budget=budget, city=city))
    print_summary(result)

    # Save result to local file for inspection
    with open("pipeline_result.json", "w") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    logger.info("Full result saved to pipeline_result.json")
