from unittest.mock import patch
from django.test import TestCase
from django.contrib.auth.models import User
from django.db import transaction
from .models import AppSignupRequest, Order, RateBooking
from django.utils import timezone


class NotificationEventTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='9876500000')
        AppSignupRequest.objects.create(mobile=self.user.username, name='Customer', fcm_token='test-token')
        self.order = Order.objects.create(user=self.user, subtotal=100, total=100, name='Customer', phone=self.user.username)

    @patch('website.notification_events.send_push_notification')
    def test_payment_change_notifies_once_after_commit(self, push):
        with self.captureOnCommitCallbacks(execute=True):
            self.order.payment_status = Order.PAYMENT_PAID
            self.order.save()
            push.assert_not_called()
        push.assert_called_once()
        self.assertEqual(push.call_args.args[3]['type'], 'payment_status')
        with self.captureOnCommitCallbacks(execute=True):
            self.order.save()
        push.assert_called_once()

    @patch('website.notification_events.send_push_notification')
    def test_rollback_does_not_send(self, push):
        with self.captureOnCommitCallbacks(execute=True):
            try:
                with transaction.atomic():
                    self.order.payment_status = Order.PAYMENT_PAID
                    self.order.save()
                    raise ValueError('rollback')
            except ValueError:
                pass
        push.assert_not_called()

    @patch('website.notification_events.send_push_notification')
    def test_tracking_only_change_notifies_without_status_transition(self, push):
        with self.captureOnCommitCallbacks(execute=True):
            self.order.tracking_info = 'Courier ABC123'
            self.order.save()
        push.assert_called_once()
        self.assertIn('ABC123', push.call_args.args[2])

    @patch('website.notification_events.send_push_notification')
    def test_booking_received_and_cancelled(self, push):
        with self.captureOnCommitCallbacks(execute=True):
            booking = RateBooking.objects.create(user=self.user, side='buy', rate_key='gold_rtgs', rate_label='Gold', metal='Gold', unit='10 GM', unit_grams=10, quantity_grams=10, rate=100, amount=100, rate_quoted_at=timezone.now())
        self.assertEqual(push.call_count, 1)
        with self.captureOnCommitCallbacks(execute=True):
            booking.status = RateBooking.STATUS_CANCELLED
            booking.save()
        self.assertEqual(push.call_count, 2)
