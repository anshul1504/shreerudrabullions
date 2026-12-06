import hashlib
import hmac
import json
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import Coupon, CustomerAddress, Order, Product, ProductCategory, ShopSettings

ADDRESS = {"name": "Test Customer", "phone": "9876543210", "line1": "12 Main Road", "city": "Jhabua", "pincode": "457661"}


class ShopTestCase(TestCase):
    def setUp(self):
        category = ProductCategory.objects.create(title="Rings", slug="rings", banner_image="x.jpg")
        self.ring = Product.objects.create(category=category, title="Gold Ring", slug="gold-ring", price=Decimal("10000"))
        self.chain = Product.objects.create(
            category=category, title="Gold Chain", slug="gold-chain", price=Decimal("5000"), stock_quantity=2
        )
        shop = ShopSettings.load()
        shop.gst_percent = Decimal("3")
        shop.shipping_fee = Decimal("100")
        shop.free_shipping_above = Decimal("20000")
        shop.save()
        self.user = User.objects.create_user(username="9876543210", password="Strong@1234", first_name="Tester")
        self.client = APIClient()

    def price(self, items, **extra):
        return self.client.post("/api/v1/cart/price/", {"items": items, **extra}, format="json")

    def order(self, items, **extra):
        self.client.force_authenticate(self.user)
        payload = {"items": items, "payment_method": "cod", "address": ADDRESS, **extra}
        return self.client.post("/api/v1/orders/", payload, format="json")


class CartPriceTests(ShopTestCase):
    def test_price_uses_database_prices_gst_and_shipping(self):
        response = self.price([{"product": "gold-ring", "quantity": 1}, {"product": str(self.chain.id), "quantity": 1}])

        self.assertEqual(response.status_code, 200)
        data = response.data
        self.assertEqual(data["subtotal"], "15000.00")
        self.assertEqual(data["gst_amount"], "450.00")
        self.assertEqual(data["shipping_fee"], "100.00")
        self.assertEqual(data["total"], "15550.00")
        self.assertIn("cod", [m["key"] for m in data["payment_methods"]])

    def test_free_shipping_above_threshold(self):
        data = self.price([{"product": "gold-ring", "quantity": 2}]).data

        self.assertEqual(data["shipping_fee"], "0.00")

    def test_pickup_has_no_shipping_and_pay_at_store(self):
        data = self.price([{"product": "gold-chain", "quantity": 1}], fulfilment="pickup").data

        self.assertEqual(data["shipping_fee"], "0.00")
        self.assertEqual([m["key"] for m in data["payment_methods"]], ["store"])

    def test_quantity_is_capped_by_stock(self):
        data = self.price([{"product": "gold-chain", "quantity": 5}]).data

        self.assertEqual(data["items"][0]["quantity"], 2)
        self.assertTrue(data["problems"])

    def test_percent_coupon_with_cap(self):
        Coupon.objects.create(code="gold10", value=Decimal("10"), max_discount=Decimal("500"))

        data = self.price([{"product": "gold-ring", "quantity": 1}], coupon="GOLD10").data

        self.assertEqual(data["discount"], "500.00")
        self.assertEqual(data["gst_amount"], "285.00")

    def test_invalid_coupon_is_reported(self):
        data = self.price([{"product": "gold-ring", "quantity": 1}], coupon="NOPE").data

        self.assertEqual(data["discount"], "0.00")
        self.assertTrue(data["coupon_error"])

    def test_unknown_product_is_dropped(self):
        data = self.price([{"product": "missing", "quantity": 1}]).data

        self.assertEqual(data["items"], [])
        self.assertTrue(data["problems"])


