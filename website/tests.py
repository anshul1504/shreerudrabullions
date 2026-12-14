import time
from django.core import signing
from django.test import TestCase, override_settings
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from django.urls import reverse
from unittest.mock import patch
import json

from .models import AppSignupRequest, ContactEnquiry, Product, ProductCategory, WebsiteSettings


class WebsiteSmokeTests(TestCase):
    def setUp(self):
        WebsiteSettings.objects.get_or_create(id=1, defaults={"site_name": "Test Site"})

    def test_home_page_loads(self):
        response = self.client.get(reverse("website:home"))
        self.assertEqual(response.status_code, 200)

    def test_category_list_page_loads(self):
        response = self.client.get(reverse("website:category_list"))
        self.assertEqual(response.status_code, 200)

    def test_category_list_handles_invalid_numeric_filters(self):
        response = self.client.get(reverse("website:category_list"), {"min_price": "bad"})
        self.assertEqual(response.status_code, 200)

    def test_shop_page_loads(self):
        response = self.client.get(reverse("website:shop"))
        self.assertEqual(response.status_code, 200)

    def test_bullion_rates_page_loads(self):
        response = self.client.get(reverse("website:bullion_rates"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "SILVER PETI TUKDA")
        self.assertContains(response, "GOLD RTGS")

    def test_non_live_page_does_not_fetch_market_rates(self):
        with patch("website.views._fetch_market_bullion_rates") as fetch_rates:
            response = self.client.get(reverse("website:home"))

        self.assertEqual(response.status_code, 200)
        fetch_rates.assert_not_called()
        self.assertContains(response, 'data-header-rate-row="gold_rtgs"')
        self.assertContains(response, 'data-header-rate-row="silver_rtgs"')
        self.assertContains(response, "refreshHeaderTicker();")

    def test_live_rates_page_fetches_market_rates_once(self):
        market = {
            "gold_10gm": 1000,
            "gold_10gm_bid": 990,
            "gold_10gm_ask": 1010,
            "silver_1kg": 2000,
            "silver_1kg_bid": 1990,
            "silver_1kg_ask": 2010,
            "gold_10gm_high": 1100,
            "gold_10gm_low": 900,
            "silver_1kg_high": 2100,
            "silver_1kg_low": 1900,
            "usd_inr": 83.123,
            "gold_usd": 2300,
            "silver_usd": 30,
            "source": "Test",
            "updated": "Now",
        }
        with patch("website.views._fetch_market_bullion_rates", return_value=market) as fetch_rates:
            response = self.client.get(reverse("website:bullion_rates"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(fetch_rates.call_count, 1)

    def test_live_rates_hides_inactive_admin_rows(self):
        site = WebsiteSettings.objects.get(id=1)
        site.gold_rtgs_is_active = False
        site.save()

        response = self.client.get(reverse("website:bullion_rates"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "GOLD RTGS")
        self.assertContains(response, "SILVER PETI TUKDA")

    def test_inactive_rows_do_not_hide_featured_market_rates(self):
        site = WebsiteSettings.objects.get(id=1)
        site.gold_rtgs_is_active = False
        site.silver_rtgs_is_active = False
        site.save()
        market = {
            "gold_10gm": 155932,
            "gold_10gm_bid": 155851,
            "gold_10gm_ask": 156013,
            "silver_1kg": 267064,
            "silver_1kg_bid": 267000,
            "silver_1kg_ask": 267127,
            "gold_10gm_high": 156013,
            "gold_10gm_low": 156012,
            "silver_1kg_high": 269400,
            "silver_1kg_low": 263900,
            "usd_inr": 94.64,
            "gold_usd": 4538.52,
            "silver_usd": 75.32,
            "source": "Test",
            "updated": "Now",
            "market_open": True,
        }

        with patch("website.views._fetch_market_bullion_rates", return_value=market):
            response = self.client.get(reverse("website:bullion_rates"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "SILVER RTGS</div>")
        self.assertContains(response, "155932")
        self.assertContains(response, "267064")

    def test_live_rates_market_closed_shows_dash_for_buy_sell(self):
        market = {
            "gold_10gm": 1000,
            "gold_10gm_bid": None,
            "gold_10gm_ask": None,
            "silver_1kg": 2000,
            "silver_1kg_bid": None,
            "silver_1kg_ask": None,
            "gold_10gm_high": 1100,
            "gold_10gm_low": 900,
            "silver_1kg_high": 2100,
            "silver_1kg_low": 1900,
            "usd_inr": 83.123,
            "gold_usd": 2300,
            "silver_usd": 30,
            "source": "Test",
            "updated": "Closed",
            "market_open": False,
        }
        with patch("website.views._fetch_market_bullion_rates", return_value=market):
            response = self.client.get(reverse("website:bullion_rates_data"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertFalse(payload["market_open"])
        self.assertEqual(payload["our_rate_rows"][0]["buy"], "")
        self.assertEqual(payload["our_rate_rows"][0]["sell"], "")

    def test_rate_side_visibility_hides_only_selected_value(self):
        site = WebsiteSettings.objects.get(id=1)
        site.gold_rtgs_buy_is_visible = False
        site.save(update_fields=["gold_rtgs_buy_is_visible"])
        market = {
            "gold_10gm": 1000,
            "gold_10gm_bid": 990,
            "gold_10gm_ask": 1010,
            "silver_1kg": 2000,
            "source": "Test",
            "updated": "Now",
            "market_open": True,
        }
        with patch("website.views._fetch_market_bullion_rates", return_value=market):
            payload = self.client.get(reverse("website:bullion_rates_data")).json()

        row = next(row for row in payload["rate_rows"] if row["key"] == "gold_rtgs")
        self.assertEqual(row["buy"], "")
        self.assertEqual(row["sell"], "1010")

    def test_silver_kacchi_sell_is_regular_visible_rate(self):
        market = {
            "gold_10gm": 1000,
            "silver_1kg": 2000,
            "silver_1kg_bid": 1990,
            "silver_1kg_ask": 2010,
            "source": "Test",
            "updated": "Now",
            "market_open": True,
        }
        with patch("website.views._fetch_market_bullion_rates", return_value=market):
            payload = self.client.get(reverse("website:bullion_rates_data")).json()

        row = next(row for row in payload["rate_rows"] if row["key"] == "silver_kacchi_50_90")
        self.assertEqual(row["sell"], "2010")

    def test_all_rate_visibility_modes_on_website_and_mobile_api(self):
        from website.admin import LiveRateSettingsAdmin
        from website.api_views import LiveRatesAPIView
        from rest_framework.test import APIRequestFactory, force_authenticate

        keys = LiveRateSettingsAdmin.LiveRateSettingsForm.PRODUCT_LABELS
        market = {
            "gold_10gm": 1000, "gold_10gm_bid": 990, "gold_10gm_ask": 1010,
            "silver_1kg": 2000, "silver_1kg_bid": 1990, "silver_1kg_ask": 2010,
            "source": "Test", "updated": "Now", "market_open": True,
        }
        for buy_visible, sell_visible in ((True, True), (True, False), (False, True), (False, False)):
            with self.subTest(buy=buy_visible, sell=sell_visible):
                updates = {}
                for key in keys:
                    updates[f"{key}_buy_is_visible"] = buy_visible
                    updates[f"{key}_sell_is_visible"] = sell_visible
                WebsiteSettings.objects.filter(pk=1).update(**updates)
                with patch("website.views._fetch_market_bullion_rates", return_value=market):
                    payload = self.client.get(reverse("website:bullion_rates_data")).json()
                request = APIRequestFactory().get("/api/v1/live-rates/")
                force_authenticate(request, user=User(username="visibility-test"))
                with patch("website.api_views._fetch_market_bullion_rates", return_value=market):
                    mobile = LiveRatesAPIView.as_view()(request)
                self.assertEqual(mobile.status_code, 200)
                for rows in (payload["rate_rows"], payload["our_rate_rows"], mobile.data["rows"]):
                    self.assertEqual({row["key"] for row in rows}, set(keys) if buy_visible or sell_visible else set())
                    for row in rows:
                        self.assertEqual(bool(row["buy"]), buy_visible)
                        self.assertEqual(bool(row["sell"]), sell_visible)

    def test_admin_visibility_page_saves_independent_buy_sell_options(self):
        from website.admin import LiveRateSettingsAdmin

        user = User.objects.create_superuser("visibility-admin", "admin@example.com", "TestPass123!")
        self.client.force_login(user)
        url = reverse("admin:website_liveratesettings_change", args=(1,)) + "?section=visibility"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        form = response.context["adminform"].form
        site = WebsiteSettings.objects.get(pk=1)
        data = {name: "on" for name in form.fields if getattr(site, name)}
        keys = list(LiveRateSettingsAdmin.LiveRateSettingsForm.PRODUCT_LABELS)
        for key, (buy, sell) in zip(keys, ((True, True), (True, False), (False, True), (False, False))):
            for side, visible in (("buy", buy), ("sell", sell)):
                name = f"{key}_{side}_is_visible"
                self.assertContains(response, f'name="{name}"')
                if visible:
                    data[name] = "on"
                else:
                    data.pop(name, None)
        response = self.client.post(url, {**data, "_save": "Save"})
        self.assertEqual(response.status_code, 302)
        site.refresh_from_db()
        for key, (buy, sell) in zip(keys, ((True, True), (True, False), (False, True), (False, False))):
            self.assertEqual(getattr(site, f"{key}_buy_is_visible"), buy)
            self.assertEqual(getattr(site, f"{key}_sell_is_visible"), sell)

    @override_settings(BULLION_GOLDRATES_CLOUD_API_KEY="test-cloud-key")
    def test_goldrates_cloud_current_symbols_are_parsed(self):
        payload = {
            "status": "success",
            "date": "2026-06-22 18:09:00",
            "data": [
                {"symbol": "Gold($).", "bid": "4204.75", "ask": "4205.40"},
                {"symbol": "Silver($)", "bid": "66.35", "ask": "66.38"},
                {"symbol": "INR(₹)", "bid": "94.680", "ask": "94.690"},
                {"symbol": "India Gold", "bid": "148850", "ask": "148904", "high": "149100", "low": "148500"},
                {"symbol": "India Silver", "bid": "237839", "ask": "237949", "high": "239000", "low": "236500"},
            ],
        }
        response = patch("website.views.urlopen").start()
        self.addCleanup(patch.stopall)
        response.return_value.__enter__.return_value.read.return_value = json.dumps(payload).encode()

        from .views import _fetch_market_bullion_rates

        market = _fetch_market_bullion_rates()

        self.assertEqual(market["source"], "GoldRates Cloud")
        self.assertTrue(market["market_open"])
        self.assertEqual(market["gold_10gm_bid"], 148850)
        self.assertEqual(market["gold_10gm_ask"], 148904)
        self.assertEqual(market["silver_1kg_bid"], 237839)
        self.assertEqual(market["silver_1kg_ask"], 237949)
        self.assertAlmostEqual(market["usd_inr"], 94.685)
        self.assertAlmostEqual(market["gold_usd"], 4205.075)

    def test_footer_renders_admin_phone_numbers(self):
        site = WebsiteSettings.objects.get(id=1)
        site.footer_phone_1 = "1111111111"
        site.footer_phone_2 = "2222222222"
        site.footer_phone_3 = "3333333333"
        site.footer_phone_4 = "4444444444"
        site.save()

        response = self.client.get(reverse("website:bullion_rates"))

        self.assertEqual(response.status_code, 200)
        for number in ["1111111111", "2222222222", "3333333333", "4444444444"]:
            self.assertContains(response, number)
            self.assertContains(response, f'tel:{number}')

    def test_privacy_policy_page_loads(self):
        response = self.client.get(reverse("website:privacy_policy"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Privacy Policy")
        self.assertContains(response, "Shree Rudra Bullion")
        self.assertContains(response, "Effective date:") 

    def test_custom_404_page_loads(self):
        response = self.client.get("/missing-page-for-test/")

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Page Not Found", status_code=404)
        self.assertContains(response, "View Live Rates", status_code=404)

    def test_category_detail_page_loads(self):
        category = ProductCategory.objects.create(
            title="Gold Coins",
            subtitle="Test",
            banner_image="categories/banners/test.jpg",
            slug="gold-coins",
            is_active=True,
            show_on_home=True,
        )
        response = self.client.get(reverse("website:category", kwargs={"slug": category.slug}))
        self.assertEqual(response.status_code, 200)

    def test_category_detail_handles_invalid_numeric_filters(self):
        category = ProductCategory.objects.create(
            title="Silver Coins",
            subtitle="Test",
            banner_image="categories/banners/test.jpg",
            slug="silver-coins",
            is_active=True,
            show_on_home=True,
        )
        Product.objects.create(
            category=category,
            title="Test Coin",
            slug="test-coin",
            price="1000.00",
            is_active=True,
        )
        response = self.client.get(
            reverse("website:category", kwargs={"slug": category.slug}),
            {"max_price": "not-a-number"},
        )
        self.assertEqual(response.status_code, 200)

    def test_contact_submission_creates_enquiry(self):
        response = self.client.post(
            reverse("website:contact"),
            data={
                "name": "Alice",
                "email": "alice@example.com",
                "phone": "9999999999",
                "enquiry_type": "jewellery",
                "subject": "Need details",
                "message": "Please call me",
                "form_token": signing.dumps(int(time.time()) - 10, salt="website.enquiry-form"),
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ContactEnquiry.objects.count(), 1)

    def test_app_signup_request_can_be_submitted(self):
        response = self.client.post(
            "/api/v1/auth/signup-request/",
            data={
                "name": "Mobile User",
                "mobile": "9876543210",
                "email": "mobile@example.com",
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
                "fcm_token": "test-fcm-token",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(AppSignupRequest.objects.count(), 1)
        signup = AppSignupRequest.objects.get()
        # Signup no longer waits for admin approval: the account is active right away.
        self.assertEqual(signup.status, AppSignupRequest.STATUS_APPROVED)
        self.assertTrue(User.objects.get(username="9876543210").is_active)
        self.assertTrue(response.json()["access"])
        self.assertEqual(signup.email, "mobile@example.com")
        self.assertEqual(signup.fcm_token, "test-fcm-token")
        self.assertNotEqual(signup.password_hash, "StrongPass123!")

    def test_app_signup_status_returns_pending_and_approved_messages(self):
        signup = AppSignupRequest.objects.create(
            name="Mobile User",
            mobile="9876543210",
            password_hash=make_password("secret123"),
        )

        pending_response = self.client.get("/api/v1/auth/signup-status/?mobile=9876543210")
        self.assertEqual(pending_response.status_code, 200)
        self.assertEqual(pending_response.json()["status"], AppSignupRequest.STATUS_PENDING)

        signup.status = AppSignupRequest.STATUS_APPROVED
        signup.save(update_fields=["status"])
        approved_response = self.client.get("/api/v1/auth/signup-status/?mobile=9876543210")
        self.assertEqual(approved_response.status_code, 200)
        self.assertEqual(approved_response.json()["status"], AppSignupRequest.STATUS_APPROVED)

    def test_app_login_requires_approved_user(self):
        AppSignupRequest.objects.create(
            name="Pending User",
            mobile="9876543211",
            password_hash=make_password("secret123"),
        )

        response = self.client.post(
            "/api/v1/auth/login/",
            data={"mobile": "9876543211", "password": "secret123"},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 401)

    def test_approved_app_user_can_login_and_access_profile(self):
        User.objects.create_user(
            username="9876543212",
            password="secret123",
            first_name="Approved User",
        )

        login_response = self.client.post(
            "/api/v1/auth/login/",
            data={"mobile": "9876543212", "password": "secret123"},
            content_type="application/json",
        )

        self.assertEqual(login_response.status_code, 200)
        token = login_response.json()["access"]
        profile_response = self.client.get(
            "/api/v1/profile/",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        self.assertEqual(profile_response.status_code, 200)
        self.assertEqual(profile_response.json()["mobile"], "9876543212")

    def test_forgot_password_cannot_reset_without_identity_verification(self):
        user = User.objects.create_user(
            username="9876543213",
            password="OldPass123!",
            first_name="Approved User",
            email="approved@example.com",
        )
        AppSignupRequest.objects.create(
            name="Approved User",
            mobile="9876543213",
            email="approved@example.com",
            password_hash=user.password,
            status=AppSignupRequest.STATUS_APPROVED,
        )

        response = self.client.post(
            "/api/v1/auth/forgot-password/",
            data={
                "mobile": "9876543213",
                "email": "approved@example.com",
                "password": "NewStrongPass123!",
                "confirm_password": "NewStrongPass123!",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("verify your identity", response.json()["detail"])
        user.refresh_from_db()
        self.assertTrue(user.check_password("OldPass123!"))
        self.assertFalse(user.check_password("NewStrongPass123!"))
        signup = AppSignupRequest.objects.get(mobile="9876543213")
        self.assertEqual(signup.password_hash, user.password)
        unknown = self.client.post(
            "/api/v1/auth/forgot-password/",
            data={"mobile": "0000000000", "password": "OtherPass123!"},
            content_type="application/json",
        )
        self.assertEqual(unknown.status_code, response.status_code)
        self.assertEqual(unknown.json(), response.json())

    def test_authenticated_app_user_can_delete_account(self):
        user = User.objects.create_user(
            username="9876543220",
            password="DeletePass123!",
            first_name="Delete User",
            email="delete@example.com",
        )
        AppSignupRequest.objects.create(
            name="Delete User",
            mobile="9876543220",
            email="delete@example.com",
            password_hash=user.password,
            status=AppSignupRequest.STATUS_APPROVED,
        )
        login_response = self.client.post(
            "/api/v1/auth/login/",
            data={"mobile": "9876543220", "password": "DeletePass123!"},
            content_type="application/json",
        )
        token = login_response.json()["access"]

        response = self.client.post(
            "/api/v1/profile/delete-account/",
            data={"current_password": "DeletePass123!", "reason": "No longer needed"},
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="9876543220").exists())
        self.assertFalse(AppSignupRequest.objects.filter(mobile="9876543220").exists())
        enquiry = ContactEnquiry.objects.latest("id")
        self.assertEqual(enquiry.subject, "App account deletion request")

    def test_delete_account_requires_current_password(self):
        user = User.objects.create_user(
            username="9876543221",
            password="DeletePass123!",
            first_name="Delete User",
        )
        AppSignupRequest.objects.create(
            name="Delete User",
            mobile="9876543221",
            password_hash=user.password,
            status=AppSignupRequest.STATUS_APPROVED,
        )
        login_response = self.client.post(
            "/api/v1/auth/login/",
            data={"mobile": "9876543221", "password": "DeletePass123!"},
            content_type="application/json",
        )
        token = login_response.json()["access"]

        response = self.client.post(
            "/api/v1/profile/delete-account/",
            data={"current_password": "wrong-pass"},
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )

        self.assertEqual(response.status_code, 400)
        self.assertTrue(User.objects.filter(username="9876543221").exists())


class FrontendSeleniumTests(StaticLiveServerTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options

        options = Options()
        options.add_argument("--headless=new")
        options.add_argument("--window-size=1366,900")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        cls.driver = webdriver.Chrome(options=options)
        cls.driver.implicitly_wait(4)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()
        super().tearDownClass()

    def setUp(self):
        WebsiteSettings.objects.get_or_create(id=1, defaults={"site_name": "Test Site"})

    def open_path(self, path):
        self.driver.get(f"{self.live_server_url}{path}")

    def test_live_rates_positive_desktop_content_and_icons(self):
        from selenium.webdriver.common.by import By

        self.open_path(reverse("website:bullion_rates"))

        self.assertIn("Live Rates", self.driver.page_source)
        self.assertTrue(self.driver.find_elements(By.CSS_SELECTOR, ".rate-card-icon"))
        self.assertIn("var refreshSeconds = 1;", self.driver.page_source)
        self.assertIn(
            self.driver.find_element(By.CSS_SELECTOR, "[data-refresh-countdown]").text,
            {"1", "2", "3"},
        )
        self.assertIn("GOLD RTGS", self.driver.page_source)
        self.assertIn("SILVER PETI TUKDA", self.driver.page_source)
        self.assertFalse(self.driver.find_elements(By.CSS_SELECTOR, ".unit-box"))
        self.assertTrue(self.driver.find_elements(By.CSS_SELECTOR, ".rate-unit-text"))

    def test_mobile_header_brand_does_not_overlap_logo_or_menu(self):
        from selenium.webdriver.common.by import By

        self.driver.set_window_size(412, 915)
        self.open_path(reverse("website:bullion_rates"))

        logo = self.driver.find_element(By.CSS_SELECTOR, ".site-logo-img")
        brand = self.driver.find_element(By.CSS_SELECTOR, ".site-brand-text")
        menu = self.driver.find_element(By.CSS_SELECTOR, ".mobile-menu-toggler")
        logo_rect = logo.rect
        brand_rect = brand.rect
        menu_rect = menu.rect

        self.assertLessEqual(logo_rect["x"] + logo_rect["width"], brand_rect["x"] + 2)
        self.assertLessEqual(brand_rect["x"] + brand_rect["width"], menu_rect["x"] + 2)
        self.assertIn("SHREE RUDRA", brand.text.upper())
        self.assertTrue(brand.is_displayed())

    @patch("website.spam_guard.MIN_FILL_SECONDS", 0)  # Selenium fills the form faster than a person
    def test_contact_positive_submission_reaches_success_state(self):
        from selenium.webdriver.common.by import By

        self.open_path(reverse("website:contact"))
        self.driver.find_element(By.CSS_SELECTOR, ".contact-form [name='name']").send_keys("Selenium User")
        self.driver.find_element(By.CSS_SELECTOR, ".contact-form [name='email']").send_keys("selenium@example.com")
        self.driver.find_element(By.CSS_SELECTOR, ".contact-form [name='phone']").send_keys("9999999999")
        self.driver.find_element(By.CSS_SELECTOR, ".contact-form [name='message']").send_keys("Please share rates.")
        submit = self.driver.find_element(By.CSS_SELECTOR, ".contact-form button[type='submit']")
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", submit)
        time.sleep(0.5)
        submit.click()
        from selenium.webdriver.support.ui import WebDriverWait
        WebDriverWait(self.driver, 10).until(lambda driver: "submitted=1" in driver.current_url)

        self.assertIn("submitted=1", self.driver.current_url)
        self.assertEqual(ContactEnquiry.objects.count(), 1)

    def test_contact_negative_invalid_email_is_blocked_by_browser(self):
        from selenium.webdriver.common.by import By

        self.open_path(reverse("website:contact"))
        self.driver.find_element(By.CSS_SELECTOR, ".contact-form [name='name']").send_keys("Bad Email")
        email = self.driver.find_element(By.CSS_SELECTOR, ".contact-form [name='email']")
        email.send_keys("not-an-email")
        self.driver.find_element(By.CSS_SELECTOR, ".contact-form [name='message']").send_keys("Invalid email test.")
        submit = self.driver.find_element(By.CSS_SELECTOR, ".contact-form button[type='submit']")
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", submit)
        time.sleep(0.5)
        submit.click()

        self.assertEqual(ContactEnquiry.objects.count(), 0)
        self.assertNotIn("submitted=1", self.driver.current_url)
        self.assertFalse(self.driver.execute_script("return arguments[0].checkValidity();", email))

    def test_negative_missing_product_returns_404_page(self):
        self.open_path("/product/missing-product/")

        self.assertIn("Not Found", self.driver.title)
