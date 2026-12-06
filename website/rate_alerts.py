"""Persistent threshold detection and retryable push outbox, run by a server worker."""
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from .models import RateAlertEvent, RateAlertSettings, RateAlertState, WebsiteSettings
from .push_notifications import send_rate_alert_notification
from .templatetags.sr_tags import inr
from .views import _fetch_market_bullion_rates, get_bullion_rate_rows

TRACKED = {"gold_rtgs": ("GOLD RTGS", "10 GM"), "silver_rtgs": ("SILVER RTGS", "1 KG")}


def observe_rates(rows):
    settings = RateAlertSettings.load()
    if not settings.is_enabled:
        return 0
    created = 0
    for row in rows:
        key = row.get("key")
        if key not in TRACKED or not getattr(settings, "gold_enabled" if key == "gold_rtgs" else "silver_enabled"):
            continue
        try:
            current = Decimal(str(row.get("sell", "")).replace(",", ""))
            if not current.is_finite() or current <= 0:
                continue
        except InvalidOperation:
            continue
        with transaction.atomic():
            state, first = RateAlertState.objects.select_for_update().get_or_create(
                rate_key=key, defaults={"baseline": current, "last_observed": current},
            )
            if first:
                continue
            change = current - state.baseline
            if abs(change) >= settings.threshold:
                # Supersede unsent older observations instead of sending stale bursts.
                RateAlertEvent.objects.filter(rate_key=key, status="pending").update(status="skipped")
                label, unit = TRACKED[key]
                RateAlertEvent.objects.create(rate_key=key, label=label, unit=unit,
                    previous_rate=state.baseline, current_rate=current, change=change)
                state.baseline = current
                created += 1
            state.last_observed = current
            state.save(update_fields=["baseline", "last_observed", "updated_at"])
    return created


def deliver_pending_alerts():
    settings = RateAlertSettings.load()
    if not settings.is_enabled:
        RateAlertEvent.objects.filter(status="pending").update(status="skipped")
        return 0
    sent = 0
    keys = list(RateAlertEvent.objects.filter(status="pending", next_attempt_at__lte=timezone.now()).values_list("pk", flat=True)[:20])
    for pk in keys:
        with transaction.atomic():
            event = RateAlertEvent.objects.select_for_update().get(pk=pk)
            if event.status != "pending":
                continue
            metal_enabled = settings.gold_enabled if event.rate_key == "gold_rtgs" else settings.silver_enabled
            if not metal_enabled or event.created_at < timezone.now() - timedelta(minutes=10):
                event.status = "skipped"
                event.save(update_fields=["status"])
                continue
            direction = "up" if event.change > 0 else "down"
            title = f"{event.label} {direction} ₹{inr(abs(event.change))}"
            body = f"Sell: ₹{inr(event.previous_rate)} → ₹{inr(event.current_rate)} / {event.unit}. Rates are indicative; desk confirmation required."
            success = send_rate_alert_notification(title, body, {
                "type": "rate_alert", "event_id": event.pk, "rate_key": event.rate_key,
                "direction": direction, "change": event.change, "rate": event.current_rate,
                "unit": event.unit, "screen": "rates", "observed_at": event.created_at.isoformat(),
            })
            event.attempts += 1
            if success:
                event.status, event.sent_at = "sent", timezone.now()
                sent += 1
            else:
                event.next_attempt_at = timezone.now() + timedelta(seconds=min(300, 15 * (2 ** min(event.attempts, 5))))
            event.save(update_fields=["status", "sent_at", "attempts", "next_attempt_at"])
    return sent


def poll_rate_alerts():
    market = _fetch_market_bullion_rates()
    # Blank/closed feeds must not turn a zero or fallback value into an alert.
    if not market.get("market_open"):
        return 0
    rows, _, _ = get_bullion_rate_rows(WebsiteSettings.objects.first(), market)
    return observe_rates(rows)
