"""
Logistics Agent — Venue Suggestions Based on Budget & City
Uses Gemini + optional Google Maps API to suggest realistic venue options.
"""

import os
import json
import logging
from datetime import datetime
from typing import Any
from agent.gemini_client import generate as _generate
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)




# Known MENAT venues for common hackathon cities (for demo accuracy)
KNOWN_VENUES = {
    "tunis": [
        {"name": "The Dot", "address": "Lac 2, Tunis", "capacity": 300,
         "venue_type": "coworking hub", "cost_per_day_usd": 800,
         "maps_url": "https://maps.google.com/?q=The+Dot+Tunis",
         "amenities": ["WiFi", "projector", "AC", "catering", "parking"]},
        {"name": "Cogite Coworking", "address": "Berges du Lac, Tunis", "capacity": 150,
         "venue_type": "coworking", "cost_per_day_usd": 500,
         "maps_url": "https://maps.google.com/?q=Cogite+Tunis",
         "amenities": ["WiFi", "meeting rooms", "coffee bar", "AC"]},
        {"name": "Esprit Engineering School", "address": "Montplaisir, Tunis", "capacity": 500,
         "venue_type": "university", "cost_per_day_usd": 300,
         "maps_url": "https://maps.google.com/?q=Esprit+Tunis",
         "amenities": ["auditorium", "labs", "WiFi", "parking", "cafeteria"]},
    ],
    "cairo": [
        {"name": "GrEEK Campus", "address": "Downtown Cairo", "capacity": 400,
         "venue_type": "innovation hub", "cost_per_day_usd": 1200,
         "maps_url": "https://maps.google.com/?q=GrEEK+Campus+Cairo",
         "amenities": ["WiFi", "event spaces", "rooftop", "catering"]},
        {"name": "Cairo Microsoft Office", "address": "Smart Village, Cairo", "capacity": 200,
         "venue_type": "tech office", "cost_per_day_usd": 0,
         "maps_url": "https://maps.google.com/?q=Microsoft+Smart+Village+Cairo",
         "amenities": ["WiFi", "conference rooms", "projectors", "catering"]},
    ],
    "dubai": [
        {"name": "Area 2071", "address": "Emirates Towers, Dubai", "capacity": 500,
         "venue_type": "innovation hub", "cost_per_day_usd": 3000,
         "maps_url": "https://maps.google.com/?q=Area+2071+Dubai",
         "amenities": ["premium AV", "WiFi", "catering", "lounge", "smart tech"]},
        {"name": "Dubai Internet City Hub71", "address": "DIC, Dubai", "capacity": 300,
         "venue_type": "tech campus", "cost_per_day_usd": 2000,
         "maps_url": "https://maps.google.com/?q=Hub71+Dubai",
         "amenities": ["WiFi", "labs", "event space", "F&B"]},
    ],
    "riyadh": [
        {"name": "Dtec at DWTC", "address": "Riyadh Techno Valley", "capacity": 600,
         "venue_type": "tech hub", "cost_per_day_usd": 2500,
         "maps_url": "https://maps.google.com/?q=Techno+Valley+Riyadh",
         "amenities": ["7 event spaces", "WiFi 6", "labs", "restaurant", "parking"]},
    ],
    "casablanca": [
        {"name": "CasaShore Technopark", "address": "Sidi Maarouf, Casablanca", "capacity": 350,
         "venue_type": "tech park", "cost_per_day_usd": 700,
         "maps_url": "https://maps.google.com/?q=Technopark+Casablanca",
         "amenities": ["conference hall", "WiFi", "cafeteria", "parking"]},
    ],
    "amman": [
        {"name": "Accelerator Jordan", "address": "Amman Tech District", "capacity": 200,
         "venue_type": "startup hub", "cost_per_day_usd": 600,
         "maps_url": "https://maps.google.com/?q=Accelerator+Amman",
         "amenities": ["event space", "WiFi", "AV equipment", "coffee shop"]},
    ],
}


def get_venues_for_city(city: str, budget: float, capacity: int, duration_days: int) -> list[dict]:
    """Get venue suggestions — city database first, Gemini fallback."""
    city_lower = city.lower().strip()
    known = KNOWN_VENUES.get(city_lower, [])

    cost_ceiling = (budget * 0.30) / max(duration_days, 1)  # Up to 30% of budget on venue/day

    if known:
        # Filter by capacity and affordability, score them
        candidates = []
        for v in known:
            if v["capacity"] >= capacity * 0.7:
                fit_score = 100
                if v["cost_per_day_usd"] <= cost_ceiling:
                    fit_score += 20
                elif v["cost_per_day_usd"] == 0:
                    fit_score += 30
                candidates.append({**v, "fit_score": fit_score,
                                   "total_cost": v["cost_per_day_usd"] * duration_days,
                                   "within_budget": v["cost_per_day_usd"] <= cost_ceiling})
        candidates.sort(key=lambda x: -x["fit_score"])
        if candidates:
            return candidates[:3]

    # Gemini fallback for unknown cities
    return _gemini_venue_suggestions(city, budget, capacity, duration_days)


