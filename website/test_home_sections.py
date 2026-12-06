from django.test import TestCase
from rest_framework.test import APIRequestFactory
from .api_views import AppHomeAPIView
from .models import Product, ProductCategory


class HomeProductSectionTests(TestCase):
    def setUp(self):
        self.category = ProductCategory.objects.create(title='Gold Pendants', slug='gold-pendants')
        self.gold = Product.objects.create(title='Gold Pendant', slug='gold-pendant', category=self.category, metal_type='gold', price=100)
        self.silver = Product.objects.create(title='Silver Coin', slug='silver-coin', category=self.category, metal_type='silver', price=50)
        self.hidden = Product.objects.create(title='Hidden', slug='hidden', category=self.category, metal_type='gold', price=1, is_active=False)

    def response(self):
        return AppHomeAPIView.as_view()(APIRequestFactory().get('/api/v1/home/')).data

    def test_sections_match_real_metal_and_exclude_inactive_products(self):
        data = self.response()
        sections = {s['key']: s for s in data['product_sections']}
        self.assertEqual([p['id'] for p in sections['gold']['products']], [self.gold.pk])
        self.assertEqual([p['id'] for p in sections['silver']['products']], [self.silver.pk])
        self.assertEqual(sections['gold']['metal'], 'gold')
        self.assertEqual(sections['category_gold-pendants']['query'], self.category.title)
        for section in sections.values():
            self.assertNotIn(self.hidden.pk, [p['id'] for p in section['products']])
        self.assertEqual(len(data['products']), 2)

    def test_empty_metal_shelf_is_hidden_and_duplicate_category_is_not_repeated(self):
        self.silver.is_active = False
        self.silver.save()
        keys = [s['key'] for s in self.response()['product_sections']]
        self.assertEqual(keys, ['new_arrivals', 'gold'])

    def test_new_arrivals_are_bounded_and_ordered_newest_first(self):
        for i in range(8):
            Product.objects.create(title=f'Pendant {i}', slug=f'pendant-{i}', category=self.category, metal_type='gold', price=100)
        newest = Product.objects.latest('id')
        sections = self.response()['product_sections']
        self.assertTrue(all(len(s['products']) <= 6 for s in sections))
        self.assertEqual(sections[0]['products'][0]['id'], newest.pk)

    def test_out_of_stock_card_stays_visible_but_is_not_orderable(self):
        self.gold.stock_quantity = 0
        self.gold.save()
        gold = next(s for s in self.response()['product_sections'] if s['key'] == 'gold')
        self.assertFalse(gold['products'][0]['is_in_stock'])
