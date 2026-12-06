from unittest.mock import patch
from django.test import TestCase
from rest_framework.test import APIRequestFactory
from .api_views import AppHomeAPIView, ContactAPIView, LiveRatesAPIView
from .models import WebsiteSettings
from .views import get_market_base_rates


class TradingContactsTests(TestCase):
    def test_booking_and_help_numbers_are_published_and_admin_editable(self):
        site = WebsiteSettings.objects.create()
        factory = APIRequestFactory()
        market = {'market_open': False, 'source': 'test', 'updated': 'now'}
        with patch('website.api_views._fetch_market_bullion_rates', return_value=market):
            for view in (AppHomeAPIView, ContactAPIView, LiveRatesAPIView):
                data = view.as_view()(factory.get('/api/v1/')).data
                self.assertEqual(data['booking_phone_numbers'], ['9977926475', '8453034567'])
                self.assertEqual(data['help_phone_numbers'], ['8485960005', '9644211199'])
        site.booking_phone_1 = '9000000001'
        site.help_phone_2 = ''
        site.save()
        data = ContactAPIView.as_view()(factory.get('/api/v1/contact/')).data
        self.assertEqual(data['booking_phone_numbers'][0], '9000000001')
        self.assertEqual(data['help_phone_numbers'], ['8485960005'])

    def test_futures_publish_distinct_provider_buy_sell_without_commas(self):
        data = get_market_base_rates({'gold_10gm': 1000, 'silver_1kg': 2000,
                                     'gold_10gm_bid': 990, 'gold_10gm_ask': 1010,
                                     'silver_1kg_bid': 1990, 'silver_1kg_ask': 2010})
        self.assertEqual([data[k] for k in ('gold_buy', 'gold_sell', 'silver_buy', 'silver_sell')], ['990', '1010', '1990', '2010'])
        self.assertEqual(data['gold_rtgs'], '1000')

    def test_missing_side_is_not_synthesized_from_mid_rate(self):
        data = get_market_base_rates({'gold_10gm': 1000, 'silver_1kg': 2000})
        self.assertEqual(data['gold_buy'], '')
        self.assertEqual(data['gold_sell'], '')
        self.assertEqual(data['silver_buy'], '')
        self.assertEqual(data['silver_sell'], '')
