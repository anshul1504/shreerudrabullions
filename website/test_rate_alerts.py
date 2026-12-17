from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from .models import RateAlertSettings, RateAlertState, RateAlertEvent
from .rate_alerts import observe_rates, deliver_pending_alerts, poll_rate_alerts


def rates(gold="126000", silver="153000", buy="125900"):
    return [
        {"key": "gold_rtgs", "sell": gold, "buy": buy},
        {"key": "silver_rtgs", "sell": silver, "buy": "152900"},
    ]


class RateAlertTests(TestCase):
    def setUp(self):
        # These checks use a Rs 300 step; the shipped default (Rs 50) is tested in test_devices.
        config = RateAlertSettings.load()
        config.threshold = Decimal("300")
        config.save()

    def test_admin_threshold_change_applies_without_resetting_previous_alert(self):
        config = RateAlertSettings.load()
        config.threshold = Decimal("500")
        config.save()
        observe_rates(rates())
        self.assertEqual(observe_rates(rates(gold="126499", silver="152501")), 0)
        self.assertEqual(observe_rates(rates(gold="126500", silver="152500")), 2)
        config.threshold = Decimal("100")
        config.save()
        self.assertEqual(observe_rates(rates(gold="126600", silver="152400")), 2)
        self.assertEqual(RateAlertEvent.objects.count(), 4)

    def test_first_observation_only_seeds_baselines(self):
        self.assertEqual(observe_rates(rates()), 0)
        self.assertEqual(RateAlertState.objects.count(), 2)
        self.assertFalse(RateAlertEvent.objects.exists())

    def test_299_does_not_alert_but_exactly_300_does(self):
        observe_rates(rates())
        self.assertEqual(observe_rates(rates(gold="126299")), 0)
        self.assertEqual(observe_rates(rates(gold="126300")), 1)
        event = RateAlertEvent.objects.get()
        self.assertEqual(event.change, Decimal("300"))
        self.assertEqual(event.unit, "10 GM")

    def test_cumulative_changes_compare_with_last_alert_not_last_poll(self):
        observe_rates(rates())
        observe_rates(rates(gold="126100"))
        observe_rates(rates(gold="126200"))
        self.assertEqual(observe_rates(rates(gold="126300")), 1)
        self.assertEqual(observe_rates(rates(gold="126500")), 0)

    def test_300_fall_after_rise_is_a_new_alert(self):
        observe_rates(rates())
        observe_rates(rates(gold="126300"))
        self.assertEqual(observe_rates(rates(gold="126000")), 1)
        self.assertEqual(RateAlertEvent.objects.first().change, Decimal("-300"))

    def test_same_rate_and_buy_only_movement_do_not_repeat(self):
        observe_rates(rates())
        observe_rates(rates(gold="126300"))
        self.assertEqual(observe_rates(rates(gold="126300", buy="130000")), 0)
        self.assertEqual(RateAlertEvent.objects.count(), 1)

    def test_both_metals_track_independent_thresholds_and_units(self):
        observe_rates(rates())
        self.assertEqual(observe_rates(rates(gold="126300", silver="152700")), 2)
        self.assertEqual(RateAlertEvent.objects.get(rate_key="silver_rtgs").unit, "1 KG")
        self.assertEqual(RateAlertEvent.objects.get(rate_key="silver_rtgs").change, Decimal("-300"))

    def test_other_rows_are_tracked_too(self):
        observe_rates([{"key": "gold_999", "sell": "126000"}])
        self.assertEqual(observe_rates([{"key": "gold_999", "sell": "126300"}]), 1)
        event = RateAlertEvent.objects.get()
        self.assertEqual((event.rate_key, event.label, event.change), ("gold_999", "GOLD 999", Decimal("300")))

    def test_unknown_rows_are_ignored(self):
        observe_rates([{"key": "platinum", "sell": "126000"}])
        self.assertFalse(RateAlertState.objects.exists())

    @patch("website.rate_alerts.send_rate_alert_notification", return_value=True)
    def test_one_push_per_metal_lists_every_rate(self, send):
        def board(shift=0):
            return [
                {"key": "gold_rtgs", "label": "GOLD RTGS", "sell": str(126000 + shift)},
                {"key": "gold_999", "label": "GOLD 999", "sell": str(127000 + shift)},
                {"key": "gold_9950", "label": "GOLD 99.50", "sell": str(126500 + shift)},
                {"key": "silver_rtgs", "label": "SILVER RTGS", "sell": "153000"},
                {"key": "silver_chorsa_99", "label": "SILVER CHORSA 99", "sell": "151000"},
            ]
        observe_rates(board())
        self.assertEqual(observe_rates(board(shift=300)), 1)
        self.assertEqual(deliver_pending_alerts(), 1)
        title, body, data = send.call_args.args
        self.assertEqual(title, "Gold rates up ₹300 / 10 GM")
        self.assertIn("GOLD RTGS ₹1,26,000 → ₹1,26,300", body)
        self.assertIn("GOLD 999 ₹1,27,300", body)
        self.assertIn("GOLD 99.50 ₹1,26,800", body)
        self.assertNotIn("SILVER", body)
        # All gold baselines moved together, so no second alert for the same move.
        self.assertEqual(observe_rates(board(shift=300)), 0)

    def test_silver_rows_alert_when_only_a_peti_rate_moves(self):
        rows = [{"key": "silver_rtgs", "sell": "153000"}, {"key": "silver_peti_tukda", "sell": "150000"}]
        observe_rates(rows)
        rows[1]["sell"] = "149600"
        self.assertEqual(observe_rates(rows), 1)
        self.assertEqual(RateAlertEvent.objects.get().rate_key, "silver_peti_tukda")

    def test_invalid_blank_and_non_positive_rates_are_ignored(self):
        for bad in ["", "NaN", "Infinity", "-1", "0", "n/a"]:
            with self.subTest(value=bad):
                observe_rates(rates(gold=bad, silver=bad))
        self.assertFalse(RateAlertState.objects.exists())

    def test_admin_threshold_and_metal_switches_apply(self):
        settings = RateAlertSettings.load()
        settings.threshold = 500
        settings.silver_enabled = False
        settings.save()
        observe_rates(rates())
        self.assertEqual(observe_rates(rates(gold="126300", silver="154000")), 0)
        self.assertEqual(observe_rates(rates(gold="126500", silver="154000")), 1)
        self.assertFalse(RateAlertState.objects.filter(rate_key="silver_rtgs").exists())

    @patch("website.rate_alerts.send_rate_alert_notification", return_value=True)
    def test_successful_delivery_has_expected_payload_and_does_not_repeat(self, send):
        observe_rates(rates())
        observe_rates(rates(gold="126300"))
        self.assertEqual(deliver_pending_alerts(), 1)
        self.assertEqual(deliver_pending_alerts(), 0)
        title, body, data = send.call_args.args
        self.assertIn("up ₹300", title)
        self.assertIn("1,26,000 → ₹1,26,300", body)
        self.assertEqual(data["type"], "rate_alert")
        self.assertEqual(data["screen"], "rates")
        self.assertEqual(RateAlertEvent.objects.get().status, "sent")

    @patch("website.rate_alerts.send_rate_alert_notification", side_effect=[False, True])
    def test_failed_delivery_is_retried_without_duplicate_event(self, send):
        observe_rates(rates())
        observe_rates(rates(gold="126300"))
        self.assertEqual(deliver_pending_alerts(), 0)
        self.assertEqual(observe_rates(rates(gold="126300")), 0)
        self.assertEqual(RateAlertEvent.objects.count(), 1)
        RateAlertEvent.objects.update(next_attempt_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(deliver_pending_alerts(), 1)
        self.assertEqual(RateAlertEvent.objects.get().attempts, 2)

    @patch("website.rate_alerts.send_rate_alert_notification", return_value=True)
    def test_pending_old_alert_is_superseded_by_new_movement(self, send):
        observe_rates(rates())
        observe_rates(rates(gold="126300"))
        observe_rates(rates(gold="126600"))
        self.assertEqual(RateAlertEvent.objects.filter(status="skipped").count(), 1)
        self.assertEqual(deliver_pending_alerts(), 1)
        self.assertEqual(send.call_count, 1)

    @patch("website.rate_alerts.send_rate_alert_notification")
    def test_disabled_or_stale_alerts_are_not_sent(self, send):
        observe_rates(rates())
        observe_rates(rates(gold="126300"))
        RateAlertEvent.objects.update(created_at=timezone.now() - timedelta(minutes=11))
        self.assertEqual(deliver_pending_alerts(), 0)
        settings = RateAlertSettings.load()
        settings.is_enabled = False
        settings.save()
        self.assertEqual(observe_rates(rates(gold="128000")), 0)
        self.assertEqual(deliver_pending_alerts(), 0)
        send.assert_not_called()

    @patch("website.rate_alerts.get_bullion_rate_rows")
    @patch("website.rate_alerts._fetch_market_bullion_rates", return_value={"market_open": False})
    def test_closed_feed_does_not_trigger_alerts(self, fetch, rows):
        self.assertEqual(poll_rate_alerts(), 0)
        rows.assert_not_called()
