"""Online shop API: cart pricing, checkout, orders, saved addresses and Razorpay.

Prices always come from the database. The client only sends product ids/slugs and quantities.
"""

import hashlib
import hmac
import logging
import json
import re
from decimal import ROUND_HALF_UP, Decimal

import requests
from django.conf import settings as django_settings
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Coupon, CustomerAddress, Order, OrderItem, Product, ShopSettings

logger = logging.getLogger(__name__)

MAX_QTY_PER_ITEM = 10
PINCODE_RE = re.compile(r"^\d{6}$")
PHONE_RE = re.compile(r"^[6-9]\d{9}$")
CANCELLABLE = (Order.STATUS_PLACED,)


def money(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def razorpay_keys():
    key_id = getattr(django_settings, "RAZORPAY_KEY_ID", "")
    secret = getattr(django_settings, "RAZORPAY_KEY_SECRET", "")
    return (key_id, secret) if key_id and secret else (None, None)


def _error(message, code=status.HTTP_400_BAD_REQUEST, **extra):
    return Response({"detail": message, **extra}, status=code)


def _image_url(request, product):
    image = product.images.first()
    if not image or not image.image:
        return ""
    url = image.image.url
    return request.build_absolute_uri(url) if request is not None else url


def _parse_items(raw_items):
    """Merge [{product, quantity}] into {key: qty}. Product may be an id or a slug."""
    merged = {}
    if not isinstance(raw_items, list):
        return merged
    for raw in raw_items[:50]:
        if not isinstance(raw, dict):
            continue
        key = str(raw.get("product") or raw.get("slug") or raw.get("id") or "").strip()
        try:
            quantity = int(raw.get("quantity", 1))
        except (TypeError, ValueError):
            continue
        if key and quantity > 0:
            merged[key] = min(merged.get(key, 0) + quantity, MAX_QTY_PER_ITEM)
    return merged


def _load_products(keys):
    ids = [int(key) for key in keys if key.isdigit()]
    slugs = [key for key in keys if not key.isdigit()]
    products = Product.objects.filter(is_active=True).filter(Q(id__in=ids) | Q(slug__in=slugs))
    by_key = {}
    for product in products.prefetch_related("images"):
        by_key[str(product.id)] = product
        by_key[product.slug] = product
    return by_key


def _available(product):
    if not product.is_in_stock:
        return 0
    if product.stock_quantity is None:
        return MAX_QTY_PER_ITEM
    return min(product.stock_quantity, MAX_QTY_PER_ITEM)


def _coupon_discount(code, amount):
    """Return (coupon, discount, error)."""
    code = (code or "").strip().upper()
    if not code:
        return None, Decimal("0"), ""
    coupon = Coupon.objects.filter(code=code, is_active=True).first()
    now = timezone.now()
    if (
        coupon is None
        or (coupon.valid_from and coupon.valid_from > now)
        or (coupon.valid_until and coupon.valid_until < now)
        or (coupon.usage_limit and coupon.used_count >= coupon.usage_limit)
    ):
        return None, Decimal("0"), "This coupon code is not valid."
    if amount < coupon.min_order_amount:
        return None, Decimal("0"), f"Add items worth Rs. {money(coupon.min_order_amount - amount)} more to use this coupon."
    if coupon.discount_type == Coupon.TYPE_PERCENT:
        discount = amount * coupon.value / 100
    else:
        discount = coupon.value
    if coupon.max_discount:
        discount = min(discount, coupon.max_discount)
    return coupon, money(min(discount, amount)), ""


def price_cart(request, data, shop=None):
    """Price a cart from request data. Returns a dict that is also the API response."""
    shop = shop or ShopSettings.load()
    wanted = _parse_items(data.get("items"))
    products = _load_products(list(wanted))
    fulfilment = data.get("fulfilment") if data.get("fulfilment") in (Order.DELIVERY, Order.PICKUP) else None
    if fulfilment is None:
        fulfilment = Order.DELIVERY if shop.delivery_enabled else Order.PICKUP

    lines, problems, seen = [], [], set()
    subtotal = Decimal("0")
    for key, quantity in wanted.items():
        product = products.get(key)
        if product is None:
            problems.append("An item in your cart is no longer available and was removed.")
            continue
        if product.id in seen:
            continue
        seen.add(product.id)
        available = _available(product)
        line = {
            "product_id": product.id,
            "slug": product.slug,
            "title": product.title,
            "image": _image_url(request, product),
            "unit_price": str(money(product.price)),
            "quantity": quantity,
            "available": available,
            "in_stock": available > 0,
            "line_total": "0.00",
        }
        if available <= 0:
            problems.append(f"{product.title} is out of stock.")
        else:
            if quantity > available:
                line["quantity"] = quantity = available
                problems.append(f"Only {available} of {product.title} can be ordered.")
            line_total = money(product.price * quantity)
            line["line_total"] = str(line_total)
            subtotal += line_total
        lines.append(line)

    coupon, discount, coupon_error = _coupon_discount(data.get("coupon"), subtotal)
    taxable = subtotal - discount
    gst = money(taxable * shop.gst_percent / 100)
    shipping = Decimal("0")
    if fulfilment == Order.DELIVERY and taxable > 0:
        free = shop.free_shipping_above and taxable >= shop.free_shipping_above
        shipping = Decimal("0") if free else money(shop.shipping_fee)
    total = money(taxable + gst + shipping)

    payment_methods = []
    if fulfilment == Order.DELIVERY and shop.cod_enabled and (not shop.max_cod_amount or total <= shop.max_cod_amount):
        payment_methods.append({"key": Order.PAY_COD, "label": "Cash on delivery"})
    if fulfilment == Order.PICKUP and shop.pay_at_store_enabled:
        payment_methods.append({"key": Order.PAY_STORE, "label": "Pay at store"})
    if shop.online_payment_enabled and razorpay_keys()[0]:
        payment_methods.append({"key": Order.PAY_ONLINE, "label": "Pay online (UPI, cards, netbanking)"})

    fulfilment_options = []
    if shop.delivery_enabled:
        fulfilment_options.append({"key": Order.DELIVERY, "label": "Home delivery"})
    if shop.pickup_enabled:
        fulfilment_options.append({"key": Order.PICKUP, "label": "Store pickup"})

    return {
        "items": lines,
        "item_count": sum(line["quantity"] for line in lines if line["in_stock"]),
        "subtotal": str(money(subtotal)),
        "coupon": coupon.code if coupon else "",
        "coupon_error": coupon_error,
        "discount": str(money(discount)),
        "gst_percent": str(shop.gst_percent),
        "gst_amount": str(gst),
        "shipping_fee": str(money(shipping)),
        "total": str(total),
        "fulfilment": fulfilment,
        "fulfilment_options": fulfilment_options,
        "payment_methods": payment_methods,
        "problems": problems,
        "shop_open": shop.is_enabled,
        "closed_message": shop.closed_message,
        "order_note": shop.order_note,
        "_coupon": coupon,
        "_products": products,
    }


def _public(priced):
    return {key: value for key, value in priced.items() if not key.startswith("_")}


def serialize_address(address):
    return {
        "id": address.id,
        "name": address.name,
        "phone": address.phone,
        "line1": address.line1,
        "line2": address.line2,
        "city": address.city,
        "state": address.state,
        "pincode": address.pincode,
    }


def serialize_order(order, include_items=True):
    data = {
        "id": order.id,
        "number": order.number,
        "status": order.status,
        "status_label": order.get_status_display(),
        "fulfilment": order.fulfilment,
        "fulfilment_label": order.get_fulfilment_display(),
        "payment_method": order.payment_method,
        "payment_method_label": order.get_payment_method_display(),
        "payment_status": order.payment_status,
        "payment_status_label": order.get_payment_status_display(),
        "subtotal": str(order.subtotal),
        "discount": str(order.discount),
        "coupon": order.coupon_code,
        "gst_percent": str(order.gst_percent),
        "gst_amount": str(order.gst_amount),
        "shipping_fee": str(order.shipping_fee),
        "total": str(order.total),
        "name": order.name,
        "phone": order.phone,
        "address": order.address_text,
        "customer_note": order.customer_note,
        "admin_note": order.admin_note,
        "tracking_info": order.tracking_info,
        "can_cancel": order.status in CANCELLABLE and order.payment_status != Order.PAYMENT_PAID,
        "needs_payment": order.payment_method == Order.PAY_ONLINE and order.payment_status != Order.PAYMENT_PAID
        and order.status != Order.STATUS_CANCELLED,
        "created_at": order.created_at.isoformat(),
        "item_count": sum(item.quantity for item in order.items.all()),
        "first_item": order.items.all()[0].title if order.items.all() else "",
    }
    if include_items:
        data["items"] = [
            {
                "product_slug": item.product.slug if item.product else "",
                "title": item.title,
                "image": item.image,
                "unit_price": str(item.unit_price),
                "quantity": item.quantity,
                "line_total": str(item.line_total),
            }
            for item in order.items.all()
        ]
    return data


def _clean_address(data):
    fields = {key: str(data.get(key, "") or "").strip() for key in ("name", "phone", "line1", "line2", "city", "state", "pincode")}
    fields["phone"] = re.sub(r"\D", "", fields["phone"])[-10:]
    errors = {}
    if len(fields["name"]) < 2:
        errors["name"] = "Enter the full name."
    if not PHONE_RE.match(fields["phone"]):
        errors["phone"] = "Enter a valid 10 digit mobile number."
    if len(fields["line1"]) < 3:
        errors["line1"] = "Enter the house / street address."
    if len(fields["city"]) < 2:
        errors["city"] = "Enter the city."
    if not PINCODE_RE.match(fields["pincode"]):
        errors["pincode"] = "Enter a valid 6 digit PIN code."
    fields["state"] = fields["state"] or "Madhya Pradesh"
    return fields, errors


def create_razorpay_order(order):
    key_id, secret = razorpay_keys()
    response = requests.post(
        "https://api.razorpay.com/v1/orders",
        auth=(key_id, secret),
        json={"amount": int(order.total * 100), "currency": "INR", "receipt": order.number, "notes": {"order": order.number}},
        timeout=15,
    )
    response.raise_for_status()
    return response.json()["id"]


def razorpay_checkout(order):
    return {
        "key": razorpay_keys()[0],
        "order_id": order.razorpay_order_id,
        "amount": int(order.total * 100),
        "currency": "INR",
        "name": "Shree Rudra Bullion",
        "description": f"Order {order.number}",
        "prefill": {"name": order.name, "contact": order.phone},
    }


def restore_stock(order):
    for item in order.items.select_related("product"):
        product = item.product
        if product and product.stock_quantity is not None:
            Product.objects.filter(pk=product.pk).update(stock_quantity=F("stock_quantity") + item.quantity, is_in_stock=True)


class ShopSettingsAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        shop = ShopSettings.load()
        return Response(
            {
                "is_enabled": shop.is_enabled,
                "closed_message": shop.closed_message,
                "gst_percent": str(shop.gst_percent),
                "shipping_fee": str(shop.shipping_fee),
                "free_shipping_above": str(shop.free_shipping_above),
                "delivery_enabled": shop.delivery_enabled,
                "pickup_enabled": shop.pickup_enabled,
                "online_payment": bool(shop.online_payment_enabled and razorpay_keys()[0]),
                "order_note": shop.order_note,
            }
        )


class CartPriceAPIView(APIView):
    """Price a cart for display. Works without login."""

    permission_classes = [AllowAny]

    def post(self, request):
        return Response(_public(price_cart(request, request.data)))


class OrderListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = Order.objects.filter(user=request.user).prefetch_related("items__product")[:50]
        return Response({"orders": [serialize_order(order, include_items=False) for order in orders]})

    def post(self, request):
        shop = ShopSettings.load()
        if not shop.is_enabled:
            return _error(shop.closed_message)

        with transaction.atomic():
            # Lock the product rows so two orders cannot take the last piece.
            keys = list(_parse_items(request.data.get("items")))
            ids = [k for k in keys if k.isdigit()]
            slugs = [k for k in keys if not k.isdigit()]
            list(Product.objects.select_for_update().filter(id__in=ids))
            list(Product.objects.select_for_update().filter(slug__in=slugs))

            priced = price_cart(request, request.data, shop)
            sellable = [line for line in priced["items"] if line["in_stock"]]
            if not sellable:
                return _error("Your cart is empty.")
            if priced["problems"]:
                return _error(priced["problems"][0], cart=_public(priced))
            if request.data.get("coupon") and priced["coupon_error"]:
                return _error(priced["coupon_error"], cart=_public(priced))

            fulfilment = priced["fulfilment"]
            if fulfilment not in [option["key"] for option in priced["fulfilment_options"]]:
                return _error("Choose home delivery or store pickup.")
            payment_method = request.data.get("payment_method")
            if payment_method not in [method["key"] for method in priced["payment_methods"]]:
                return _error("Choose a payment method.")

            address_data = request.data.get("address") or {}
            address_id = request.data.get("address_id")
            if address_id:
                saved = CustomerAddress.objects.filter(user=request.user, id=address_id).first()
                if saved is None:
                    return _error("Choose a delivery address.")
                address_data = serialize_address(saved)
            if fulfilment == Order.PICKUP:
                # Pickup needs only a name and phone.
                address_data = {**address_data, "line1": address_data.get("line1") or "Store pickup",
                                "city": address_data.get("city") or "Jhabua", "pincode": address_data.get("pincode") or "457661"}
            address, errors = _clean_address(address_data)
            if errors:
                return _error(next(iter(errors.values())), errors=errors)
            if fulfilment == Order.PICKUP:
                address.update(line1="", line2="", city="", state="", pincode="")
            elif request.data.get("save_address") and not address_id:
                CustomerAddress.objects.create(user=request.user, **address)

            order = Order.objects.create(
                user=request.user,
                fulfilment=fulfilment,
                payment_method=payment_method,
                subtotal=Decimal(priced["subtotal"]),
                discount=Decimal(priced["discount"]),
                coupon_code=priced["coupon"],
                gst_percent=shop.gst_percent,
                gst_amount=Decimal(priced["gst_amount"]),
                shipping_fee=Decimal(priced["shipping_fee"]),
                total=Decimal(priced["total"]),
                customer_note=str(request.data.get("note", "") or "").strip()[:500],
                **address,
            )
            products = priced["_products"]
            for line in sellable:
                product = products[str(line["product_id"])]
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    title=product.title,
                    image=line["image"],
                    unit_price=Decimal(line["unit_price"]),
                    quantity=line["quantity"],
                    line_total=Decimal(line["line_total"]),
                )
                if product.stock_quantity is not None:
                    remaining = product.stock_quantity - line["quantity"]
                    Product.objects.filter(pk=product.pk).update(stock_quantity=remaining, is_in_stock=remaining > 0)
            if priced["_coupon"]:
                Coupon.objects.filter(pk=priced["_coupon"].pk).update(used_count=F("used_count") + 1)

            payment = None
            if payment_method == Order.PAY_ONLINE:
                try:
                    order.razorpay_order_id = create_razorpay_order(order)
                    order.save(update_fields=["razorpay_order_id"])
                except requests.RequestException:
                    logger.exception("Razorpay order creation failed for %s", order.number)
                    transaction.set_rollback(True)
                    return _error("Online payment is not available right now. Please choose another method.",
                                  status.HTTP_503_SERVICE_UNAVAILABLE)
                payment = razorpay_checkout(order)

        from .admin import notify_order_placed

        transaction.on_commit(lambda: notify_order_placed(order))
        return Response(
            {
                "message": "Your order has been placed." if payment is None else "Complete the payment to confirm your order.",
                "order": serialize_order(order),
                "payment": payment,
            },
            status=status.HTTP_201_CREATED,
        )


class OrderDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        order = Order.objects.filter(user=request.user, pk=pk).prefetch_related("items__product").first()
        if order is None:
            return _error("Order not found.", status.HTTP_404_NOT_FOUND)
        data = serialize_order(order)
        if data["needs_payment"] and order.razorpay_order_id:
            data["payment"] = razorpay_checkout(order)
        return Response(data)


class OrderCancelAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        with transaction.atomic():
            order = Order.objects.select_for_update().filter(user=request.user, pk=pk).first()
            if order is None:
                return _error("Order not found.", status.HTTP_404_NOT_FOUND)
            if order.status not in CANCELLABLE or order.payment_status == Order.PAYMENT_PAID:
                return _error("This order can no longer be cancelled. Please contact the desk.")
            order.status = Order.STATUS_CANCELLED
            order.save(update_fields=["status", "updated_at"])
            restore_stock(order)
            from .admin import notify_order_status
            transaction.on_commit(lambda: notify_order_status(order))
        return Response({"message": "Your order has been cancelled.", "order": serialize_order(order)})


def fetch_razorpay_payment(payment_id):
    response = requests.get(
        f"https://api.razorpay.com/v1/payments/{payment_id}", auth=razorpay_keys(), timeout=15,
    )
    response.raise_for_status()
    return response.json()


