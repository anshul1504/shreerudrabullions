"""Live-rate Buy/Sell bookings.

A customer first asks for a quote, which locks the current rate for
BookingSettings.rate_lock_seconds inside a signed token. Submitting the token
creates a pending booking that the admin confirms or rejects.

Rate columns are from the dealer's side: the "buy" column is what the dealer
pays (used when the customer sells) and the "sell" column is what the dealer
charges (used when the customer buys).
"""

import hashlib
import uuid

from datetime import timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.core import signing
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import BookingSettings, RateBooking, WebsiteSettings
from .views import _fetch_market_bullion_rates, get_bullion_rate_rows

QUOTE_SALT = "website.rate-booking-quote"
UNIT_GRAMS = {"10 GM": Decimal("10"), "1 KG": Decimal("1000")}
ACTIVE_STATUSES = (RateBooking.STATUS_PENDING, RateBooking.STATUS_CONFIRMED)


def current_rate_rows():
    rows, _source, _updated = get_bullion_rate_rows(WebsiteSettings.objects.first(), _fetch_market_bullion_rates())
    return rows


def _to_decimal(value):
    try:
        return Decimal(str(value).replace(",", "").strip())
    except (InvalidOperation, AttributeError):
        return None


def format_grams(value):
    """10.000 -> "10", 2.500 -> "2.5" (normalize() alone would give "1E+1")."""
    return format(value.normalize(), "f")


