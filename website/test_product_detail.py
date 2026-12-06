from decimal import Decimal
from django.test import TestCase
from .models import Product, ProductCategory


class ProductDetailTests(TestCase):
    def setUp(self):
        self.category = ProductCategory.objects.create(title="Pendants", slug="pendants")
        self.product = Product.objects.create(category=self.category, title="Floral pendant", slug="floral", price=100, weight=Decimal("0.00420"), stock_quantity=2)

    def test_detail_renders_grams_stock_limit_and_purchase_controls(self):
        response = self.client.get("/product/floral/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "4.2 g")
        self.assertContains(response, 'max="2"')
        self.assertContains(response, 'data-add-to-cart="floral"')
        self.assertContains(response, 'data-buy-now="floral"')
        self.product.refresh_from_db()
        self.assertEqual(self.product.weight, Decimal("0.00420"))

    def test_zero_stock_hides_purchase_controls(self):
        self.product.stock_quantity = 0
        self.product.save()
        response = self.client.get("/product/floral/")
        self.assertContains(response, "Currently out of stock")
        self.assertNotContains(response, 'data-add-to-cart="floral"')
        self.assertNotContains(response, 'data-buy-now="floral"')

    def test_api_exposes_explicit_grams_and_quantity_cap(self):
        data = self.client.get("/api/v1/products/floral/").json()
        self.assertEqual(Decimal(data["weight_grams"]), Decimal("4.2"))
        self.assertEqual(data["max_quantity"], 2)
        self.assertEqual(Decimal(data["weight"]), Decimal("0.0042"))

    def test_archived_product_is_not_available(self):
        self.product.is_active = False
        self.product.save()
        self.assertEqual(self.client.get("/product/floral/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/products/floral/").status_code, 404)

    def test_only_active_related_products_are_shown(self):
        Product.objects.create(category=self.category, title="Hidden sample", slug="hidden", price=100, is_active=False)
        Product.objects.create(category=self.category, title="Infinity pendant", slug="infinity", price=100)
        response = self.client.get("/product/floral/")
        self.assertContains(response, "You may also like")
        self.assertContains(response, '/product/infinity/')
        self.assertNotContains(response, '/product/hidden/')