class OrderTests(ShopTestCase):
    def test_order_needs_login(self):
        response = self.client.post("/api/v1/orders/", {}, format="json")

        self.assertEqual(response.status_code, 401)

    def test_cod_order_is_created_and_stock_reduced(self):
        response = self.order([{"product": "gold-chain", "quantity": 2}], save_address=True)

        self.assertEqual(response.status_code, 201)
        order = Order.objects.get()
        self.assertEqual(order.total, Decimal("10400.00"))
        self.assertTrue(order.number.startswith("SRB"))
        self.assertEqual(order.items.get().quantity, 2)
        self.chain.refresh_from_db()
        self.assertEqual(self.chain.stock_quantity, 0)
        self.assertFalse(self.chain.is_in_stock)
        self.assertEqual(CustomerAddress.objects.count(), 1)
        listed = self.client.get("/api/v1/orders/").data["orders"]
        self.assertEqual(listed[0]["number"], order.number)

    def test_out_of_stock_order_is_rejected(self):
        self.chain.stock_quantity = 0
        self.chain.is_in_stock = False
        self.chain.save()

        response = self.order([{"product": "gold-chain", "quantity": 1}])

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Order.objects.exists())

    def test_invalid_address_is_rejected(self):
        response = self.order([{"product": "gold-ring", "quantity": 1}], address={**ADDRESS, "pincode": "12"})

        self.assertEqual(response.status_code, 400)
        self.assertIn("pincode", response.data["errors"])

    def test_pickup_order_needs_only_name_and_phone(self):
        response = self.order(
            [{"product": "gold-ring", "quantity": 1}],
            fulfilment="pickup",
            payment_method="store",
            address={"name": "Test Customer", "phone": "9876543210"},
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Order.objects.get().line1, "")

    def test_cod_is_not_allowed_for_pickup(self):
        response = self.order([{"product": "gold-ring", "quantity": 1}], fulfilment="pickup")

        self.assertEqual(response.status_code, 400)

    def test_cancel_restores_stock_and_other_users_cannot_see_order(self):
        order_id = self.order([{"product": "gold-chain", "quantity": 1}]).data["order"]["id"]

        response = self.client.post(f"/api/v1/orders/{order_id}/cancel/")

        self.assertEqual(response.status_code, 200)
        self.chain.refresh_from_db()
        self.assertEqual(self.chain.stock_quantity, 2)
        other = User.objects.create_user(username="9123456780", password="x")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(f"/api/v1/orders/{order_id}/").status_code, 404)

    def test_coupon_use_is_counted(self):
        Coupon.objects.create(code="FLAT500", discount_type=Coupon.TYPE_FLAT, value=Decimal("500"))

        self.order([{"product": "gold-ring", "quantity": 1}], coupon="FLAT500")

        self.assertEqual(Coupon.objects.get().used_count, 1)
        self.assertEqual(Order.objects.get().discount, Decimal("500.00"))

    def test_shop_closed(self):
        shop = ShopSettings.load()
        shop.is_enabled = False
        shop.save()

        response = self.order([{"product": "gold-ring", "quantity": 1}])

        self.assertEqual(response.status_code, 400)


@override_settings(RAZORPAY_KEY_ID="rzp_test_key", RAZORPAY_KEY_SECRET="secret123")
class RazorpayTests(ShopTestCase):
    def place_online(self):
        with patch("website.shop_api.create_razorpay_order", return_value="order_RZP1"):
            return self.order([{"product": "gold-ring", "quantity": 1}], payment_method="online")

    def test_online_order_returns_checkout_details(self):
        response = self.place_online()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["payment"]["order_id"], "order_RZP1")
        self.assertEqual(response.data["payment"]["amount"], 1040000)

    def test_valid_signature_marks_order_paid(self):
        order_id = self.place_online().data["order"]["id"]
        signature = hmac.new(b"secret123", b"order_RZP1|pay_1", hashlib.sha256).hexdigest()

        with patch("website.shop_api.fetch_razorpay_payment", return_value={"id": "pay_1", "order_id": "order_RZP1", "amount": 1040000, "currency": "INR", "status": "captured"}):
            response = self.client.post(
            f"/api/v1/orders/{order_id}/verify-payment/",
            {"razorpay_payment_id": "pay_1", "razorpay_signature": signature},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.get().payment_status, Order.PAYMENT_PAID)

    def test_bad_signature_is_rejected(self):
        order_id = self.place_online().data["order"]["id"]

        response = self.client.post(
            f"/api/v1/orders/{order_id}/verify-payment/",
            {"razorpay_payment_id": "pay_1", "razorpay_signature": "bad"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.get().payment_status, Order.PAYMENT_PENDING)
    def test_invalid_signature_cannot_downgrade_paid_order(self):
        order_id = self.place_online().data["order"]["id"]
        Order.objects.filter(pk=order_id).update(payment_status=Order.PAYMENT_PAID, razorpay_payment_id="pay_original")
        response = self.client.post(f"/api/v1/orders/{order_id}/verify-payment/", {"razorpay_payment_id": "pay_fake", "razorpay_signature": "bad"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.get().payment_status, Order.PAYMENT_PAID)

    def test_signed_but_uncaptured_payment_stays_pending(self):
        order_id = self.place_online().data["order"]["id"]
        signature = hmac.new(b"secret123", b"order_RZP1|pay_1", hashlib.sha256).hexdigest()
        with patch("website.shop_api.fetch_razorpay_payment", return_value={"id": "pay_1", "order_id": "order_RZP1", "amount": 1040000, "currency": "INR", "status": "authorized"}):
            response = self.client.post(f"/api/v1/orders/{order_id}/verify-payment/", {"razorpay_payment_id": "pay_1", "razorpay_signature": signature}, format="json")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Order.objects.get().payment_status, Order.PAYMENT_PENDING)

    def test_captured_payment_amount_must_match(self):
        order_id = self.place_online().data["order"]["id"]
        signature = hmac.new(b"secret123", b"order_RZP1|pay_1", hashlib.sha256).hexdigest()
        with patch("website.shop_api.fetch_razorpay_payment", return_value={"id": "pay_1", "order_id": "order_RZP1", "amount": 1, "currency": "INR", "status": "captured"}):
            response = self.client.post(f"/api/v1/orders/{order_id}/verify-payment/", {"razorpay_payment_id": "pay_1", "razorpay_signature": signature}, format="json")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Order.objects.get().payment_status, Order.PAYMENT_PENDING)


