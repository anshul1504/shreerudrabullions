from django.test import TestCase
from rest_framework.test import APIRequestFactory
from unittest.mock import patch

from website.api_views import LiveRatesAPIView
from website.models import WebsiteSettings, BookingSettings
from website.admin import WebsiteSettingsAdmin


class RateMarqueeTests(TestCase):
    def test_both_marquees_follow_admin_content_including_blank(self):
        site = WebsiteSettings.objects.create(rates_marquee_top="Welcome • Trade timings 10–6", rates_marquee_bottom="Desk confirmation required")
        for top, bottom in ((site.rates_marquee_top, site.rates_marquee_bottom), ("", "")):
            site.rates_marquee_top, site.rates_marquee_bottom = top, bottom
            site.save()
            with patch("website.api_views._fetch_market_bullion_rates", return_value={}), patch("website.api_views.get_bullion_rate_rows", return_value=([], "test", "now")):
                response = LiveRatesAPIView.as_view()(APIRequestFactory().get("/api/v1/live-rates/"))
            self.assertEqual(response.status_code, 200)
            self.assertIn("no-store", response["Cache-Control"])
            self.assertEqual(response.data["marquee_top"], top)
            self.assertEqual(response.data["marquee_bottom"], bottom)

    def test_admin_exposes_both_marquees(self):
        section = dict(WebsiteSettingsAdmin.fieldsets)["Live Rates marquees"]
        self.assertEqual(section["fields"], ("rates_marquee_top", "rates_marquee_bottom"))

    def test_closed_booking_modes_are_reflected_in_marquee_and_side_controls(self):
        WebsiteSettings.objects.create(rates_marquee_bottom="Desk announcement")
        settings = BookingSettings.load()
        settings.closed_message = "Buy sell abhi open nahi hai"
        for enabled, buy, sell in ((False, True, True), (True, False, False), (True, False, True), (True, True, False), (True, True, True)):
            settings.is_enabled, settings.allow_buy, settings.allow_sell = enabled, buy, sell
            settings.save()
            with patch("website.api_views._fetch_market_bullion_rates", return_value={}), patch("website.api_views.get_bullion_rate_rows", return_value=([], "test", "now")):
                data = LiveRatesAPIView.as_view()(APIRequestFactory().get("/api/v1/live-rates/")).data
            self.assertEqual(data["buy_booking_open"], enabled and buy)
            self.assertEqual(data["sell_booking_open"], enabled and sell)
            self.assertIn("Desk announcement", data["marquee_bottom"])
            if not enabled or not (buy or sell):
                self.assertIn(settings.closed_message, data["marquee_bottom"])
            elif buy and sell:
                self.assertEqual(data["booking_notice"], "")
            else:
                self.assertIn("closed", data["booking_notice"])
