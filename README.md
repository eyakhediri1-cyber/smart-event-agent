# 🤖 Smart Event Organizer Agent

An **autonomous multi-agent AI system** that plans complete tech events end-to-end — venue, agenda, marketing, and invitations — from a single command.

> **Input:** Budget + City → **Output:** Full event plan in < 90 seconds

---

## 🏗️ Architecture

5 specialized agents run in an async pipeline, with Content and Logistics executing in parallel:

```
Researcher → Planner → [Content ‖ Logistics] → Executor
```

| Agent | Role |
|-------|------|
| **Researcher** | Scrapes trending tech topics for the target city |
| **Planner** | Selects theme, date, format, and builds a 10-session agenda |
| **Content** | Generates branding, social media posts, and HTML email |
| **Logistics** | Finds venues and produces a full budget breakdown |
| **Executor** | Sends personalized invitations via Pub/Sub + email |

---

## ✨ Key Features

- **Zero human intervention** — fully autonomous pipeline
- **LLM-powered** — Gemini for intelligent, context-aware decisions
- **Parallel execution** — 40% faster than sequential agents
- **GCP-integrated** — Firestore, Pub/Sub, Cloud Run ready
- **Mock mode** — runs locally with no API keys or cloud credentials

---

## 🚀 Quick Start

```bash
git clone <repo> && cd smart-event-agent
pip install -r requirements.txt

# Run in mock mode (no API keys needed)
USE_MOCK_GEMINI=true python -m agent.main 5000 Tunis
```

**Sample output:**
```
✅ Trend identified     → AI Agents & Automation
✅ Event planned        → 2-day hackathon, June 20, capacity 200
✅ Content generated    → 3 social posts + HTML email
✅ Venue found          → Cogite Coworking, Tunis ($500/day)
✅ Invitations sent     → 8 personalized emails dispatched
⏱ Total runtime        → 85.6 seconds
```

---

## 🛠️ Tech Stack

`Python 3.10+` · `Gemini API` · `Google Cloud (Firestore, Pub/Sub, Cloud Run)` · `FastAPI` · `asyncio` · `Docker`

---

## 📁 Structure

```
agent/
├── main.py          # Orchestrator (async pipeline)
├── researcher.py    # Agent 1 — trend analysis
├── planner.py       # Agent 2 — event design
├── content_gen.py   # Agent 3 — marketing content
├── logistics.py     # Agent 4 — venues & budget
├── executor.py      # Agent 5 — invitation delivery
└── gemini_client.py # Shared LLM interface + mock fallback
```

---

## 🌐 Deployment

```bash
# Docker
docker build -t smart-event-agent .
docker run -e USE_MOCK_GEMINI=true smart-event-agent python -m agent.main 5000 Tunis

# Google Cloud Run — provision with setup.sh (Firestore, Pub/Sub, Vertex AI)
```

---

*Built for the **VibeShift Hackathon 2025** · Python · Gemini · Google Cloud*
