"""
Shared Gemini client helper — authenticates via gcloud user credentials or direct API.
Includes smart fallback to mock responses for demo/hackathon scenarios.
"""
import os
import subprocess
import json
import logging

logger = logging.getLogger(__name__)

USE_VERTEX = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "FALSE").upper() == "TRUE"
USE_MOCK = os.getenv("USE_MOCK_GEMINI", "false").upper() == "TRUE"
_client = None
_MODEL = None


def _get_gcloud_token() -> str | None:
    """Get a fresh access token from gcloud CLI."""
    try:
        token = subprocess.check_output(
            ["gcloud", "auth", "print-access-token"],
            text=True, stderr=subprocess.DEVNULL, timeout=10
        ).strip()
        return token if token else None
    except Exception:
        return None


def _get_mock_response(prompt: str) -> str:
    """Generate mock responses for demo/testing."""
    prompt_lower = prompt.lower()
    
    # Theme selection response - look first with specific pattern
    if "event strategist" in prompt_lower and "budget" in prompt_lower:
        return json.dumps({
            "theme": "VibeShift: AI Operating at Scale",
            "tagline": "Where AI stops assisting and starts operating",
            "format": "hackathon",
            "target_audience": "AI engineers, ML researchers, startup founders, CTOs",
            "date": "2026-06-20",
            "duration_days": 2,
            "capacity": 200,
            "why_this_theme": "AI agents are the #1 trend - perfect timing for autonomous systems hackathon",
            "key_topics": ["AI Agents", "LLMOps", "Multi-Agent Systems", "Production Deployment", "Autonomous Workflows"]
        })
    
    # Trend analysis response - look for specific trend patterns
    if "trending tech topics" in prompt_lower and "menat region" in prompt_lower and "snippets" in prompt_lower:
        return json.dumps([
            {
                "rank": 1,
                "topic": "AI Agents & Autonomous Systems",
                "description": "Multi-agent frameworks gaining enterprise traction",
                "source": "X / Twitter + LinkedIn",
                "trend_score": 95,
                "region": "MENAT",
                "tags": ["AI", "Agents", "Autonomous"],
                "why_relevant": "Hottest topic in MENAT tech - every startup building this"
            },
            {
                "rank": 2,
                "topic": "LLMOps & GenAI in Production",
                "description": "MLOps tools adapted for large language models",
                "source": "Dev.to + TechCrunch",
                "trend_score": 88,
                "region": "MENAT",
                "tags": ["LLMOps", "Production", "GenAI"],
                "why_relevant": "Enterprise adoption accelerating across Gulf region"
            },
            {
                "rank": 3,
                "topic": "Multi-Agent Orchestration",
                "description": "Complex agent coordination for sophisticated tasks",
                "source": "GitHub + LinkedIn",
                "trend_score": 85,
                "region": "MENAT",
                "tags": ["Agents", "Orchestration", "Workflow"],
                "why_relevant": "Key pattern for scaling AI systems"
            },
            {
                "rank": 4,
                "topic": "Retrieval-Augmented Generation (RAG)",
                "description": "Combining retrieval with generation for accurate context",
                "source": "Dev.to",
                "trend_score": 82,
                "region": "MENAT",
                "tags": ["RAG", "Vector DB", "Search"],
                "why_relevant": "Most practical way to ground LLMs with real data"
            },
            {
                "rank": 5,
                "topic": "Cloud-Native AI & Serverless",
                "description": "Running AI workloads on Cloud Run, Vertex AI",
                "source": "Google Cloud",
                "trend_score": 78,
                "region": "MENAT",
                "tags": ["Cloud", "Serverless", "Infrastructure"],
                "why_relevant": "Cost-effective deployment for scaling AI events"
            }
        ])
    
    # Agenda generation
    if ("tech event" in prompt_lower or "planning" in prompt_lower) and ("agenda" in prompt_lower or "keynote" in prompt_lower):
        return json.dumps([
            {"day": 1, "time": "08:00", "duration_minutes": 60, "title": "Registration & Breakfast", "type": "networking", "speaker": "", "description": "Check-in and breakfast"},
            {"day": 1, "time": "09:00", "duration_minutes": 60, "title": "Keynote: VibeShift Reality", "type": "keynote", "speaker": "Keynote Speaker", "description": "The future of AI operations"},
            {"day": 1, "time": "10:15", "duration_minutes": 90, "title": "Workshop: Building Your First Agent", "type": "workshop", "speaker": "Expert Engineers", "description": "Hands-on agent development"},
            {"day": 1, "time": "11:45", "duration_minutes": 30, "title": "Coffee Break & Networking", "type": "break", "speaker": "", "description": ""},
            {"day": 1, "time": "12:15", "duration_minutes": 90, "title": "Parallel Tracks: LLMOps Deep Dive / RAG Patterns / Multi-Agent Orchestration", "type": "workshop", "speaker": "Multiple Experts", "description": "Choose your track"},
            {"day": 1, "time": "13:45", "duration_minutes": 60, "title": "Lunch", "type": "break", "speaker": "", "description": "Catered lunch"},
            {"day": 1, "time": "14:45", "duration_minutes": 90, "title": "Hackathon Kickoff & Team Formation", "type": "event", "speaker": "Organizers", "description": "Form teams and get challenge briefs"},
            {"day": 1, "time": "16:15", "duration_minutes": 480, "title": "24-Hour Hackathon Building Phase", "type": "hackathon", "speaker": "All Teams", "description": "Build autonomous agent systems"},
            {"day": 2, "time": "16:30", "duration_minutes": 90, "title": "Project Demos & Judging", "type": "demo", "speaker": "All Teams", "description": "Present your agent system"},
            {"day": 2, "time": "18:00", "duration_minutes": 60, "title": "Awards & Closing Ceremony", "type": "keynote", "speaker": "Judges", "description": "Winners announced"}
        ])
    
    # Branding response
    if "event brand" in prompt_lower or ("catchy" in prompt_lower and "memorable" in prompt_lower):
        return json.dumps({
            "event_title": "VibeShift: Build Operating AI Agents",
            "subtitle": "24-Hour Hackathon in Tunis — AI Agents Taking Over",
            "short_description": "Join the biggest AI agents hackathon in MENAT. Build multi-agent systems that operate autonomously. No limits. Pure code. Only the best teams win.",
            "full_description": "VibeShift is a groundbreaking 24-hour hackathon celebrating the new era where AI is operating, not just assisting. Whether you're an AI engineer, ML researcher, startup founder, or CTO, this is your stage to build sophisticated multi-agent systems that actually work in production.\n\nLearn from industry experts, collaborate with top talent, and compete for recognition and prizes. This is where the future of autonomous AI systems is being built, right now.",
            "hashtags": ["#VibeShift", "#AIAgents", "#Hackathon", "#Tunis", "#MENAT", "#GenAI"],
            "emojis": ["🚀", "🤖", "⚡", "🧠", "💡"]
        })

    # Social media posts
    if "social media" in prompt_lower or "linkedin" in prompt_lower or "twitter" in prompt_lower or "instagram" in prompt_lower:
        return json.dumps({
            "posts": [
                {
                    "platform": "LinkedIn",
                    "content": "🚀 VibeShift is coming to Tunis! AI is no longer assisting—it's OPERATING. Join us for 24 hours of intensive multi-agent system building. This is where the future happens. AI engineers, founders, CTOs: register now! 🤖 #VibeShift #AIAgents #Hackathon"
                },
                {
                    "platform": "X",
                    "content": "🤖 VibeShift. AI agents. Operating at scale. 24h hackathon. Tunis. June 20. Beat the competition. Build the future. #VibeShift #AIAgents #Hackathon"
                },
                {
                    "platform": "Instagram",
                    "content": "VibeShift — where AI agents come alive. 24-hour hackathon. Tunis. June 20, 2025. Build. Compete. Dominate. 🚀🤖 #VibeShift"
                }
            ],
            "email_subject": "🚀 You're Invited: VibeShift — Build Operating AI Agents (Tunis)",
            "email_preview": "24-hour hackathon in Tunis. June 20. AI agents. Autonomous. Operating."
        })
    
    # Email invitation template - for the full email generation (JSON format)
    if "email" in prompt_lower and "invitation" in prompt_lower and ("subject" in prompt_lower or "preview_text" in prompt_lower):
        return json.dumps({
            "subject": "🚀 You're Invited: VibeShift — Build Operating AI Agents",
            "preview_text": "24-hour hackathon in Tunis. June 20. AI agents. Autonomous.",
            "greeting": "Dear [First Name],",
            "body_paragraphs": [
                "VibeShift is a groundbreaking 24-hour hackathon celebrating the new era where AI is operating, not just assisting.",
                "We're bringing together the brightest minds to build sophisticated multi-agent systems that operate autonomously at scale.",
                "Register now to secure your spot: https://vibeshift-hackathon.dev/register"
            ],
            "cta_text": "Register Now — Limited Spots",
            "closing": "See you at VibeShift!",
            "signature": "Best regards,\nThe VibeShift Team"
        })
    
    # Text-based email invitation
    if "email" in prompt_lower and ("dear" in prompt_lower or "cordially invited" in prompt_lower):
        return """Subject: 🚀 You're Invited: VibeShift — Build Operating AI Agents

Dear Innovator,

You're cordially invited to VibeShift, a groundbreaking 24-hour hackathon in Tunis on June 20, 2025.

This isn't just another event. VibeShift celebrates the new era where AI is OPERATING—not just assisting. We're bringing together the brightest minds to build multi-agent systems that operate autonomously at scale.

📍 Where: Tunis Tech Hub, Downtown Tunis
📅 When: June 20-21, 2025
⏱️ Duration: 24 Hours
👥 Who: AI Engineers, ML Practitioners, Startup Founders, CTOs
💰 What You Get: Catering, Prizes, Mentorship, Networking

Your Challenge: Build sophisticated autonomous agent systems that solve real-world problems. LLMOps, RAG, multi-agent orchestration, production deployment—pick your focus and build something amazing.

Register here: https://vibeshift-hackathon.dev/register

See you at VibeShift.

Best,
The VibeShift Team

P.S. Space is limited. Register early to secure your spot."""
    
    return "Mock response generated"


