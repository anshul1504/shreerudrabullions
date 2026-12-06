from django.contrib.auth.models import Permission, User
from django.test import TestCase
from django.urls import reverse

from .models import Order, Product, ProductCategory


class AdminOverviewTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_superuser("desk-owner", "", "test-secret")
        self.customer = User.objects.create_user("customer", password="test-secret")
        self.category = ProductCategory.objects.create(title="Gold", slug="gold")
        self.product = Product.objects.create(title="Gold coin", slug="coin", category=self.category, price=100, stock_quantity=0)
        Order.objects.create(user=self.customer, subtotal=100, total=103, name="Test Buyer", phone="9000000000")

    def test_owner_dashboard_uses_real_business_data(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Business overview")
        self.assertContains(response, "Latest orders")
        self.assertContains(response, "Test Buyer")
        self.assertContains(response, "website/admin/admin.css")

    def test_limited_staff_cannot_see_order_summary(self):
        staff = User.objects.create_user("catalogue-staff", is_staff=True)
        staff.user_permissions.add(Permission.objects.get(codename="view_product", content_type__app_label="website"))
        self.client.force_login(staff)
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="sr-admin-metric"', count=1)
        self.assertNotContains(response, "Test Buyer")
        self.assertNotContains(response, "Latest orders")
        self.assertNotContains(response, reverse("admin:website_product_add"))

    def test_signed_out_user_redirects_to_login(self):
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("admin:login"), response.url)

    def test_product_form_and_lists_render(self):
        self.client.force_login(self.owner)
        for url in [reverse("admin:website_product_change", args=[self.product.pk]),
                    reverse("admin:website_order_changelist"), reverse("admin:website_ratebooking_changelist")]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_home_marks_zero_inventory_as_unavailable(self):
        response = self.client.get("/api/v1/home/")
        product = next(p for p in response.json()["products"] if p["slug"] == self.product.slug)
        self.assertFalse(product["is_in_stock"])
        catalogue = self.client.get("/api/v1/products/").json()["products"]
        self.assertFalse(next(p for p in catalogue if p["slug"] == self.product.slug)["is_in_stock"])
        detail = self.client.get(f"/api/v1/products/{self.product.slug}/").json()
        self.assertFalse(detail["is_in_stock"])
