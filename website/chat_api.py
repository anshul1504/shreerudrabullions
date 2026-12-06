"""Shree Rudra assistant: a rule-based chatbot for the website and apps.

It answers from live data (rates, orders, bookings, shop settings, store details) and searches the
catalogue. Links are site paths; the apps map them to their own screens.
"""

import re

from django.db.models import Q
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import SimpleRateThrottle

from .booking_api import current_rate_rows, format_grams
from .models import Order, Product, RateBooking, ShopSettings, WebsiteSettings
from .shop_api import razorpay_keys

DEFAULT_SUGGESTIONS = ["Gold rate today", "How to book?", "My order status", "Store timings"]

INTENTS = [
    ("greeting", r"\b(hi|hello|hey|namaste|namaskar|hii+|helo|ram ram|jai shree)\b"),
    ("my_orders", r"\b(my orders?|order status|track|tracking|mera order|order kaha|order kab|delivery status|where is my order)\b"),
    ("my_bookings", r"\b(my bookings?|booking status|meri booking|booking kab)\b"),
    ("rates", r"\b(rate|rates|bhav|bhaav|bhaw|price today|aaj ka|today'?s price|live price|kitne ka|bhav kya)\b"),
    ("booking", r"\b(book|booking|lock|rate lock|buy gold|sell gold|buy silver|sell silver|kharid|bech)\b"),
    ("timings", r"\b(timing|timings|time|open|close|khula|band|hours|kab khulta|sunday)\b"),
    ("contact", r"\b(contact|phone|call|number|whatsapp|mobile|helpline|baat)\b"),
    ("address", r"\b(address|location|where|kaha|kahan|map|direction|shop kaha|store)\b"),
    ("payment", r"\b(payment|pay|cod|cash|upi|card|razorpay|online payment|emi)\b"),
    ("shipping", r"\b(shipping|delivery|deliver|courier|pickup|ship)\b"),
    ("returns", r"\b(return|refund|replace|replacement|exchange|wapas|badal)\b"),
    ("purity", r"\b(hallmark|purity|bis|22k|24k|18k|916|999|pure|asli)\b"),
    ("coupon", r"\b(coupon|offer|discount|promo|code|sale)\b"),
    ("account", r"\b(login|signup|sign up|register|account|password|otp)\b"),
    ("thanks", r"\b(thanks|thank you|thx|dhanyavad|shukriya|ok thanks)\b"),
]

STOP_WORDS = {
    "show", "me", "the", "a", "an", "for", "of", "i", "want", "need", "do", "you", "have", "any", "please", "ka", "ki",
    "ke", "hai", "chahiye", "dikhao", "batao", "kya", "mujhe", "products", "product", "items", "price", "and", "in",
}


def _site():
    return WebsiteSettings.objects.first()


def _phone(site):
    numbers = [n for n in [site and site.phone, site and site.footer_phone_1] if n]
    return numbers[0] if numbers else ""


def _product_card(request, product):
    image = product.images.first()
    url = image.image.url if image and image.image else ""
    return {
        "id": product.id,
        "title": product.title,
        "slug": product.slug,
        "category": product.category.title if product.category else "",
        "subcategory": "",
        "metal_type": product.metal_type,
        "purity": product.purity,
        "price": str(product.price),
        "old_price": str(product.old_price) if product.old_price else "",
        "weight": str(product.weight) if product.weight else "",
        "is_in_stock": product.is_in_stock,
        "image": request.build_absolute_uri(url) if url else "",
    }


def _search_products(text):
    words = [w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOP_WORDS]
    if not words:
        return []

    def word_q(word):
        return Q(title__icontains=word) | Q(category__title__icontains=word) | Q(purity__iexact=word) | Q(metal_type__iexact=word)

    products = Product.objects.filter(is_active=True).select_related("category").prefetch_related("images")
    every = Q()
    for word in words:
        every &= word_q(word)
    matches = list(products.filter(every)[:4])
    if matches:
        return matches
    anyword = Q()
    for word in words:
        anyword |= word_q(word)
    return list(products.filter(anyword)[:4])