def _money(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _limits(settings, metal):
    if metal == "Gold":
        return settings.min_gold_grams, settings.max_gold_grams
    return settings.min_silver_grams, settings.max_silver_grams


def _used_today(user):
    start = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    total = RateBooking.objects.filter(
        user=user, created_at__gte=start, status__in=ACTIVE_STATUSES
    ).aggregate(total=Sum("amount"))["total"]
    return total or Decimal("0")


def _daily_limit_error(settings, user, amount):
    if settings.max_amount_per_day and _used_today(user) + amount > settings.max_amount_per_day:
        return f"This booking is above your daily limit of Rs. {settings.max_amount_per_day:,.2f}."
    return None


def _error(message, code=status.HTTP_400_BAD_REQUEST):
    return Response({"detail": message}, status=code)


def serialize_booking(booking):
    return {
        "id": booking.id,
        "side": booking.side,
        "side_label": "Buy" if booking.side == RateBooking.SIDE_BUY else "Sell",
        "rate_key": booking.rate_key,
        "rate_label": booking.rate_label,
        "metal": booking.metal,
        "unit": booking.unit,
        "quantity_grams": format_grams(booking.quantity_grams),
        "rate": str(booking.rate),
        "amount": str(booking.amount),
        "status": booking.status,
        "status_label": booking.get_status_display(),
        "customer_note": booking.customer_note,
        "admin_note": booking.admin_note,
        "created_at": booking.created_at.isoformat(),
        "reviewed_at": booking.reviewed_at.isoformat() if booking.reviewed_at else None,
    }


class BookingSettingsAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        settings = BookingSettings.load()
        return Response(
            {
                "is_enabled": settings.is_enabled,
                "allow_buy": settings.allow_buy,
                "allow_sell": settings.allow_sell,
                "rate_lock_seconds": settings.rate_lock_seconds,
                "gold": {"min_grams": str(settings.min_gold_grams), "max_grams": str(settings.max_gold_grams)},
                "silver": {"min_grams": str(settings.min_silver_grams), "max_grams": str(settings.max_silver_grams)},
                "max_amount_per_day": str(settings.max_amount_per_day),
                "closed_message": settings.closed_message,
            }
        )


class BookingQuoteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        settings = BookingSettings.load()
        if not settings.is_enabled:
            return _error(settings.closed_message)

        side = str(request.data.get("side", "")).lower()
        if side not in (RateBooking.SIDE_BUY, RateBooking.SIDE_SELL):
            return _error("Choose Buy or Sell.")
        if side == RateBooking.SIDE_BUY and not settings.allow_buy:
            return _error("Buy bookings are not available right now.")
        if side == RateBooking.SIDE_SELL and not settings.allow_sell:
            return _error("Sell bookings are not available right now.")

        quantity = _to_decimal(request.data.get("quantity_grams"))
        if quantity is None or quantity <= 0:
            return _error("Enter a valid quantity in grams.")

        rate_key = str(request.data.get("rate_key", ""))
        row = next((row for row in current_rate_rows() if row["key"] == rate_key), None)
        if row is None:
            return _error("This rate is not available.", status.HTTP_404_NOT_FOUND)

        # Customer buys at the dealer's sell rate and sells at the dealer's buy rate.
        rate = _to_decimal(row["sell"] if side == RateBooking.SIDE_BUY else row["buy"])
        if rate is None or rate <= 0:
            return _error(settings.closed_message)

        minimum, maximum = _limits(settings, row["metal"])
        if quantity < minimum or quantity > maximum:
            return _error(f"Quantity must be between {format_grams(minimum)} g and {format_grams(maximum)} g.")

        unit_grams = UNIT_GRAMS.get(row["unit"])
        if unit_grams is None:
            return _error("This rate cannot be booked.")
        amount = _money(rate * quantity / unit_grams)

        limit_error = _daily_limit_error(settings, request.user, amount)
        if limit_error:
            return _error(limit_error)

        quoted_at = timezone.now()
        token = signing.dumps(
            {
                "user": request.user.id,
                "quote_id": uuid.uuid4().hex,
                "side": side,
                "rate_key": row["key"],
                "rate_label": row["label"],
                "metal": row["metal"],
                "unit": row["unit"],
                "unit_grams": str(unit_grams),
                "quantity_grams": str(quantity),
                "rate": str(rate),
                "amount": str(amount),
                "quoted_at": quoted_at.isoformat(),
            },
            salt=QUOTE_SALT,
        )
        return Response(
            {
                "quote_token": token,
                "side": side,
                "rate_key": row["key"],
                "rate_label": row["label"],
                "metal": row["metal"],
                "unit": row["unit"],
                "quantity_grams": format_grams(quantity),
                "rate": str(rate),
                "amount": str(amount),
                "expires_in": settings.rate_lock_seconds,
                "expires_at": (quoted_at + timedelta(seconds=settings.rate_lock_seconds)).isoformat(),
            }
        )


class BookingListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        bookings = RateBooking.objects.filter(user=request.user)[:100]
        return Response({"bookings": [serialize_booking(booking) for booking in bookings]})

    def post(self, request):
        settings = BookingSettings.load()
        if not settings.is_enabled:
            return _error(settings.closed_message)
        try:
            quote = signing.loads(
                str(request.data.get("quote_token", "")),
                salt=QUOTE_SALT,
                max_age=settings.rate_lock_seconds,
            )
        except signing.SignatureExpired:
            return _error("The locked rate has expired. Please refresh the rate and try again.")
        except signing.BadSignature:
            return _error("Invalid booking quote. Please refresh the rate and try again.")
        if quote.get("user") != request.user.id:
            return _error("Invalid booking quote. Please refresh the rate and try again.")

        fingerprint = hashlib.sha256(str(request.data.get("quote_token", "")).encode()).hexdigest()
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
            existing = RateBooking.objects.filter(quote_fingerprint=fingerprint, user=request.user).first()
            if existing:
                return Response({"message": "This booking has already been received.", "booking": serialize_booking(existing)})
            settings = BookingSettings.load()
            if not settings.is_enabled:
                return _error(settings.closed_message)
            if quote["side"] == RateBooking.SIDE_BUY and not settings.allow_buy:
                return _error("Buy bookings are not available right now.")
            if quote["side"] == RateBooking.SIDE_SELL and not settings.allow_sell:
                return _error("Sell bookings are not available right now.")
            amount = Decimal(quote["amount"])
            minimum, maximum = _limits(settings, quote["metal"])
            if not minimum <= Decimal(quote["quantity_grams"]) <= maximum:
                return _error("Booking limits have changed. Please request a new quote.")
            limit_error = _daily_limit_error(settings, request.user, amount)
            if limit_error:
                return _error(limit_error)
            booking = RateBooking.objects.create(
                quote_fingerprint=fingerprint,
                user=request.user,
                side=quote["side"], rate_key=quote["rate_key"], rate_label=quote["rate_label"],
                metal=quote["metal"], unit=quote["unit"], unit_grams=Decimal(quote["unit_grams"]),
                quantity_grams=Decimal(quote["quantity_grams"]), rate=Decimal(quote["rate"]), amount=amount,
                customer_note=str(request.data.get("note", "")).strip()[:500], rate_quoted_at=quote["quoted_at"],
            )
        return Response(
            {
                "message": "Your booking has been received. Our team will confirm it shortly.",
                "booking": serialize_booking(booking),
            },
            status=status.HTTP_201_CREATED,
        )


class BookingCancelAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        booking = RateBooking.objects.filter(user=request.user, pk=pk).first()
        if booking is None:
            return _error("Booking not found.", status.HTTP_404_NOT_FOUND)
        if booking.status != RateBooking.STATUS_PENDING:
            return _error("Only pending bookings can be cancelled.")
        booking.status = RateBooking.STATUS_CANCELLED
        booking.reviewed_at = timezone.now()
        booking.save(update_fields=["status", "reviewed_at"])
        return Response({"message": "Your booking has been cancelled.", "booking": serialize_booking(booking)})
