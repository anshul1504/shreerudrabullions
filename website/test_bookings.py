from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.admin.sites import site
from django.contrib.auth.models import User
from django.test import RequestFactory, TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .admin import RateBookingAdmin
from .models import AppSignupRequest, BookingSettings, RateBooking, WebsiteSettings

MOBILE = "9876543210"
PASSWORD = "Strong@1234"

RATE_ROWS = [
    {"key": "gold_999", "label": "GOLD 999", "metal": "Gold", "unit": "10 GM", "buy": "1,41,520", "sell": "1,42,553"},
    {"key": "silver_rtgs", "label": "SILVER RTGS", "metal": "Silver", "unit": "1 KG", "buy": "1,89,000", "sell": "1,90,000"},
    {"key": "gold_closed", "label": "GOLD CLOSED", "metal": "Gold", "unit": "10 GM", "buy": "", "sell": ""},
]


def rows_patch():
    return patch("website.booking_api.current_rate_rows", return_value=RATE_ROWS)


class PublicBrowsingTests(TestCase):
    def setUp(self):
        WebsiteSettings.objects.get_or_create(id=1, defaults={"site_name": "Test Site"})
        self.client = APIClient()

    def test_browsing_endpoints_work_without_login(self):
        with patch("website.api_views._fetch_market_bullion_rates", return_value={"market_open": False, "source": "", "updated": ""}):
            for path in ("/api/v1/home/", "/api/v1/about/", "/api/v1/live-rates/", "/api/v1/products/",
                         "/api/v1/categories/", "/api/v1/contact/", "/api/v1/bookings/settings/"):
                with self.subTest(path=path):
                    self.assertEqual(self.client.get(path).status_code, 200)

    def test_sending_an_enquiry_still_needs_login(self):
        response = self.client.post("/api/v1/contact/", {"message": "Hi"}, format="json")

        self.assertEqual(response.status_code, 401)


class InstantSignupTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def signup(self, mobile=MOBILE):
        return self.client.post(
            "/api/v1/auth/signup-request/",
            {"name": "Test Customer", "mobile": mobile, "password": PASSWORD, "confirm_password": PASSWORD, "fcm_token": "tok"},
            format="json",
        )

    def test_signup_creates_an_active_account_and_returns_tokens(self):
        response = self.signup()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], AppSignupRequest.STATUS_APPROVED)
        self.assertTrue(response.data["access"])
        user = User.objects.get(username=MOBILE)
        self.assertTrue(user.is_active)
        self.assertTrue(user.check_password(PASSWORD))
        login = self.client.post("/api/v1/auth/login/", {"mobile": MOBILE, "password": PASSWORD}, format="json")
        self.assertEqual(login.status_code, 200)

    def test_existing_account_cannot_sign_up_again(self):
        self.signup()

        response = self.signup()

        self.assertEqual(response.status_code, 400)

    def test_old_rejected_request_does_not_block_signup(self):
        AppSignupRequest.objects.create(name="Old", mobile=MOBILE, password_hash="x", status=AppSignupRequest.STATUS_REJECTED)

        response = self.signup()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(AppSignupRequest.objects.get(mobile=MOBILE).status, AppSignupRequest.STATUS_APPROVED)


class BookingTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username=MOBILE, password=PASSWORD, first_name="Tester")
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def quote(self, **overrides):
        payload = {"rate_key": "gold_999", "side": "buy", "quantity_grams": "10"}
        payload.update(overrides)
        with rows_patch():
            return self.client.post("/api/v1/bookings/quote/", payload, format="json")

    def book(self, token, note=""):
        return self.client.post("/api/v1/bookings/", {"quote_token": token, "note": note}, format="json")

    def test_quote_retry_returns_same_booking(self):
        token = self.quote().data["quote_token"]
        first, retry = self.book(token), self.book(token)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(retry.status_code, 200)
        self.assertEqual(first.data["booking"]["id"], retry.data["booking"]["id"])
        self.assertEqual(RateBooking.objects.count(), 1)

    def test_new_quotes_have_distinct_identifiers(self):
        self.assertNotEqual(self.quote().data["quote_token"], self.quote().data["quote_token"])

    def test_side_disabled_after_quote_is_rejected(self):
        token = self.quote().data["quote_token"]
        settings = BookingSettings.load()
        settings.allow_buy = False
        settings.save()
        self.assertEqual(self.book(token).status_code, 400)
        self.assertEqual(RateBooking.objects.count(), 0)

    def test_quote_needs_login(self):
        response = APIClient().post("/api/v1/bookings/quote/", {}, format="json")

        self.assertEqual(response.status_code, 401)

    def test_customer_buys_at_the_dealer_sell_rate(self):
        response = self.quote(side="buy", quantity_grams="5")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["rate"], "142553")
        self.assertEqual(response.data["amount"], "71276.50")

    def test_customer_sells_at_the_dealer_buy_rate(self):
        response = self.quote(side="sell", quantity_grams="10")

        self.assertEqual(response.data["rate"], "141520")
        self.assertEqual(response.data["amount"], "141520.00")

    def test_silver_is_priced_per_kilogram(self):
        response = self.quote(rate_key="silver_rtgs", quantity_grams="500")

        self.assertEqual(response.data["amount"], "95000.00")

    def test_booking_is_created_from_a_valid_quote(self):
        token = self.quote().data["quote_token"]

        response = self.book(token, note="Pickup tomorrow")

        self.assertEqual(response.status_code, 201)
        booking = RateBooking.objects.get()
        self.assertEqual(booking.status, RateBooking.STATUS_PENDING)
        self.assertEqual(booking.rate, Decimal("142553"))
        self.assertEqual(booking.amount, Decimal("142553.00"))
        self.assertEqual(booking.customer_note, "Pickup tomorrow")
        listed = self.client.get("/api/v1/bookings/").data["bookings"]
        self.assertEqual(listed[0]["id"], booking.id)

    def test_expired_quote_is_rejected(self):
        token = self.quote().data["quote_token"]
        settings = BookingSettings.load()

        with patch("django.core.signing.time.time", return_value=timezone.now().timestamp() + settings.rate_lock_seconds + 5):
            response = self.book(token)

        self.assertEqual(response.status_code, 400)
        self.assertIn("expired", response.data["detail"])
        self.assertFalse(RateBooking.objects.exists())

    def test_quote_cannot_be_used_by_another_customer(self):
        token = self.quote().data["quote_token"]
        other = User.objects.create_user(username="9123456780", password=PASSWORD)
        self.client.force_authenticate(other)

        response = self.book(token)

        self.assertEqual(response.status_code, 400)
        self.assertFalse(RateBooking.objects.exists())

    def test_tampered_quote_is_rejected(self):
        token = self.quote().data["quote_token"]

        response = self.book(token[:-2] + "xx")

        self.assertEqual(response.status_code, 400)

    def test_closed_market_rate_cannot_be_booked(self):
        response = self.quote(rate_key="gold_closed")

        self.assertEqual(response.status_code, 400)

    def test_quantity_limits_apply(self):
        settings = BookingSettings.load()
        settings.max_gold_grams = 50
        settings.save()

        response = self.quote(quantity_grams="60")

        self.assertEqual(response.status_code, 400)

    def test_disabled_side_is_rejected(self):
        settings = BookingSettings.load()
        settings.allow_sell = False
        settings.save()

        response = self.quote(side="sell")

        self.assertEqual(response.status_code, 400)

    def test_bookings_switched_off(self):
        settings = BookingSettings.load()
        settings.is_enabled = False
        settings.save()

        response = self.quote()

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["detail"], settings.closed_message)

    def test_daily_limit_counts_active_bookings(self):
        settings = BookingSettings.load()
        settings.max_amount_per_day = Decimal("200000")
        settings.save()
        self.book(self.quote(quantity_grams="10").data["quote_token"])

        response = self.quote(quantity_grams="10")

        self.assertEqual(response.status_code, 400)
        self.assertIn("daily limit", response.data["detail"])

    def test_customer_can_cancel_a_pending_booking(self):
        booking_id = self.book(self.quote().data["quote_token"]).data["booking"]["id"]

        response = self.client.post(f"/api/v1/bookings/{booking_id}/cancel/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(RateBooking.objects.get().status, RateBooking.STATUS_CANCELLED)
        again = self.client.post(f"/api/v1/bookings/{booking_id}/cancel/")
        self.assertEqual(again.status_code, 400)


class BookingAdminTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username=MOBILE, password=PASSWORD)
        AppSignupRequest.objects.create(name="Tester", mobile=MOBILE, password_hash="x", fcm_token="device-token",
                                        status=AppSignupRequest.STATUS_APPROVED)
        self.booking = RateBooking.objects.create(
            user=self.user, side=RateBooking.SIDE_BUY, rate_key="gold_999", rate_label="GOLD 999", metal="Gold",
            unit="10 GM", unit_grams=Decimal("10"), quantity_grams=Decimal("10"), rate=Decimal("142553"),
            amount=Decimal("142553"), rate_quoted_at=timezone.now() - timedelta(minutes=1),
        )
        self.admin = RateBookingAdmin(RateBooking, site)
        self.request = RequestFactory().get("/")
        self.request._messages = []
        self.admin.message_user = lambda *args, **kwargs: None

    def test_confirm_action_updates_status_and_notifies_customer(self):
        with patch("website.admin.send_push_notification") as push:
            self.admin.confirm_bookings(self.request, RateBooking.objects.all())

        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, RateBooking.STATUS_CONFIRMED)
        self.assertIsNotNone(self.booking.reviewed_at)
        push.assert_called_once()
        self.assertEqual(push.call_args.args[0], "device-token")

    def test_reject_action_skips_non_pending_bookings(self):
        self.booking.status = RateBooking.STATUS_CANCELLED
        self.booking.save()

        with patch("website.admin.send_push_notification") as push:
            self.admin.reject_bookings(self.request, RateBooking.objects.all())

        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, RateBooking.STATUS_CANCELLED)
        push.assert_not_called()


class CurrentRateRowsTests(TestCase):
    def test_returns_the_rate_rows_from_the_market_feed(self):
        from .booking_api import current_rate_rows

        market = {"market_open": True, "source": "test", "updated": "now", "gold_10gm_bid": 140000, "gold_10gm_ask": 141000,
                  "silver_1kg_bid": 180000, "silver_1kg_ask": 181000}
        with patch("website.booking_api._fetch_market_bullion_rates", return_value=market):
            rows = current_rate_rows()

        gold = next(row for row in rows if row["key"] == "gold_999")
        self.assertEqual(gold["metal"], "Gold")
        self.assertEqual(gold["unit"], "10 GM")
        self.assertTrue(gold["buy"])


class FormatGramsTests(TestCase):
    def test_whole_and_fractional_grams_have_no_exponent(self):
        from .booking_api import format_grams

        self.assertEqual(format_grams(Decimal("10.000")), "10")
        self.assertEqual(format_grams(Decimal("1000")), "1000")
        self.assertEqual(format_grams(Decimal("2.500")), "2.5")
