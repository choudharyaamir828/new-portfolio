"""Send portfolio notifications using the Resend HTTPS API."""
import json
import logging
from http.client import HTTPException, HTTPSConnection
from uuid import uuid4

from django.conf import settings
from django.views.decorators.debug import sensitive_variables

from .credentials import get_key

logger = logging.getLogger(__name__)


@sensitive_variables()
def _send(profile_id, recipient, subject, text, request_id, reply_to=None):
    key = get_key(profile_id)
    if not key or not recipient:
        return False
    payload = {
        "from": settings.RESEND_FROM_EMAIL,
        "to": [recipient],
        "subject": subject,
        "text": text,
    }
    if reply_to:
        payload["reply_to"] = reply_to
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "User-Agent": "PortfolioStudio/1.0",
        "Idempotency-Key": request_id,
    }
    client = HTTPSConnection("api.resend.com", timeout=4)
    try:
        client.request("POST", "/emails", body=json.dumps(payload).encode(), headers=headers)
        response = client.getresponse()
        if not 200 <= response.status < 300:
            logger.warning("Resend rejected %s (HTTP %s)", request_id, response.status)
            return False
        result = json.loads(response.read())
        return isinstance(result, dict) and bool(result.get("id"))
    except (OSError, HTTPException, ValueError) as exc:
        logger.warning("Resend unavailable for %s (%s)", request_id, type(exc).__name__)
        return False
    finally:
        client.close()


def send_test(profile):
    return _send(profile.pk, profile.email, "Portfolio Studio test",
                 "Your portfolio can send email notifications through Resend.", f"test-{uuid4()}")


def notify_owner(message):
    """True means provider acceptance, not delivery to the recipient's inbox."""
    if message.email_sent:
        return True
    accepted = _send(
        message.profile_id, message.recipient_email,
        "Portfolio contact: " + " ".join(message.subject.splitlines()),
        f"From: {message.name} <{message.email}>\n\n{message.message}",
        f"contact-{message.pk}-{message.created_at.isoformat()}", reply_to=message.email,
    )
    if accepted:
        message.email_sent = True
        message.save(update_fields=["email_sent", "updated_at"])
    return accepted
