"""
Planner Agent — Theme Selection + Event Structure Decisions
Uses Gemini to select the best event theme from trends and define
the full event structure (format, audience, date, capacity, venue).
"""

import os
import json
import logging
from datetime import datetime, timedelta
from typing import Any
from agent.gemini_client import generate as _generate

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def select_theme_and_format(trends: list[dict], city: str, budget: float) -> dict:
    """Ask Gemini to pick the best theme and event format."""
    # Ensure trends is a list of dicts with proper structure
    if not trends:
        trends = [{"topic": "AI Agents", "trend_score": 90, "description": "Default trend"}]
    
    # Clean up trends to ensure they have the required fields
    clean_trends = []
    for i, t in enumerate(trends):
        if isinstance(t, dict):
            clean_trends.append({
                "rank": t.get("rank", i + 1),
                "topic": t.get("topic", ""),
                "trend_score": t.get("trend_score", 80),
                "description": t.get("description", "")
            })
        elif isinstance(t, str):
            # If it's a string, treat it as a topic
            clean_trends.append({
                "rank": i + 1,
                "topic": t,
                "trend_score": 85 - (i * 5),
                "description": "Trending topic"
            })
    
    trend_summary = json.dumps(clean_trends, indent=2)

    prompt = f"""You are an expert tech event strategist for the MENAT region.

City: {city}
Budget: ${budget:,.0f} USD
Trending topics:
{trend_summary}

Based on the trending topics and the budget/city context, decide:

1. The best EVENT THEME (choose or combine the top trends)
2. The best EVENT FORMAT: one of [hackathon, conference, workshop, meetup, summit]
3. TARGET AUDIENCE (be specific: e.g. "mid-senior AI engineers, startup founders, CS students")
4. EVENT DATE — suggest a date approximately 6 weeks from today (2026-05-09)
5. DURATION — how many days
6. EXPECTED CAPACITY — number of attendees that fits the budget

Return ONLY a valid JSON object (no markdown fences) like:
{{
  "theme": "AI Agents & Autonomous Systems",
  "tagline": "Where AI stops assisting and starts operating",
  "format": "hackathon",
  "target_audience": "AI engineers, ML practitioners, startup founders",
  "date": "2026-06-20",
  "duration_days": 2,
  "capacity": 200,
  "why_this_theme": "Explanation of why this theme and format were chosen",
  "key_topics": ["topic1", "topic2", "topic3"]
}}"""

    raw = _generate(prompt).strip().lstrip("```json").lstrip("```").rstrip("```").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("Theme selection parse failed, using defaults")
        return {
            "theme": clean_trends[0]["topic"] if clean_trends else "AI Agents",
            "tagline": "The future of AI is autonomous",
            "format": "hackathon",
            "target_audience": "AI engineers and developers",
            "date": (datetime.utcnow() + timedelta(weeks=6)).strftime("%Y-%m-%d"),
            "duration_days": 2,
            "capacity": 150,
            "why_this_theme": "Top trending topic in MENAT region",
            "key_topics": ["AI Agents", "LLMOps", "Cloud AI"],
        }


def build_agenda(theme_plan: dict, budget: float) -> list[dict]:
    """Generate a detailed agenda using Gemini."""
    prompt = f"""You are planning a tech event.

Theme: {theme_plan['theme']}
Format: {theme_plan['format']}
Duration: {theme_plan['duration_days']} day(s)
Audience: {theme_plan['target_audience']}
Key topics: {', '.join(theme_plan.get('key_topics', []))}

Create a detailed, realistic agenda. Include time slots, session titles, session types 
(keynote / workshop / panel / hackathon / networking / demo), and brief descriptions.

Return ONLY a valid JSON array (no markdown) like:
[
  {{
    "day": 1,
    "time": "09:00",
    "duration_minutes": 30,
    "title": "Opening Keynote",
    "type": "keynote",
    "speaker": "TBA",
    "description": "Brief description"
  }},
  ...
]

Include at least 8 sessions across {theme_plan['duration_days']} day(s). Be specific and creative."""

    raw = _generate(prompt).strip().lstrip("```json").lstrip("```").rstrip("```").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Minimal fallback agenda
        return [
            {"day": 1, "time": "09:00", "duration_minutes": 60, "title": "Opening Keynote",
             "type": "keynote", "speaker": "TBA", "description": "Setting the stage"},
            {"day": 1, "time": "10:30", "duration_minutes": 90, "title": "Workshop: Building AI Agents",
             "type": "workshop", "speaker": "Expert Panel", "description": "Hands-on session"},
            {"day": 1, "time": "13:00", "duration_minutes": 60, "title": "Lunch & Networking",
             "type": "networking", "speaker": "", "description": "Connect with peers"},
            {"day": 1, "time": "14:30", "duration_minutes": 120, "title": "Hackathon Kickoff",
             "type": "hackathon", "speaker": "", "description": "Build with AI"},
            {"day": 2, "time": "09:00", "duration_minutes": 180, "title": "Hackathon — Build Phase",
             "type": "hackathon", "speaker": "", "description": "Continue building"},
            {"day": 2, "time": "14:00", "duration_minutes": 120, "title": "Project Demos",
             "type": "demo", "speaker": "All Teams", "description": "Demo your project"},
            {"day": 2, "time": "16:30", "duration_minutes": 30, "title": "Awards & Closing",
             "type": "keynote", "speaker": "Organizers", "description": "Winners announced"},
        ]


def run(research_result: dict, city: str, budget: float, db=None) -> dict[str, Any]:
    """Main entry point for the Planner Agent."""
    logger.info("🧩 Planner Agent starting — city: %s, budget: $%s", city, budget)

    trends = research_result.get("trends", [])
    theme_plan = select_theme_and_format(trends, city, budget)
    agenda = build_agenda(theme_plan, budget)

    result = {
        "agent": "planner",
        "city": city,
        "budget": budget,
        "event_plan": {
            **theme_plan,
            "agenda": agenda,
            "city": city,
            "budget": budget,
            "currency": "USD",
        },
        "timestamp": datetime.utcnow().isoformat(),
    }

    if db is not None:
        try:
            doc_ref = db.collection("event_plan").document()
            doc_ref.set(result)
            result["firestore_id"] = doc_ref.id
            logger.info("💾 Event plan saved to Firestore: %s", doc_ref.id)
        except Exception as e:
            logger.warning("Firestore write failed: %s", e)

    logger.info("✅ Planner Agent done — theme: %s (%s)", theme_plan["theme"], theme_plan["format"])
    return result


if __name__ == "__main__":
    import json
    sample_research = {
        "trends": [
            {"rank": 1, "topic": "AI Agents & Autonomous Systems", "trend_score": 95,
             "description": "Multi-agent frameworks gaining enterprise traction"},
            {"rank": 2, "topic": "LLMOps", "trend_score": 88,
             "description": "MLOps adapted for large language models"},
        ]
    }
    res = run(sample_research, city="Tunis", budget=5000)
    print(json.dumps(res, indent=2))
