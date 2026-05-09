"""
Researcher Agent — Web Scraping + Trend Analysis
Browses tech sources (simulated via web search) and uses Gemini to analyze
trending tech topics in the MENAT region.
"""

import os
import json
import asyncio
import logging
from datetime import datetime
from typing import Any
import httpx
from bs4 import BeautifulSoup
from agent.gemini_client import generate as _generate
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ── Static "scraped" seed data (fallback / demo) ─────────────────────────────
SEED_SOURCES = [
    {
        "source": "X / Twitter",
        "url": "https://x.com/explore/tabs/trending",
        "snippets": [
            "AI Agents taking over SaaS workflows #LLMOps #AIAgents",
            "LLMOps tools for production: what actually works in 2025",
            "Vector databases battle: Pinecone vs Weaviate vs Qdrant",
            "Multi-agent systems are the new microservices",
            "VibeShift: AI is operating, not just assisting — live from #GITEX2025",
            "Gemini 2.0 Flash crushes GPT-4o on tool calling — benchmark thread",
            "Agentic RAG pipelines: tutorial walkthrough 🧵",
            "DevSecOps meets AI: automated threat detection case study",
        ],
    },
    {
        "source": "LinkedIn Tech",
        "url": "https://www.linkedin.com/pulse/topics/technology",
        "snippets": [
            "Generative AI changing software engineering in MENA tech hubs",
            "Cloud-native AI: why Vertex AI is winning enterprise MENAT contracts",
            "How our Cairo startup cut 60% of dev time using GitHub Copilot + ADK",
            "AI governance and ethics — growing demand for roles in Gulf region",
            "Low-code AI platforms expanding in Saudi Vision 2030 projects",
            "Real-time data streaming with Kafka + Flink in North Africa fintechs",
        ],
    },
    {
        "source": "Dev.to / Hashnode",
        "url": "https://dev.to/tags/ai",
        "snippets": [
            "Building your first autonomous agent with Google ADK — full guide",
            "LangGraph vs CrewAI vs ADK: which agent framework wins?",
            "Serverless AI: Cloud Run + Gemini for production workloads",
            "Open-source LLMs are closing the gap — Mixtral 8x22B review",
            "Prompt engineering is dead, long live structured outputs",
            "Firebase Genkit: easiest way to add AI to your web app",
        ],
    },
    {
        "source": "TechCrunch MENA",
        "url": "https://techcrunch.com/tag/mena",
        "snippets": [
            "MENAT AI startups raised $2.4B in 2024 — detailed breakdown",
            "Dubai launches AI hub targeting 1000 startups by 2026",
            "Egyptian fintech adopting AI-powered KYC verification at scale",
            "LLMOps tooling becoming mandatory for AI startups seeking Series A",
            "VibeShift reality: companies hiring AI agents instead of junior devs",
        ],
    },
]


async def fetch_live_snippets(city: str) -> list[dict]:
    """Attempt to fetch real snippets; fallback to seed data."""
    results = []
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124 Safari/537.36"
        )
    }
    # Try fetching dev.to AI tag — it's public and doesn't block scrapers
    try:
        async with httpx.AsyncClient(timeout=10, headers=headers) as client:
            r = await client.get("https://dev.to/api/articles?tag=ai&per_page=15")
            if r.status_code == 200:
                articles = r.json()
                snippets = [f"{a['title']} — {a.get('description', '')}" for a in articles]
                results.append({"source": "Dev.to Live", "url": "https://dev.to", "snippets": snippets})
                logger.info("Fetched %d live dev.to articles", len(articles))
    except Exception as e:
        logger.warning("Live fetch failed: %s — using seed data", e)

    # Always include seed data for variety
    results.extend(SEED_SOURCES)
    return results


def analyze_trends_with_gemini(sources: list[dict], city: str) -> list[dict]:
    """Use Gemini to extract and rank the top 5 trending topics."""
    all_snippets = []
    for src in sources:
        for snippet in src.get("snippets", []):
            all_snippets.append(f"[{src['source']}] {snippet}")

    combined = "\n".join(all_snippets)

    prompt = f"""You are a senior tech analyst specializing in the MENAT region (Middle East, North Africa, Turkey).
The target city is: {city}

Below are scraped snippets from X (Twitter), LinkedIn, Dev.to, and TechCrunch MENA published in 2025:

{combined}

Task: Identify and rank the TOP 5 trending technology topics most relevant for a tech event in {city} MENAT region.

For each topic return ONLY a valid JSON array (no markdown, no explanation) in this format:
[
  {{
    "rank": 1,
    "topic": "Topic Name",
    "description": "1-2 sentence explanation of the trend",
    "source": "source name",
    "trend_score": 92,
    "region": "MENAT",
    "tags": ["tag1", "tag2"],
    "why_relevant": "Why this is perfect for a {city} tech event"
  }},
  ...
]

Return ONLY the JSON array. No markdown fences. No extra text."""

    raw = _generate(prompt)
    # Strip possible markdown fences
    raw = raw.strip().lstrip("```json").lstrip("```").rstrip("```").strip()

    try:
        trends = json.loads(raw)
    except json.JSONDecodeError:
        logger.error("Gemini returned non-JSON: %s", raw[:300])
        # Fallback defaults
        trends = [
            {"rank": i + 1, "topic": t, "description": "", "source": "AI Analysis",
             "trend_score": 90 - i * 5, "region": "MENAT", "tags": [], "why_relevant": ""}
            for i, t in enumerate([
                "AI Agents & Autonomous Systems", "LLMOps & GenAI in Production",
                "Multi-Agent Orchestration", "Cloud-Native AI", "Agentic RAG Pipelines",
            ])
        ]

    return trends


async def run(city: str, db=None) -> dict[str, Any]:
    """Main entry point for the Researcher Agent."""
    logger.info("🔍 Researcher Agent starting for city: %s", city)

    sources = await fetch_live_snippets(city)
    trends = analyze_trends_with_gemini(sources, city)

    result = {
        "agent": "researcher",
        "city": city,
        "scraped_sources": [s["source"] for s in sources],
        "trends": trends,
        "timestamp": datetime.utcnow().isoformat(),
    }

    # Persist to Firestore if client provided
    if db is not None:
        try:
            doc_ref = db.collection("trends").document()
            doc_ref.set(result)
            result["firestore_id"] = doc_ref.id
            logger.info("💾 Trends saved to Firestore: %s", doc_ref.id)
        except Exception as e:
            logger.warning("Firestore write failed: %s", e)

    logger.info("✅ Researcher Agent done — %d trends identified", len(trends))
    return result


if __name__ == "__main__":
    res = asyncio.run(run(city="Tunis"))
    print(json.dumps(res, indent=2))
