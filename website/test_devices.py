from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from .models import ContactEnquiry, DeviceToken, RateAlertSettings
from .push_notifications import customer_tokens


class DeviceTokenTests(TestCase):
    def setUp(self):
        self.api = APIClient()
        self.user = User.objects.create_user("9000000001", password="x")

    def test_rate_alert_default_is_fifty_rupees(self):
        self.assertEqual(RateAlertSettings.load().threshold, Decimal("50"))

    def test_signed_in_device_is_linked_and_signed_out_call_detaches(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(self.user).access_token}")
        self.assertEqual(self.api.post("/api/v1/devices/", {"token": "abc"}, format="json").status_code, 200)
        self.assertEqual(customer_tokens(self.user), ["abc"])
        self.api.credentials()
        self.api.post("/api/v1/devices/", {"token": "abc"}, format="json")
        self.assertIsNone(DeviceToken.objects.get(token="abc").user)
        self.assertEqual(customer_tokens(self.user), [])

    def test_empty_token_is_rejected(self):
        self.assertEqual(self.api.post("/api/v1/devices/", {"token": ""}, format="json").status_code, 400)

    def test_admin_device_needs_staff_session(self):
        self.assertEqual(self.client.post("/admin-app/device/", {"token": "t1"}).status_code, 403)
        staff = User.objects.create_user("desk", password="x", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.post("/admin-app/device/", {"token": "t1"}).status_code, 200)
        self.assertEqual(DeviceToken.objects.get(token="t1").app, DeviceToken.APP_ADMIN)

    @patch("website.push_notifications.send_push_notification", return_value=True)
    def test_new_enquiry_alerts_admin_devices_only(self, push):
        staff = User.objects.create_user("desk", password="x", is_staff=True)
        DeviceToken.objects.create(token="admin-phone", user=staff, app=DeviceToken.APP_ADMIN)
        DeviceToken.objects.create(token="customer-phone", user=self.user)
        with self.captureOnCommitCallbacks(execute=True):
            ContactEnquiry.objects.create(name="Ravi", email="r@example.com", message="Need 1 kg silver")
        self.assertEqual([c.args[0] for c in push.call_args_list], ["admin-phone"])
        self.assertEqual(push.call_args.kwargs["channel"], "admin_alerts")
