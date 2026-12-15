"""Send portfolio notifications using the Resend HTTPS API."""
import json
import logging
from http.client import HTTPException, HTTPSConnection

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


def notify_owner(message):
    """True means provider acceptance, not delivery to the recipient's inbox."""
    if message.email_sent:
        return True
    if not settings.RESEND_API_KEY or not message.recipient_email:
        return False

    payload = {
        "from": settings.RESEND_FROM_EMAIL,
        "to": [message.recipient_email],
        "reply_to": message.email,
        "subject": "Portfolio contact: " + " ".join(message.subject.splitlines()),
        "text": f"From: {message.name} <{message.email}>\n\n{message.message}",
    }
    headers = {
        "Authorization": f"Bearer {settings.RESEND_API_KEY}",
        "Content-Type": "application/json",
        "User-Agent": "PortfolioStudio/1.0",
        "Idempotency-Key": f"contact-{message.pk}-{message.created_at.isoformat()}",
    }
    client = HTTPSConnection("api.resend.com", timeout=4)
    try:
        client.request("POST", "/emails", body=json.dumps(payload).encode(), headers=headers)
        response = client.getresponse()
        if not 200 <= response.status < 300:
            logger.warning("Resend rejected contact %s (HTTP %s)", message.pk, response.status)
            return False
        result = json.loads(response.read())
        if not isinstance(result, dict) or not result.get("id"):
            logger.warning("Resend returned no ID for contact %s", message.pk)
            return False
    except (OSError, HTTPException, ValueError) as exc:
        # Do not expose request headers or visitor details in logs.
        logger.warning("Resend unavailable for contact %s (%s)", message.pk, type(exc).__name__)
        return False
    finally:
        client.close()

    message.email_sent = True
    message.updated_at = timezone.now()
    message.save(update_fields=["email_sent", "updated_at"])
    return True