def _gemini_venue_suggestions(city: str, budget: float, capacity: int, duration_days: int) -> list[dict]:
    """Use Gemini to suggest realistic venues for cities not in the DB."""
    prompt = f"""You are an expert event logistics planner for MENAT tech events.

City: {city}
Total Budget: ${budget:,.0f} USD
Expected Capacity: {capacity} attendees
Duration: {duration_days} day(s)
Venue budget (max 30% of total): ${budget * 0.3:,.0f} USD

Suggest 3 real or realistic venues in or near {city} suitable for a tech event (hackathon/conference/meetup).
Prefer: coworking spaces, university halls, tech parks, hotel conference rooms.

Return ONLY valid JSON array (no markdown):
[
  {{
    "name": "Venue Name",
    "address": "Street, District, City",
    "capacity": 250,
    "venue_type": "coworking / university / hotel / tech hub",
    "cost_per_day_usd": 500,
    "total_cost": 1000,
    "within_budget": true,
    "maps_url": "https://maps.google.com/?q=Venue+Name+City",
    "amenities": ["WiFi", "projector", "AC", "catering"],
    "fit_score": 95,
    "notes": "Any special notes about this venue"
  }}
]"""

    raw = _generate(prompt).strip().lstrip("```json").lstrip("```").rstrip("```").strip()
    try:
        return json.loads(raw)
    except Exception:
        return [{
            "name": f"{city} Innovation Hub",
            "address": f"Central Business District, {city}",
            "capacity": capacity,
            "venue_type": "coworking",
            "cost_per_day_usd": int(budget * 0.15),
            "total_cost": int(budget * 0.15 * duration_days),
            "within_budget": True,
            "maps_url": f"https://maps.google.com/?q=Innovation+Hub+{city.replace(' ', '+')}",
            "amenities": ["WiFi", "projector", "AC", "catering"],
            "fit_score": 80,
            "notes": "Contact venue directly to confirm availability",
        }]


def build_budget_breakdown(budget: float, venue: dict, capacity: int, duration_days: int) -> dict:
    """Generate a full budget breakdown."""
    venue_cost = venue.get("total_cost", venue.get("cost_per_day_usd", 0) * duration_days)
    catering_per_person = 25  # USD/person/day
    catering = catering_per_person * capacity * duration_days
    av_tech = min(budget * 0.08, 800)
    swag = capacity * 5
    marketing = budget * 0.10
    contingency = budget * 0.05
    speakers = min(budget * 0.12, 1500)

    allocated = venue_cost + catering + av_tech + swag + marketing + contingency + speakers
    surplus = budget - allocated

    return {
        "total_budget": budget,
        "breakdown": {
            "venue": {"amount": venue_cost, "percentage": round(venue_cost / budget * 100, 1)},
            "catering": {"amount": catering, "percentage": round(catering / budget * 100, 1)},
            "av_technology": {"amount": av_tech, "percentage": round(av_tech / budget * 100, 1)},
            "speaker_honorariums": {"amount": speakers, "percentage": round(speakers / budget * 100, 1)},
            "marketing": {"amount": marketing, "percentage": round(marketing / budget * 100, 1)},
            "swag_materials": {"amount": swag, "percentage": round(swag / budget * 100, 1)},
            "contingency": {"amount": contingency, "percentage": round(contingency / budget * 100, 1)},
        },
        "total_allocated": round(allocated, 2),
        "surplus": round(surplus, 2),
        "feasible": surplus >= 0,
    }


def run(plan_result: dict, db=None) -> dict[str, Any]:
    """Main entry point for the Logistics Agent."""
    logger.info("📍 Logistics Agent starting...")

    event_plan = plan_result.get("event_plan", {})
    city = event_plan.get("city", "Tunis")
    budget = event_plan.get("budget", 5000)
    capacity = event_plan.get("capacity", 150)
    duration_days = event_plan.get("duration_days", 1)

    venues = get_venues_for_city(city, budget, capacity, duration_days)
    top_venue = venues[0] if venues else {}
    budget_breakdown = build_budget_breakdown(budget, top_venue, capacity, duration_days)

    result = {
        "agent": "logistics",
        "city": city,
        "venues": venues,
        "recommended_venue": top_venue,
        "budget_breakdown": budget_breakdown,
        "timestamp": datetime.utcnow().isoformat(),
    }

    if db is not None:
        try:
            doc_ref = db.collection("logistics").document()
            doc_ref.set(result)
            result["firestore_id"] = doc_ref.id
            logger.info("💾 Logistics saved to Firestore: %s", doc_ref.id)
        except Exception as e:
            logger.warning("Firestore write failed: %s", e)

    logger.info("✅ Logistics Agent done — %d venues found", len(venues))
    return result


if __name__ == "__main__":
    sample_plan = {
        "event_plan": {
            "city": "Tunis", "budget": 5000, "capacity": 200, "duration_days": 2
        }
    }
    res = run(sample_plan)
    print(json.dumps(res, indent=2))
