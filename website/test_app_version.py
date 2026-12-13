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
        self.assertIn("update the app", response.json()["detail"])
        self.assertIn("play.google.com", response.json()["store_url"])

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


class IosVersionGateTests(TestCase):
    url = "/api/v1/live-rates/"

    def setUp(self):
        AppUpdateSettings.objects.update_or_create(pk=1, defaults={"min_ios_build": 5, "app_store_url": "https://apps.apple.com/app/id1"})
        clear_cache()

    def tearDown(self):
        clear_cache()

    def test_old_ios_build_from_user_agent_is_blocked(self):
        response = self.client.get(self.url, HTTP_USER_AGENT="ShreeRudraBullion/3 CFNetwork/3826.500.111 Darwin/24.4.0")
        self.assertEqual(response.status_code, 426)
        self.assertEqual(response.json()["platform"], "ios")
        self.assertEqual(response.json()["store_url"], "https://apps.apple.com/app/id1")

    def test_ios_header_build_at_minimum_passes(self):
        response = self.client.get(self.url, HTTP_USER_AGENT="ShreeRudraBullion/5 CFNetwork/1 Darwin/1",
                                   HTTP_X_APP_PLATFORM="ios", HTTP_X_APP_VERSION_CODE="5")
        self.assertNotEqual(response.status_code, 426)

    def test_ios_minimum_does_not_block_android(self):
        response = self.client.get(self.url, HTTP_USER_AGENT="okhttp/4.12.0", HTTP_X_APP_PLATFORM="android", HTTP_X_APP_VERSION_CODE="1")
        self.assertNotEqual(response.status_code, 426)
