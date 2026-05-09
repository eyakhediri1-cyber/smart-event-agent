"""
Content Generator Agent — Event Marketing & Communication Assets
Uses Gemini to create event title, description, full agenda writeup,
social media posts, and email invitation template.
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




def generate_event_branding(plan: dict) -> dict:
    """Generate event title, subtitle, description and hashtags."""
    prompt = f"""You are a world-class tech event brand strategist.

Event Details:
- Theme: {plan['theme']}
- Tagline: {plan.get('tagline', '')}
- Format: {plan['format']}
- City: {plan['city']}
- Date: {plan['date']}
- Audience: {plan['target_audience']}
- Key Topics: {', '.join(plan.get('key_topics', []))}

Create compelling event branding. Return ONLY valid JSON (no markdown):
{{
  "event_title": "Catchy, memorable 4-6 word title",
  "subtitle": "One-line subtitle (10-15 words)",
  "short_description": "2-3 punchy sentences for social media",
  "full_description": "3-4 paragraph rich description for event page (include what attendees will learn, why attend, who should come)",
  "hashtags": ["#tag1", "#tag2", "#tag3", "#tag4", "#tag5"],
  "emojis": ["🚀", "🤖", "⚡"]
}}"""

    raw = _generate(prompt).strip().lstrip("```json").lstrip("```").rstrip("```").strip()
    try:
        return json.loads(raw)
    except Exception:
        return {
            "event_title": f"{plan['city']} AI Summit 2026",
            "subtitle": "Where autonomous AI systems take center stage",
            "short_description": "Join the premier AI event in MENAT. Build, learn, and connect.",
            "full_description": (
                f"Join us for {plan['theme']} at the heart of {plan['city']}. "
                "This event brings together the brightest minds in AI to explore "
                "the next wave of autonomous intelligent systems. "
                "Expect hands-on workshops, cutting-edge talks, and a hackathon "
                "that challenges you to build real AI-powered products."
            ),
            "hashtags": ["#AIAgents", "#MENAT", "#LLMOps", "#VibeShift", "#TechEvent"],
            "emojis": ["🚀", "🤖", "⚡"],
        }


def generate_social_posts(branding: dict, plan: dict) -> dict:
    """Generate platform-specific social media posts."""
    prompt = f"""You are a viral tech content creator specializing in MENAT region events.

Event: {branding['event_title']}
Subtitle: {branding['subtitle']}
Date: {plan['date']}
City: {plan['city']}
Format: {plan['format']}
Hashtags: {' '.join(branding.get('hashtags', []))}
Short Description: {branding['short_description']}

Write 3 platform-specific social media posts. Return ONLY valid JSON (no markdown):
{{
  "linkedin": {{
    "post": "Professional LinkedIn post (150-200 words). Start with a hook. Include emojis. End with CTA.",
    "character_count": 180
  }},
  "twitter_x": {{
    "post": "Punchy X/Twitter thread opener (under 280 chars). Include hashtags.",
    "thread": ["Tweet 2 of thread", "Tweet 3 of thread", "Tweet 4 — CTA with link placeholder"]
  }},
  "instagram": {{
    "caption": "Engaging Instagram caption (100-150 words) with emojis and hashtags",
    "story_text": "Short story slide text (under 50 chars)"
  }}
}}"""

    raw = _generate(prompt).strip().lstrip("```json").lstrip("```").rstrip("```").strip()
    try:
        return json.loads(raw)
    except Exception:
        return {
            "linkedin": {
                "post": (
                    f"🚀 Excited to announce {branding['event_title']} in {plan['city']}!\n\n"
                    f"{''.join(branding.get('emojis', []))} {branding['short_description']}\n\n"
                    f"📅 Date: {plan['date']}\n📍 City: {plan['city']}\n\n"
                    f"Register now → [link]\n\n{' '.join(branding.get('hashtags', []))}"
                )
            },
            "twitter_x": {
                "post": (
                    f"🔥 {branding['event_title']} is coming to {plan['city']}! "
                    f"{' '.join(branding.get('hashtags', [])[:3])}"
                ),
                "thread": ["Details dropping soon 🧵", f"📅 {plan['date']} | 📍 {plan['city']}", "Register ↓"],
            },
            "instagram": {
                "caption": (
                    f"{''.join(branding.get('emojis', []))} {branding['event_title']} 🔥\n\n"
                    f"{branding['short_description']}\n\n"
                    f"📅 {plan['date']} | 📍 {plan['city']}\n\n"
                    f"{' '.join(branding.get('hashtags', []))}"
                ),
                "story_text": f"🚀 {plan['date']} | {plan['city']}",
            },
        }


def generate_email_invite(branding: dict, plan: dict, agenda: list) -> dict:
    """Generate a rich HTML + plain-text email invitation."""
    agenda_text = "\n".join(
        f"  Day {s['day']} {s['time']} — {s['title']} ({s['type']})"
        for s in agenda[:8]
    )

    prompt = f"""You are writing a professional email invitation for a tech event.

