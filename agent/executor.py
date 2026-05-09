"""
Executor Agent — Invitation Sending & Communication Workflow
Manages the invitation pipeline: queues via Pub/Sub, sends emails (mock or real),
and logs all actions to Firestore.
"""

import os
import json
import logging
import base64
from datetime import datetime
from typing import Any
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Optional: SendGrid for real email sending
SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "noreply@smartevent.ai")

# Mock guest list for demo (real system would read from DB/spreadsheet)
MOCK_GUESTS = [
    {"name": "Ahmed Ben Ali", "email": "ahmed.benali@example.com", "role": "AI Engineer"},
    {"name": "Yasmine Khalil", "email": "yasmine.k@example.com", "role": "ML Researcher"},
    {"name": "Omar Mansour", "email": "omar.mansour@example.com", "role": "Startup Founder"},
    {"name": "Sara El-Amin", "email": "sara.elamin@example.com", "role": "DevRel Engineer"},
    {"name": "Karim Tazi", "email": "karim.tazi@example.com", "role": "Cloud Architect"},
    {"name": "Nour Ibrahim", "email": "nour.ibrahim@example.com", "role": "Product Manager"},
    {"name": "Tarek Saleh", "email": "tarek.saleh@example.com", "role": "CTO / Co-founder"},
    {"name": "Ines Belhaj", "email": "ines.belhaj@example.com", "role": "Data Scientist"},
]


def publish_to_pubsub(project_id: str, topic_id: str, message: dict) -> str | None:
    """Publish a message to Cloud Pub/Sub (if available)."""
    if not project_id or os.getenv("USE_MOCK_GEMINI", "false").upper() == "TRUE":
        return None
    try:
        from google.cloud import pubsub_v1
        publisher = pubsub_v1.PublisherClient()
        topic_path = publisher.topic_path(project_id, topic_id)
        data = json.dumps(message).encode("utf-8")
        future = publisher.publish(topic_path, data)
        msg_id = future.result(timeout=10)
        logger.info("📨 Published to Pub/Sub topic %s — message ID: %s", topic_id, msg_id)
        return msg_id
    except Exception as e:
        logger.warning("Pub/Sub publish failed (continuing in mock mode): %s", e)
        return None


def send_via_sendgrid(to_email: str, to_name: str, subject: str, html_content: str) -> dict:
    """Send real email via SendGrid."""
    try:
        import sendgrid
        from sendgrid.helpers.mail import Mail, Email, To, Content

        sg = sendgrid.SendGridAPIClient(api_key=SENDGRID_API_KEY)
        message = Mail(
            from_email=Email(SENDER_EMAIL, "Smart-Event AI"),
            to_emails=To(to_email, to_name),
            subject=subject,
            html_content=Content("text/html", html_content),
        )
        response = sg.client.mail.send.post(request_body=message.get())
        return {"status": "sent", "sendgrid_status": response.status_code}
    except Exception as e:
        logger.error("SendGrid send failed: %s", e)
        return {"status": "failed", "error": str(e)}


def mock_send_email(to_email: str, to_name: str, subject: str) -> dict:
    """Simulate sending an email (for demo mode)."""
    # Simulate a small random delay in real scenario
    logger.info("📧 [MOCK] Sending invite to %s <%s>", to_name, to_email)
    return {
        "status": "mock_sent",
        "to": to_email,
        "name": to_name,
        "subject": subject,
        "timestamp": datetime.utcnow().isoformat(),
    }


def send_invitations(content_result: dict, plan_result: dict) -> list[dict]:
    """Send invitations to all guests."""
    email_data = content_result.get("email_invite", {})
    branding = content_result.get("branding", {})
    event_plan = plan_result.get("event_plan", {})

    subject = email_data.get("subject", f"You're Invited: {branding.get('event_title', 'Tech Event')}")
    html_body = email_data.get("html", "")

    project_id = os.getenv("GOOGLE_CLOUD_PROJECT", "")
    pubsub_topic = os.getenv("PUBSUB_TOPIC_INVITES", "send-invites")

    logs = []
    for guest in MOCK_GUESTS:
        # Personalize HTML
        personalized_html = html_body.replace("[First Name]", guest["name"].split()[0])

        # Queue via Pub/Sub
        pubsub_id = None
        if project_id:
            pubsub_id = publish_to_pubsub(project_id, pubsub_topic, {
                "to_email": guest["email"],
                "to_name": guest["name"],
                "subject": subject,
                "event_title": branding.get("event_title", ""),
                "event_date": event_plan.get("date", ""),
            })

        # Send email (real if SendGrid key, mock otherwise)
        if SENDGRID_API_KEY and SENDGRID_API_KEY != "your-sendgrid-api-key":
            send_result = send_via_sendgrid(guest["email"], guest["name"], subject, personalized_html)
        else:
            send_result = mock_send_email(guest["email"], guest["name"], subject)

        log_entry = {
            "guest": guest,
            "email_result": send_result,
            "pubsub_message_id": pubsub_id,
            "timestamp": datetime.utcnow().isoformat(),
        }
        logs.append(log_entry)

    return logs


def run(content_result: dict, plan_result: dict, db=None) -> dict[str, Any]:
    """Main entry point for the Executor Agent."""
    logger.info("📩 Executor Agent starting — sending invitations to %d guests", len(MOCK_GUESTS))

    invitation_logs = send_invitations(content_result, plan_result)

    sent_count = sum(1 for l in invitation_logs if "sent" in l["email_result"].get("status", ""))
    failed_count = len(invitation_logs) - sent_count

    result = {
        "agent": "executor",
        "total_guests": len(MOCK_GUESTS),
        "sent": sent_count,
        "failed": failed_count,
        "mode": "mock" if not SENDGRID_API_KEY or SENDGRID_API_KEY == "your-sendgrid-api-key" else "live",
        "invitation_logs": invitation_logs,
        "timestamp": datetime.utcnow().isoformat(),
    }

    if db is not None:
        try:
            doc_ref = db.collection("execution_log").document()
            doc_ref.set(result)
            result["firestore_id"] = doc_ref.id
            logger.info("💾 Execution log saved to Firestore: %s", doc_ref.id)
        except Exception as e:
            logger.warning("Firestore write failed: %s", e)

    logger.info("✅ Executor Agent done — %d/%d invitations sent", sent_count, len(MOCK_GUESTS))
    return result


if __name__ == "__main__":
    sample_content = {
        "branding": {"event_title": "Tunisia AI Summit 2026"},
        "email_invite": {
            "subject": "You're Invited: Tunisia AI Summit 2026",
            "html": "<h1>You're invited!</h1>",
        },
    }
    sample_plan = {
        "event_plan": {"date": "2026-06-20", "city": "Tunis"}
    }
    res = run(sample_content, sample_plan)
    print(json.dumps(res, indent=2))