def _record_captured_payment(order, payment):
    if (payment.get("order_id") != order.razorpay_order_id
            or payment.get("currency") != "INR"
            or payment.get("amount") != int(order.total * 100)
            or payment.get("status") != "captured"
            or not payment.get("id")):
        return False
    if order.payment_status == Order.PAYMENT_REFUNDED:
        return False
    if order.payment_status == Order.PAYMENT_PAID:
        return order.razorpay_payment_id == payment["id"]
    order.payment_status = Order.PAYMENT_PAID
    order.razorpay_payment_id = payment["id"]
    order.save(update_fields=["payment_status", "razorpay_payment_id", "updated_at"])
    return True


class OrderVerifyPaymentAPIView(APIView):
    """Validate the callback, then confirm the captured payment with Razorpay."""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        order = Order.objects.filter(user=request.user, pk=pk).first()
        if order is None:
            return _error("Order not found.", status.HTTP_404_NOT_FOUND)
        _, secret = razorpay_keys()
        payment_id = str(request.data.get("razorpay_payment_id", ""))
        signature = str(request.data.get("razorpay_signature", ""))
        if not secret or not order.razorpay_order_id or not re.fullmatch(r"pay_[A-Za-z0-9]+", payment_id) or not signature:
            return _error("Payment could not be verified.")
        expected = hmac.new(secret.encode(), f"{order.razorpay_order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            # An invalid request is not evidence of a failed payment.
            return _error("Payment could not be verified.")
        try:
            payment = fetch_razorpay_payment(payment_id)
        except (requests.RequestException, ValueError):
            return _error("Payment confirmation is pending. Please check your order again shortly.", status.HTTP_503_SERVICE_UNAVAILABLE)
        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=order.pk)
            if not isinstance(payment, dict) or payment.get("id") != payment_id or not _record_captured_payment(order, payment):
                return _error("The payment is not captured for this order yet. Please check again shortly.", status.HTTP_409_CONFLICT)
        return Response({"message": "Payment received. Thank you!", "order": serialize_order(order)})


class RazorpayWebhookAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        secret = getattr(django_settings, "RAZORPAY_WEBHOOK_SECRET", "")
        signature = request.headers.get("X-Razorpay-Signature", "")
        if not secret:
            return _error("Payment notifications are not configured.", status.HTTP_503_SERVICE_UNAVAILABLE)
        expected = hmac.new(secret.encode(), request.body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            return _error("Invalid payment notification.", status.HTTP_400_BAD_REQUEST)
        try:
            payload = json.loads(request.body)
        except (ValueError, UnicodeDecodeError):
            return _error("Invalid payment notification.")
        if not isinstance(payload, dict):
            return _error("Invalid payment notification.")
        event = payload.get("event")
        if event not in ("payment.captured", "payment.failed"):
            return Response({"received": True})
        try:
            payment = payload["payload"]["payment"]["entity"]
            provider_order_id = payment["order_id"]
        except (KeyError, TypeError):
            return _error("Invalid payment notification.")
        if not isinstance(payment, dict) or not isinstance(provider_order_id, str) or not provider_order_id:
            return _error("Invalid payment notification.")
        with transaction.atomic():
            order = Order.objects.select_for_update().filter(razorpay_order_id=provider_order_id, payment_method=Order.PAY_ONLINE).first()
            if order is None:
                return Response({"received": True, "matched": False})
            if event == "payment.captured":
                if not _record_captured_payment(order, payment):
                    return _error("Payment does not match the order.")
            elif order.payment_status not in (Order.PAYMENT_PAID, Order.PAYMENT_REFUNDED):
                if payment.get("status") == "failed":
                    order.payment_status = Order.PAYMENT_FAILED
                    order.save(update_fields=["payment_status", "updated_at"])
        return Response({"received": True})


class AddressListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"addresses": [serialize_address(a) for a in CustomerAddress.objects.filter(user=request.user)]})

    def post(self, request):
        if CustomerAddress.objects.filter(user=request.user).count() >= 10:
            return _error("You can save up to 10 addresses.")
        address, errors = _clean_address(request.data)
        if errors:
            return _error(next(iter(errors.values())), errors=errors)
        saved = CustomerAddress.objects.create(user=request.user, **address)
        return Response({"address": serialize_address(saved)}, status=status.HTTP_201_CREATED)


class AddressDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        deleted, _ = CustomerAddress.objects.filter(user=request.user, pk=pk).delete()
        if not deleted:
            return _error("Address not found.", status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)