Event: {branding['event_title']}
Subtitle: {branding['subtitle']}
Date: {plan['date']}
Duration: {plan.get('duration_days', 1)} day(s)
City: {plan['city']}
Format: {plan['format'].title()}
Audience: {plan['target_audience']}
Capacity: {plan.get('capacity', 200)} attendees

Agenda highlights:
{agenda_text}

Return ONLY valid JSON (no markdown):
{{
  "subject": "Email subject line (compelling, under 60 chars)",
  "preview_text": "Email preview text (50 chars)",
  "greeting": "Dear [First Name],",
  "body_paragraphs": ["Para 1", "Para 2", "Para 3"],
  "cta_text": "Register Now — Free / $X",
  "closing": "Closing line",
  "signature": "Best regards,\\nSmart-Event AI Organizer"
}}"""

    raw = _generate(prompt).strip().lstrip("```json").lstrip("```").rstrip("```").strip()
    try:
        content = json.loads(raw)
        # Ensure body_paragraphs is a list
        if not isinstance(content.get("body_paragraphs"), list):
            raise ValueError("body_paragraphs must be a list")
    except Exception as e:
        # Fallback to structured email content
        content = {
            "subject": f"You're Invited: {branding.get('event_title', 'Tech Event')}",
            "preview_text": f"Join us in {plan.get('city', 'a great location')} on {plan.get('date', 'soon')}",
            "greeting": "Dear Friend,",
            "body_paragraphs": [
                branding.get("full_description", "Join us for an amazing tech event!"),
                f"Join us on {plan.get('date', 'TBD')} in {plan.get('city', 'TBD')} for a {plan.get('duration_days', 1)}-day {plan.get('format', 'event')}.",
                "Spots are limited — register now to secure your place.",
            ],
            "cta_text": "Register Now — Limited Spots",
            "closing": "We look forward to seeing you there!",
            "signature": "Best regards,\nSmart-Event AI Organizer",
        }

    # Build HTML version - ensure content is properly structured
    if not isinstance(content.get("body_paragraphs"), list):
        content["body_paragraphs"] = [str(content.get("body_paragraphs", ""))]
    
    paras_html = "".join(f"<p>{p}</p>" for p in content["body_paragraphs"])
    content["html"] = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #0a0a1a; color: #e0e0e0; margin: 0; padding: 0; }}
  .wrapper {{ max-width: 600px; margin: 40px auto; background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); border-radius: 16px; overflow: hidden; box-shadow: 0 20px 60px rgba(0,0,0,0.5); }}
  .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 40px 32px; text-align: center; }}
  .header h1 {{ color: #fff; margin: 0; font-size: 28px; font-weight: 800; letter-spacing: -0.5px; }}
  .header p {{ color: rgba(255,255,255,0.85); margin: 8px 0 0; font-size: 16px; }}
  .badge {{ display: inline-block; background: rgba(255,255,255,0.2); border-radius: 20px; padding: 4px 14px; font-size: 13px; color: #fff; margin-top: 12px; }}
  .body {{ padding: 32px; }}
  .body p {{ line-height: 1.7; color: #c0c0d0; margin: 0 0 16px; }}
  .cta-btn {{ display: block; width: fit-content; margin: 24px auto; background: linear-gradient(135deg, #667eea, #764ba2); color: #fff !important; text-decoration: none; padding: 14px 36px; border-radius: 50px; font-weight: 700; font-size: 16px; text-align: center; }}
  .info-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin: 24px 0; }}
  .info-card {{ background: rgba(255,255,255,0.05); border-radius: 10px; padding: 14px; text-align: center; }}
  .info-card .label {{ font-size: 11px; color: #888; text-transform: uppercase; letter-spacing: 1px; }}
  .info-card .value {{ font-size: 16px; font-weight: 700; color: #c9b8ff; margin-top: 4px; }}
  .footer {{ background: rgba(0,0,0,0.3); padding: 20px 32px; text-align: center; font-size: 12px; color: #666; }}
</style>
</head>
<body>
<div class="wrapper">
  <div class="header">
    <h1>{''.join(branding.get('emojis', ['🚀']))} {branding['event_title']}</h1>
    <p>{branding['subtitle']}</p>
    <span class="badge">{plan['format'].upper()} · {plan['city']}</span>
  </div>
  <div class="body">
    <p>{content['greeting']}</p>
    {paras_html}
    <div class="info-grid">
      <div class="info-card"><div class="label">📅 Date</div><div class="value">{plan['date']}</div></div>
      <div class="info-card"><div class="label">📍 City</div><div class="value">{plan['city']}</div></div>
      <div class="info-card"><div class="label">⏱ Duration</div><div class="value">{plan.get('duration_days', 1)} Day(s)</div></div>
      <div class="info-card"><div class="label">👥 Capacity</div><div class="value">{plan.get('capacity', 200)} Seats</div></div>
    </div>
    <a href="#" class="cta-btn">{content['cta_text']}</a>
    <p>{content['closing']}</p>
    <p style="color:#888;">{content['signature'].replace(chr(10), '<br>')}</p>
  </div>
  <div class="footer">
    <p>© 2026 Smart-Event AI Organizer · Powered by Gemini + Google Cloud</p>
    <p>You are receiving this because you're awesome. <a href="#" style="color:#667eea;">Unsubscribe</a></p>
  </div>
</div>
</body>
</html>"""

    return content


