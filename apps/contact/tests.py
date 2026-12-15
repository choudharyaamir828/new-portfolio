import json
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings

from apps.about.models import Profile
from apps.contact.models import ContactMessage
from apps.contact.notifications import notify_owner


@override_settings(RESEND_API_KEY="test-key", RESEND_FROM_EMAIL="studio@example.org")
class NotificationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.profile = Profile.objects.create(username="owner", email="owner@example.org")
        connection = patch("apps.contact.notifications.HTTPSConnection")
        self.client_mock = connection.start().return_value
        self.addCleanup(connection.stop)
        self.response = self.client_mock.getresponse.return_value
        self.response.status = 200
        self.response.read.return_value = b'{"id":"test-message"}'

    def submit(self):
        response = self.client.post("/api/v1/contact/?username=owner", {
            "name": "Visitor", "email": "visitor@example.org", "subject": "Project",
            "message": "Please contact me.", "recipient_email": "untrusted@example.org",
        })
        self.assertEqual(response.status_code, 201)
        saved = ContactMessage.objects.get(profile=self.profile)
        self.assertEqual(response.json()["data"]["email_sent"], saved.email_sent)
        return saved

    def test_notification(self):
        saved = self.submit()
        self.assertTrue(saved.email_sent)
        request = self.client_mock.request.call_args
        self.assertEqual(request.args, ("POST", "/emails"))
        payload = json.loads(request.kwargs["body"])
        self.assertEqual(payload["to"], [self.profile.email])
        self.assertEqual(payload["reply_to"], saved.email)
        self.assertEqual(payload["from"], "studio@example.org")
        self.assertIn(saved.message, payload["text"])
        self.assertTrue(notify_owner(saved))
        self.client_mock.request.assert_called_once()

    @override_settings(RESEND_API_KEY="")
    def test_missing_key(self):
        self.assertFalse(self.submit().email_sent)
        self.client_mock.request.assert_not_called()

    def test_rejected_then_retry(self):
        self.response.status = 403
        saved = self.submit()
        self.assertFalse(saved.email_sent)
        self.response.status = 200
        self.assertTrue(notify_owner(saved))
        keys = [c.kwargs["headers"]["Idempotency-Key"] for c in self.client_mock.request.call_args_list]
        self.assertEqual(keys[0], keys[1])

    def test_timeout(self):
        self.client_mock.request.side_effect = TimeoutError()
        self.assertFalse(self.submit().email_sent)

    def test_missing_receipt(self):
        self.response.read.return_value = b'{}'
        self.assertFalse(self.submit().email_sent)