@override_settings(RAZORPAY_WEBHOOK_SECRET="test-webhook-only")
class WebhookTests(ShopTestCase):
    def setUp(self):
        super().setUp()
        self.order_record = Order.objects.create(user=self.user, subtotal=100, total=100, name="Tester", phone="9876543210", payment_method="online", razorpay_order_id="order_webhook")

    def webhook(self, event="payment.captured", **changes):
        payment = {"id": "pay_webhook", "order_id": "order_webhook", "amount": 10000, "currency": "INR", "status": "captured", **changes}
        raw = json.dumps({"event": event, "payload": {"payment": {"entity": payment}}})
        signature = hmac.new(b"test-webhook-only", raw.encode(), hashlib.sha256).hexdigest()
        return self.client.post("/api/v1/payments/razorpay/webhook/", raw, content_type="application/json", HTTP_X_RAZORPAY_SIGNATURE=signature)

    def test_capture_and_retry_are_idempotent(self):
        self.assertEqual(self.webhook().status_code, 200)
        self.assertEqual(self.webhook().status_code, 200)
        self.order_record.refresh_from_db()
        self.assertEqual(self.order_record.payment_status, Order.PAYMENT_PAID)
        self.assertEqual(self.order_record.razorpay_payment_id, "pay_webhook")

    def test_bad_webhook_signature_is_rejected(self):
        response = self.client.post("/api/v1/payments/razorpay/webhook/", '{}', content_type="application/json", HTTP_X_RAZORPAY_SIGNATURE="bad")
        self.assertEqual(response.status_code, 400)
        self.order_record.refresh_from_db()
        self.assertEqual(self.order_record.payment_status, Order.PAYMENT_PENDING)

    def test_wrong_amount_cannot_mark_paid(self):
        self.assertEqual(self.webhook(amount=1).status_code, 400)
        self.order_record.refresh_from_db()
        self.assertEqual(self.order_record.payment_status, Order.PAYMENT_PENDING)

    def test_late_failure_does_not_downgrade_paid(self):
        self.webhook()
        self.assertEqual(self.webhook(event="payment.failed", status="failed").status_code, 200)
        self.order_record.refresh_from_db()
        self.assertEqual(self.order_record.payment_status, Order.PAYMENT_PAID)



class AddressTests(ShopTestCase):
    def test_save_list_and_delete_address(self):
        self.client.force_authenticate(self.user)

        created = self.client.post("/api/v1/addresses/", ADDRESS, format="json")
        listed = self.client.get("/api/v1/addresses/").data["addresses"]
        deleted = self.client.delete(f"/api/v1/addresses/{created.data['address']['id']}/")

        self.assertEqual(created.status_code, 201)
        self.assertEqual(len(listed), 1)
        self.assertEqual(deleted.status_code, 204)