def get_client():
    """Return a configured google.genai client (initialized once)."""
    global _client, _MODEL, USE_MOCK
    if _client is not None:
        return _client, _MODEL
    
    if USE_MOCK:
        logger.info("✓ Using MOCK Gemini (USE_MOCK_GEMINI=true)")
        return None, "mock"

    try:
        from google import genai

        if USE_VERTEX:
            project = os.getenv("GOOGLE_CLOUD_PROJECT", "smart-event-ahmed-2025")
            location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
            token = _get_gcloud_token()

            if token:
                logger.info("🔑 Using gcloud user token for Vertex AI auth")
                from google.oauth2.credentials import Credentials as OAuthCreds
                creds = OAuthCreds(token=token)
                _client = genai.Client(
                    vertexai=True,
                    project=project,
                    location=location,
                    credentials=creds,
                )
            else:
                logger.warning("No gcloud token — trying default ADC")
                _client = genai.Client(
                    vertexai=True,
                    project=project,
                    location=location,
                )
            _MODEL = "gemini-2.0-flash-001"
        else:
            api_key = os.getenv("GOOGLE_API_KEY", "")
            if not api_key:
                logger.warning("No GOOGLE_API_KEY and not using Vertex AI — switching to MOCK mode")
                USE_MOCK = True
                return None, "mock"
            _client = genai.Client(api_key=api_key)
            _MODEL = "gemini-2.5-flash"

        logger.info("✅ Gemini client ready (model: %s)", _MODEL)
        return _client, _MODEL
    
    except Exception as e:
        logger.warning("Failed to initialize Gemini client: %s — falling back to MOCK", e)
        USE_MOCK = True
        return None, "mock"


def generate(prompt: str) -> str:
    """Generate text using Gemini or mock. Falls back gracefully to mock on any error."""
    global _client, USE_MOCK
    
    if USE_MOCK:
        return _get_mock_response(prompt)
    
    try:
        client, model = get_client()
        if client is None:  # Switched to mock
            return _get_mock_response(prompt)
        
        response = client.models.generate_content(model=model, contents=prompt)
        return response.text
    except Exception as e:
        err = str(e)
        # Token expiry — refresh and retry once
        if "401" in err or "UNAUTHENTICATED" in err or "credentials" in err.lower():
            logger.warning("Token may have expired — refreshing...")
            global _client
            _client = None  # Force re-init
            try:
                client, model = get_client()
                if client is None:
                    return _get_mock_response(prompt)
                response = client.models.generate_content(model=model, contents=prompt)
                return response.text
            except Exception as retry_err:
                logger.warning("Retry failed: %s — using mock response", retry_err)
                return _get_mock_response(prompt)
        
        # Any other error — use mock
        logger.warning("Gemini generation failed: %s — using mock response", e)
        return _get_mock_response(prompt)
