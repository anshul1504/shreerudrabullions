from unittest.mock import MagicMock, patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from firebase_admin import messaging

from .models import DeviceToken, PushBroadcast


def _fcm_result(*ok):
    responses = []
    for success in ok:
        response = MagicMock(success=success)
        response.exception = None if success else messaging.UnregisteredError("gone")
        responses.append(response)
    return MagicMock(responses=responses)


@patch("website.push_notifications._get_firebase_app", return_value=object())
class CustomNotificationAdminTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("boss", "boss@example.com", "pass12345")
        self.client.force_login(self.admin)
        self.customer = User.objects.create_user("9876500001", first_name="Ramesh")
        DeviceToken.objects.create(token="guest-phone", app=DeviceToken.APP_CUSTOMER)
        DeviceToken.objects.create(token="ramesh-phone", user=self.customer, app=DeviceToken.APP_CUSTOMER, platform="ios")
        DeviceToken.objects.create(token="admin-phone", user=self.admin, app=DeviceToken.APP_ADMIN)
        self.add_url = reverse("admin:website_pushbroadcast_add")

    def send(self, **fields):
        data = {"title": "Diwali offer", "message": "Making charges 20% off till Sunday.", "audience": "all", "open_screen": "home"}
        data.update(fields)
        return self.client.post(self.add_url, data, follow=True)

    def test_add_page_is_available(self, _app):
        self.assertEqual(self.client.get(self.add_url).status_code, 200)

    @patch("website.push_notifications.messaging.send_each_for_multicast")
    def test_everyone_gets_it_but_not_admin_phones(self, multicast, _app):
        multicast.return_value = _fcm_result(True, True)
        response = self.send()
        message = multicast.call_args.args[0]
        self.assertCountEqual(message.tokens, ["guest-phone", "ramesh-phone"])
        self.assertEqual(message.notification.title, "Diwali offer")
        self.assertEqual(message.data["type"], "announcement")
        broadcast = PushBroadcast.objects.get()
        self.assertEqual((broadcast.devices, broadcast.delivered, broadcast.sent_by), (2, 2, self.admin))
        self.assertIsNotNone(broadcast.sent_at)
        self.assertContains(response, "Notification sent to 2 of 2 phones.")

    @patch("website.push_notifications.messaging.send_each_for_multicast")
    def test_logged_in_only_and_live_rates_screen(self, multicast, _app):
        multicast.return_value = _fcm_result(True)
        self.send(audience="logged_in", open_screen="rates")
        message = multicast.call_args.args[0]
        self.assertEqual(message.tokens, ["ramesh-phone"])
        self.assertEqual(message.data["type"], "rate_alert")

    @patch("website.push_notifications.messaging.send_each_for_multicast")
    def test_one_customer_requires_a_customer(self, multicast, _app):
        response = self.send(audience="customer")
        self.assertContains(response, "Choose the customer to send to.")
        self.assertFalse(PushBroadcast.objects.exists())
        multicast.assert_not_called()

        multicast.return_value = _fcm_result(True)
        self.send(audience="customer", customer=self.customer.pk)
        self.assertEqual(multicast.call_args.args[0].tokens, ["ramesh-phone"])

    @patch("website.push_notifications.messaging.send_each_for_multicast")
    def test_uninstalled_phones_are_removed(self, multicast, _app):
        multicast.return_value = _fcm_result(True, False)
        self.send()
        self.assertEqual(PushBroadcast.objects.get().delivered, 1)
        self.assertEqual(DeviceToken.objects.filter(app=DeviceToken.APP_CUSTOMER).count(), 1)

    @patch("website.push_notifications.messaging.send_each_for_multicast")
    def test_sent_notification_cannot_be_edited_or_resent(self, multicast, _app):
        multicast.return_value = _fcm_result(True, True)
        self.send()
        broadcast = PushBroadcast.objects.get()
        change_url = reverse("admin:website_pushbroadcast_change", args=[broadcast.pk])
        self.client.post(change_url, {"title": "Changed", "message": "x", "audience": "all", "open_screen": "home"})
        broadcast.refresh_from_db()
        self.assertEqual(broadcast.title, "Diwali offer")
        self.assertEqual(multicast.call_count, 1)
