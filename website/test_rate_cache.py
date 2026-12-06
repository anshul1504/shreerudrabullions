from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from . import views


@override_settings(BULLION_RATES_CACHE_SECONDS=60)
class MarketRateCacheTests(SimpleTestCase):
    def setUp(self):
        views._market_rates_cache.update(value=None, at=0.0)
        self.addCleanup(views._market_rates_cache.update, value=None, at=0.0)

    def test_rate_api_called_once_per_window(self):
        with patch.object(views, "_fetch_market_bullion_rates_uncached", return_value={"source": "X"}) as fetch:
            first = views._fetch_market_bullion_rates()
            first["source"] = "changed by caller"
            second = views._fetch_market_bullion_rates()
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual(second["source"], "X")

    def test_failed_fetch_is_cached_too(self):
        with patch.object(views, "_fetch_market_bullion_rates_uncached", return_value={"source": "Unavailable"}) as fetch:
            views._fetch_market_bullion_rates()
            views._fetch_market_bullion_rates()
        self.assertEqual(fetch.call_count, 1)
