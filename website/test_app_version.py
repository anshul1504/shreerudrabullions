from django.test import TestCase

from .app_version import clear_cache
from .models import AppUpdateSettings


class AppVersionGateTests(TestCase):
    url = "/api/v1/live-rates/"

    def set_min(self, value):
        AppUpdateSettings.objects.update_or_create(pk=1, defaults={"min_android_version_code": value})
        clear_cache()

    def tearDown(self):
        clear_cache()

    def test_off_by_default(self):
        clear_cache()
        response = self.client.get(self.url, HTTP_USER_AGENT="okhttp/4.12.0")
        self.assertNotEqual(response.status_code, 426)

    def test_old_android_without_header_is_blocked_with_message(self):
        self.set_min(13)
        response = self.client.get(self.url, HTTP_USER_AGENT="okhttp/4.12.0")
        self.assertEqual(response.status_code, 426)
        self.assertTrue(response.json()["update_required"])
        self.assertIn("Play Store", response.json()["detail"])

    def test_header_version_below_minimum_is_blocked(self):
        self.set_min(14)
        response = self.client.get(self.url, HTTP_USER_AGENT="okhttp/4.12.0", HTTP_X_APP_VERSION_CODE="13")
        self.assertEqual(response.status_code, 426)
        self.assertEqual(response.json()["min_version_code"], 14)

    def test_current_android_passes(self):
        self.set_min(13)
        response = self.client.get(self.url, HTTP_USER_AGENT="okhttp/4.12.0", HTTP_X_APP_VERSION_CODE="13")
        self.assertNotEqual(response.status_code, 426)

    def test_ios_and_browsers_are_never_blocked(self):
        self.set_min(99)
        for agent in ("ShreeRudra/5 CFNetwork/1568 Darwin/24.0.0", "Mozilla/5.0"):
            self.assertNotEqual(self.client.get(self.url, HTTP_USER_AGENT=agent).status_code, 426)

    def test_website_pages_are_not_gated(self):
        self.set_min(99)
        self.assertNotEqual(self.client.get("/", HTTP_USER_AGENT="okhttp/4.12.0").status_code, 426)
