from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.core.cache import cache
from rest_framework.test import APIClient

from .models import Order, Product, ProductCategory, WebsiteSettings

ROWS = [
    {"key": "gold_999", "label": "GOLD 999", "metal": "Gold", "unit": "10 GM", "buy": "1,41,520", "sell": "1,42,553"},
    {"key": "silver_rtgs", "label": "SILVER RTGS", "metal": "Silver", "unit": "1 KG", "buy": "1,89,000", "sell": "1,90,000"},
]


class ChatTests(TestCase):
    def setUp(self):
        cache.clear()
        WebsiteSettings.objects.create(phone="9876500000", weekday_label="Mon - Sat", weekday_time="11am - 7pm")
        category = ProductCategory.objects.create(title="Rings", slug="rings", banner_image="x.jpg")
        Product.objects.create(category=category, title="Gold Classic Ring", slug="gold-ring", price=Decimal("10000"))
        Product.objects.create(category=category, title="Silver Anklet", slug="silver-anklet", price=Decimal("3000"), metal_type="silver")
        self.client = APIClient()

    def ask(self, message):
        with patch("website.chat_api.current_rate_rows", return_value=ROWS):
            return self.client.post("/api/v1/chat/", {"message": message}, format="json").data

    def test_rates_in_hinglish_show_only_silver(self):
        data = self.ask("aaj chandi ka bhav kya hai")

        self.assertIn("SILVER RTGS", data["reply"])
        self.assertNotIn("GOLD 999", data["reply"])
        self.assertEqual(data["products"], [])

    def test_product_search_prefers_all_words(self):
        data = self.ask("gold ring")

        self.assertEqual([p["slug"] for p in data["products"]], ["gold-ring"])

    def test_timings_and_contact_use_site_settings(self):
        self.assertIn("11am - 7pm", self.ask("store timing")["reply"])
        self.assertIn("9876500000", self.ask("phone number")["reply"])

    def test_order_status_needs_login_then_lists_orders(self):
        self.assertIn("login", self.ask("my order status")["reply"].lower())
        user = User.objects.create_user(username="9876543210", password="x")
        Order.objects.create(user=user, subtotal=1, total=1, name="A", phone="9876543210")
        self.client.force_authenticate(user)

        data = self.ask("where is my order")

        self.assertIn("Placed", data["reply"])

    def test_unknown_message_offers_whatsapp(self):
        data = self.ask("qwertyuiop")

        self.assertTrue(any("wa.me" in link["url"] for link in data["links"]))

    def test_gold_rate_today_does_not_become_product_search(self):
        data = self.ask("Gold rate today")
        self.assertIn("GOLD 999", data["reply"])
        self.assertEqual(data["products"], [])

    def test_orders_are_private_to_customer(self):
        owner = User.objects.create_user(username="owner", password="x")
        other = User.objects.create_user(username="other", password="x")
        Order.objects.create(user=owner, subtotal=1, total=1, name="A", phone="9876543210")
        self.client.force_authenticate(other)
        self.assertIn("no orders", self.ask("my orders")["reply"])

    def test_chat_rate_limit(self):
        for _ in range(30):
            response = self.client.post("/api/v1/chat/", {"message": "hello"}, format="json")
            self.assertEqual(response.status_code, 200)
        response = self.client.post("/api/v1/chat/", {"message": "hello"}, format="json")
        self.assertEqual(response.status_code, 429)
