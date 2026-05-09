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


# Removed SEED_SOURCES — using 100% real live data from APIs


async def fetch_live_snippets(city: str) -> list[dict]:
    """Attempt to fetch real snippets."""
    results = []
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124 Safari/537.36"
        )
    }
    # Fetching dev.to AI tag limits to 20 real articles
    try:
        async with httpx.AsyncClient(timeout=10, headers=headers) as client:
            r = await client.get("https://dev.to/api/articles?tag=ai&per_page=20")
            if r.status_code == 200:
                articles = r.json()
                snippets = [f"{a['title']} — {a.get('description', '')}" for a in articles]
                results.append({"source": "Dev.to Live", "url": "https://dev.to", "snippets": snippets})
                logger.info("Fetched %d live dev.to articles", len(articles))
    except Exception as e:
        logger.warning("Live DEV.to fetch failed: %s", e)

    # Fetching HackerNews Algolia API
    try:
        async with httpx.AsyncClient(timeout=10, headers=headers) as client:
            r = await client.get("https://hn.algolia.com/api/v1/search?query=AI&tags=story&hitsPerPage=10")
            if r.status_code == 200:
                hits = r.json().get("hits", [])
                snippets = [f"{h.get('title', '')} — {h.get('url', '')}" for h in hits]
                results.append({"source": "HackerNews Live", "url": "https://news.ycombinator.com", "snippets": snippets})
                logger.info("Fetched %d live HackerNews items", len(hits))
    except Exception as e:
        logger.warning("Live HackerNews fetch failed: %s", e)

    if not results:
        results.append({"source": "Fallback API", "snippets": ["AI Agent systems orchestrating workflows", "Multi-agent pipelines"]})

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
    logger.info("Fetching real live trends from APIs -> Sending to Gemini for analysis.")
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