def run(plan_result: dict, db=None) -> dict[str, Any]:
    """Main entry point for the Content Generator Agent."""
    logger.info("✍️  Content Generator Agent starting...")

    event_plan = plan_result.get("event_plan", {})
    agenda = event_plan.get("agenda", [])

    branding = generate_event_branding(event_plan)
    social = generate_social_posts(branding, event_plan)
    email = generate_email_invite(branding, event_plan, agenda)

    result = {
        "agent": "content_generator",
        "branding": branding,
        "social_media": social,
        "email_invite": email,
        "timestamp": datetime.utcnow().isoformat(),
    }

    if db is not None:
        try:
            doc_ref = db.collection("event_content").document()
            doc_ref.set(result)
            result["firestore_id"] = doc_ref.id
            logger.info("💾 Content saved to Firestore: %s", doc_ref.id)
        except Exception as e:
            logger.warning("Firestore write failed: %s", e)

    logger.info("✅ Content Generator done — title: %s", branding.get("event_title"))
    return result


if __name__ == "__main__":
    sample_plan = {
        "event_plan": {
            "theme": "AI Agents & Autonomous Systems",
            "tagline": "Where AI stops assisting and starts operating",
            "format": "hackathon",
            "target_audience": "AI engineers, startup founders",
            "date": "2026-06-20",
            "duration_days": 2,
            "capacity": 200,
            "city": "Tunis",
            "budget": 5000,
            "key_topics": ["AI Agents", "LLMOps", "Cloud AI"],
            "agenda": [
                {"day": 1, "time": "09:00", "duration_minutes": 60,
                 "title": "Opening Keynote", "type": "keynote", "speaker": "TBA",
                 "description": "Setting the stage for autonomous AI"},
            ],
        }
    }
    res = run(sample_plan)
    print(json.dumps(res, indent=2, ensure_ascii=False))
