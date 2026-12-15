import base64
import logging

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.db import DatabaseError
from django.utils.crypto import salted_hmac
from django.views.decorators.debug import sensitive_variables

from .models import NotificationSettings

logger = logging.getLogger(__name__)


def _cipher(profile_id):
    # Separate the encryption key from Django's session signer and other profiles.
    material = salted_hmac("portfolio.resend.v1", str(profile_id), algorithm="sha256").digest()
    return Fernet(base64.urlsafe_b64encode(material))


@sensitive_variables()
def set_key(profile, key):
    token = _cipher(profile.pk).encrypt(key.encode()).decode()
    NotificationSettings.objects.update_or_create(profile=profile, defaults={"encrypted_key": token})


@sensitive_variables()
def get_key(profile_id):
    if profile_id:
        try:
            token = NotificationSettings.objects.filter(profile_id=profile_id).values_list(
                "encrypted_key", flat=True
            ).first()
        except DatabaseError:
            logger.error("Notification storage unavailable")
            return ""
        if token:
            try:
                return _cipher(profile_id).decrypt(token.encode()).decode()
            except InvalidToken:
                logger.warning("Resend key requires replacement for profile %s", profile_id)
                return ""
    return settings.RESEND_API_KEY
