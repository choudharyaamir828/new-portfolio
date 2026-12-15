from django.conf import settings
from rest_framework.generics import CreateAPIView
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.throttling import ScopedRateThrottle

from apps.about.models import Profile
from apps.contact.models import ContactMessage
from apps.contact.serializers import ContactMessageSerializer
from apps.contact.notifications import notify_owner


class ContactMessageCreateView(CreateAPIView):
    """Save the contact message before requesting a notification through the profile’s Resend settings."""

    queryset = ContactMessage.objects.all()
    serializer_class = ContactMessageSerializer
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "contact"
    http_method_names = ["post", "options"]

    def perform_create(self, serializer):
        username = self.request.query_params.get("username", "").strip()
        profile = None

        if username:
            profile = Profile.objects.filter(username=username).first()
            if profile is None:
                raise ValidationError({"username": "Profile not found for the given username."})

        recipient_email = (
            (profile.email if profile and profile.email else "")
            or settings.CONTACT_FALLBACK_EMAIL
        )

        message = serializer.save(profile=profile, recipient_email=recipient_email)
        notify_owner(message)
