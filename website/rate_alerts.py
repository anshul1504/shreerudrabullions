"""Persistent threshold detection and retryable push outbox, run by a server worker."""
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from .models import RateAlertEvent, RateAlertSettings, RateAlertState, WebsiteSettings
from .push_notifications import send_rate_alert_notification
from .templatetags.sr_tags import inr
from .views import _fetch_market_bullion_rates, get_bullion_rate_rows

# Every row on the Live Rates board, grouped by metal. Rows of one metal share
# a feed, so a move usually shows on all of them together; one notification per
# metal lists them all instead of sending up to five pushes at once.
RATE_ROWS = {
    "gold_rtgs": ("GOLD RTGS", "Gold", "10 GM"),
    "gold_999": ("GOLD 999", "Gold", "10 GM"),
    "gold_9950": ("GOLD 99.50", "Gold", "10 GM"),
    "silver_rtgs": ("SILVER RTGS", "Silver", "1 KG"),
    "silver_peti_rtgs": ("SILVER PETI RTGS", "Silver", "1 KG"),
    "silver_peti_tukda": ("SILVER PETI TUKDA", "Silver", "1 KG"),
    "silver_chorsa_99": ("SILVER CHORSA 99", "Silver", "1 KG"),
    "silver_kacchi_50_90": ("SILVER KACCHI (50-90T)", "Silver", "1 KG"),
}


def _metal_enabled(settings, metal):
    return settings.gold_enabled if metal == "Gold" else settings.silver_enabled


def _parse_rate(value):
    try:
        rate = Decimal(str(value if value is not None else "").replace(",", ""))
    except InvalidOperation:
        return None
    return rate if rate.is_finite() and rate > 0 else None


def observe_rates(rows):
    settings = RateAlertSettings.load()
    if not settings.is_enabled:
        return 0
    by_metal = {}
    for row in rows:
        key = row.get("key")
        if key not in RATE_ROWS:
            continue
        current = _parse_rate(row.get("sell"))
        if current is None:
            continue
        label, metal, unit = RATE_ROWS[key]
        if _metal_enabled(settings, metal):
            by_metal.setdefault(metal, []).append((key, row.get("label") or label, row.get("unit") or unit, current))

    created = 0
    for metal, items in by_metal.items():
        with transaction.atomic():
            states = {s.rate_key: s for s in RateAlertState.objects.select_for_update().filter(rate_key__in=[i[0] for i in items])}
            moved = []
            for key, label, unit, current in items:
                state = states.get(key)
                if state is None:
                    # First sighting of a rate only records where it starts.
                    states[key] = RateAlertState.objects.create(rate_key=key, baseline=current, last_observed=current)
                    continue
                if abs(current - state.baseline) >= settings.threshold:
                    moved.append((key, label, unit, current, state.baseline))
            if moved:
                lead_key, lead_label, lead_unit, lead_current, lead_baseline = moved[0]
                metal_keys = [k for k, v in RATE_ROWS.items() if v[1] == metal]
                # Supersede unsent older observations instead of sending stale bursts.
                RateAlertEvent.objects.filter(rate_key__in=metal_keys, status="pending").update(status="skipped")
                RateAlertEvent.objects.create(
                    rate_key=lead_key, label=lead_label, unit=lead_unit,
                    previous_rate=lead_baseline, current_rate=lead_current, change=lead_current - lead_baseline,
                    details="\n".join(f"{label} ₹{inr(current)}" for key, label, unit, current in items if key != lead_key),
                )
                created += 1
            for key, label, unit, current in items:
                state = states[key]
                if moved:
                    state.baseline = current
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
            metal = RATE_ROWS.get(event.rate_key, ("", "Gold" if event.rate_key.startswith("gold") else "Silver", ""))[1]
            metal_enabled = _metal_enabled(settings, metal)
            if not metal_enabled or event.created_at < timezone.now() - timedelta(minutes=10):
                event.status = "skipped"
                event.save(update_fields=["status"])
                continue
            direction = "up" if event.change > 0 else "down"
            title = f"{metal} rates {direction} ₹{inr(abs(event.change))} / {event.unit}"
            lines = [f"{event.label} ₹{inr(event.previous_rate)} → ₹{inr(event.current_rate)}"]
            lines += [line for line in event.details.splitlines() if line]
            lines.append("Rates are indicative; desk confirmation required.")
            body = "\n".join(lines)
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