def _rates_reply(text):
    rows = [row for row in current_rate_rows() if row.get("buy") or row.get("sell")]
    lowered = text.lower()
    wants_gold = "gold" in lowered or "sona" in lowered or "sone" in lowered
    wants_silver = "silver" in lowered or "chandi" in lowered or "chaandi" in lowered
    if wants_gold != wants_silver:
        rows = [row for row in rows if ("gold" if wants_gold else "silver") in row["label"].lower()]
    if not rows:
        return "Live rates are not available right now. Please check again in a few minutes or call the desk."
    lines = [f"{row['label']} ({row['unit']}): Buy {row['buy'] or '-'} / Sell {row['sell'] or '-'}" for row in rows[:6]]
    return "Today's live rates:\n" + "\n".join(lines) + "\nRates refresh every few seconds and are confirmed by the desk."


def answer(request, message):
    text = (message or "").strip()[:500]
    lowered = text.lower()
    site = _site()
    phone = _phone(site)
    user = request.user if request.user.is_authenticated else None
    links, products, suggestions = [], [], DEFAULT_SUGGESTIONS

    intent = next((name for name, pattern in INTENTS if re.search(pattern, lowered)), None)
    # "gold ring price" is a product question, not a rate question.
    found = _search_products(text) if intent in (None, "rates", "purity", "coupon") else []
    if intent == "purity" and found:
        intent = None

    if not text:
        reply = "Ask me about today's rates, booking, your orders, timings or products."
    elif intent == "greeting":
        name = f" {user.first_name}" if user and user.first_name else ""
        reply = f"Namaste{name}! How can I help you today? You can ask about live rates, booking, orders or our jewellery."
    elif intent == "my_orders":
        if not user:
            reply = "Please login to see your orders. After login, open My Account > My Orders."
            links = [{"label": "Login / My Account", "url": "/account/"}]
        else:
            orders = list(Order.objects.filter(user=user)[:3])
            if orders:
                lines = [f"{o.number}: {o.get_status_display()} (Rs. {o.total}, payment {o.get_payment_status_display().lower()})" for o in orders]
                reply = "Your latest orders:\n" + "\n".join(lines)
                links = [{"label": f"Open {orders[0].number}", "url": f"/orders/{orders[0].id}/"}]
            else:
                reply = "You have no orders yet. Explore our collection to place your first order."
                links = [{"label": "Shop now", "url": "/category/"}]
    elif intent == "my_bookings":
        if not user:
            reply = "Please login to see your rate bookings."
            links = [{"label": "Login / My Account", "url": "/account/"}]
        else:
            bookings = list(RateBooking.objects.filter(user=user)[:3])
            if bookings:
                lines = [
                    f"#{b.id} {b.get_side_display()} {format_grams(b.quantity_grams)} g {b.rate_label}: {b.get_status_display()}"
                    for b in bookings
                ]
                reply = "Your latest bookings:\n" + "\n".join(lines)
            else:
                reply = "You have no bookings yet. Book gold or silver at the live rate in one tap."
            links = [{"label": "My bookings", "url": "/account/#bookings"}]
    elif intent == "rates":
        reply = _rates_reply(text)
        links = [{"label": "View live rates", "url": "/bullion-rates/"}]
        suggestions = ["How to book?", "Gold rate today", "Silver rate today", "Store timings"]
    elif intent == "booking":
        reply = (
            "Booking at the live rate is easy:\n1. Open Live Rates and tap Buy or Sell.\n2. Enter grams and tap Lock Rate.\n"
            "3. Confirm. Our desk confirms your booking and you get a notification.\nYou need a free account (no approval needed)."
        )
        links = [{"label": "Book now", "url": "/bullion-rates/"}]
    elif intent == "timings":
        if site and site.weekday_time:
            reply = f"We are open {site.weekday_label}: {site.weekday_time}."
            if site.sunday_time:
                reply += f" {site.sunday_label}: {site.sunday_time}."
        else:
            reply = "Please call the desk for today's timings."
        if phone:
            links = [{"label": f"Call {phone}", "url": f"tel:{phone}"}]
    elif intent == "contact":
        reply = f"You can call or WhatsApp our desk at {phone}." if phone else "Please use the contact page to reach us."
        if phone:
            digits = re.sub(r"\D", "", phone)[-10:]
            links = [{"label": "Call now", "url": f"tel:{phone}"}, {"label": "WhatsApp", "url": f"https://wa.me/91{digits}"}]
        links.append({"label": "Contact page", "url": "/contact/"})
    elif intent == "address":
        reply = f"Our store: {site.address}." if site and site.address else "Please see the contact page for our address."
        links = [{"label": "Get directions", "url": "/contact/"}]
    elif intent in ("payment", "shipping"):
        shop = ShopSettings.load()
        methods = []
        if shop.cod_enabled:
            methods.append("cash on delivery" + (f" (up to Rs. {shop.max_cod_amount:.0f})" if shop.max_cod_amount else ""))
        if shop.pay_at_store_enabled:
            methods.append("pay at store for pickup orders")
        if shop.online_payment_enabled and razorpay_keys()[0]:
            methods.append("online payment (UPI, cards, netbanking)")
        delivery = []
        if shop.delivery_enabled:
            if shop.free_shipping_above:
                delivery.append(f"home delivery (free above Rs. {shop.free_shipping_above:.0f}, otherwise Rs. {shop.shipping_fee:.0f})")
            else:
                delivery.append(f"home delivery (Rs. {shop.shipping_fee:.0f})" if shop.shipping_fee else "free home delivery")
        if shop.pickup_enabled:
            delivery.append("free store pickup")
        reply = f"Payment: {', '.join(methods) or 'please contact the desk'}.\nDelivery: {', '.join(delivery) or 'please contact the desk'}."
        reply += f"\nGST of {shop.gst_percent}% is added at checkout."
    elif intent == "returns":
        reply = (
            "Please contact our desk with your order number for return, refund or replacement requests. "
            "The desk will confirm the policy and eligibility for your order."
        )
        links = [{"label": "My orders", "url": "/account/"}]
    elif intent == "purity":
        reply = (
            "All our gold jewellery is BIS hallmarked. Purity is shown on every product (24K = 999, 22K = 916, 18K = 750). "
            "Bullion is 999 / 995 fine."
        )
        links = [{"label": "Shop hallmark jewellery", "url": "/category/"}]
    elif intent == "coupon":
        reply = "Have a coupon code? Apply it in your cart before checkout. Ask our desk on WhatsApp for current offers."
        links = [{"label": "Go to cart", "url": "/cart/"}]
    elif intent == "account":
        reply = (
            "Create a free account with your mobile number from the login popup. No approval is needed. "
            "Forgot your password? Contact the desk on WhatsApp and we will help you."
        )
    elif intent == "thanks":
        reply = "Happy to help! Anything else?"
    elif found:
        products = [_product_card(request, p) for p in found]
        reply = f"Here is what I found for \"{text}\":"
        links = [{"label": "See all results", "url": f"/category/?q={re.sub(r'[^a-zA-Z0-9 ]', '', text)[:40]}"}]
    else:
        reply = "Sorry, I did not get that. I can help with live rates, booking, orders, timings, payment, delivery and products."
        if phone:
            digits = re.sub(r"\D", "", phone)[-10:]
            links = [{"label": "Talk to the desk on WhatsApp", "url": f"https://wa.me/91{digits}"}]

    return {"reply": reply, "suggestions": suggestions, "links": links, "products": products}


class ChatThrottle(SimpleRateThrottle):
    scope = "chat"
    rate = "30/min"

    def get_cache_key(self, request, view):
        ident = request.user.pk if request.user.is_authenticated else self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class ChatAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ChatThrottle]

    def post(self, request):
        return Response(answer(request, str(request.data.get("message", ""))))
