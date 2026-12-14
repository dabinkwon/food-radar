from datetime import date

from django.core.management import call_command
from django.db import connection
from django.db.models import Count, Q
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import Ingredient, Market, MarketPrice, PriceChannel, PriceTrend, Variant


class IngredientFixtureTests(TestCase):
    fixtures = ['ingredients.json']

    def test_restores_all_models_and_valid_prices(self):
        self.assertTrue(Ingredient.objects.exists())
        self.assertTrue(Variant.objects.exists())
        self.assertTrue(Market.objects.exists())
        self.assertGreaterEqual(
            MarketPrice.objects.filter(original_price__gt=0).count(), 500
        )

        for model, original_field, kg_field in (
            (MarketPrice, 'original_price', 'price_per_kg'),
            (PriceTrend, 'average_price', 'avg_price_per_kg'),
        ):
            with self.subTest(model=model.__name__):
                self.assertEqual(
                    set(model.objects.values_list('channel', flat=True).order_by().distinct()),
                    set(PriceChannel.values),
                )
                self.assertTrue(model.objects.filter(**{f'{kg_field}__gt': 0}).exists())
                invalid_prices = (
                    Q(**{f'{original_field}__lte': 0}) | Q(**{f'{kg_field}__lte': 0})
                )
                self.assertFalse(model.objects.filter(invalid_prices).exists())

    def test_preserves_foreign_keys_and_unique_records(self):
        models_and_keys = (
            (Ingredient, ('category_code', 'item_code')),
            (Variant, ('ingredient_id', 'variety_code', 'grade_code')),
            (Market, ('market_code',)),
            (MarketPrice, ('market_id', 'variant_id', 'survey_date', 'channel', 'unit')),
            (PriceTrend, ('variant_id', 'survey_date', 'channel', 'unit')),
        )
        # 복원된 시장 가격과 등락률의 외래 키와 중복 여부를 검사한다.
        connection.check_constraints(table_names=[model._meta.db_table for model, _ in models_and_keys])
        for model, fields in models_and_keys:
            with self.subTest(model=model.__name__):
                duplicates = (
                    model.objects.order_by().values(*fields)
                    .annotate(rows=Count('pk')).filter(rows__gt=1)
                )
                self.assertFalse(duplicates.exists())

    def test_reloading_the_fixture_keeps_row_counts(self):
        models = (Ingredient, Variant, Market, MarketPrice, PriceTrend)
        original_counts = {model: model.objects.count() for model in models}

        call_command('loaddata', 'ingredients.json', verbosity=0)

        self.assertEqual({model: model.objects.count() for model in models}, original_counts)


class IngredientPriceAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ingredient = Ingredient.objects.create(
            name='감자', category_name='식량작물', category_code='100', item_code='152',
        )
        cls.trend_only_ingredient = Ingredient.objects.create(
            name='고구마', category_name='식량작물', category_code='100', item_code='151',
        )
        cls.variant = Variant.objects.create(
            ingredient=cls.ingredient, variety_code='01', variety_name='수미',
            grade_code='01', grade_name='상품',
        )
        cls.other_grade = Variant.objects.create(
            ingredient=cls.ingredient, variety_code='01', variety_name='수미',
            grade_code='02', grade_name='중품',
        )
        cls.other_variant = Variant.objects.create(
            ingredient=cls.trend_only_ingredient, variety_code='01', variety_name='밤고구마',
            grade_code='01', grade_name='상품',
        )
        cls.market = Market.objects.create(
            name='서울시장', market_code='001', region_code='1101', region_name='서울',
        )
        cls.other_market = Market.objects.create(
            name='부산시장', market_code='002', region_code='2100', region_name='부산',
        )
        cls.third_market = Market.objects.create(
            name='세종시장', market_code='003', region_code='2701', region_name='세종',
        )
        cls.old_date = date(2025, 12, 4)
        cls.previous_date = date(2026, 12, 10)
        cls.latest_date = date(2026, 12, 11)
        for survey_date, price_per_kg in (
            (cls.old_date, 800), (cls.previous_date, 1000), (cls.latest_date, 1250),
        ):
            cls.create_price(cls.market, survey_date, price_per_kg)

        cls.create_price(cls.market, cls.latest_date, 1600, channel=PriceChannel.RETAIL)
        cls.create_price(cls.other_market, cls.previous_date, 400, unit_size=10)
        cls.create_price(cls.other_market, cls.latest_date, 900)
        cls.create_price(cls.third_market, cls.latest_date, 100, unit='g')
        cls.create_price(cls.third_market, cls.latest_date, 200, variant=cls.other_grade)

        for variant in (cls.variant, cls.other_variant):
            PriceTrend.objects.create(
                variant=variant, survey_date=cls.old_date, channel=PriceChannel.WHOLESALE,
                unit='kg', unit_size=1, average_price=850, avg_price_per_kg=850,
                change_1d_pct=-1.25, change_1w_pct=2, change_1m_pct=None,
            )

    @classmethod
    def create_price(cls, market, survey_date, price_per_kg, **overrides):
        fields = {
            'market': market, 'variant': cls.variant, 'survey_date': survey_date,
            'channel': PriceChannel.WHOLESALE, 'unit': 'kg', 'unit_size': 1,
            'original_price': 5000, 'price_per_kg': price_per_kg,
        }
        MarketPrice.objects.create(**(fields | overrides))

    def ingredient_url(self, name, ingredient=None):
        return reverse(f'ingredients:{name}', args=[(ingredient or self.ingredient).pk])

    def test_market_list_returns_public_markets_and_filters_regions(self):
        url = reverse('ingredients:market-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 3)
        for region in ('1101', '서울'):
            with self.subTest(region=region):
                filtered = self.client.get(url, {'region': region})
                self.assertEqual(filtered.json(), [{
                    'id': self.market.pk, 'name': '서울시장',
                    'region_code': '1101', 'region_name': '서울',
                }])
        self.assertEqual(self.client.get(url, {'region': '9999'}).json(), [])

    def test_ingredient_list_returns_public_ingredients_and_searches_names(self):
        url = reverse('ingredients:ingredient-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 2)
        self.assertEqual(self.client.get(url, {'q': ' 감 '}).json(), [
            {'id': self.ingredient.pk, 'name': '감자'},
        ])
        self.assertEqual(self.client.get(url, {'q': '없는 품목'}).json(), [])

    def test_ingredient_detail_returns_only_its_variants(self):
        response = self.client.get(self.ingredient_url('ingredient-detail'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            'id': self.ingredient.pk,
            'name': '감자',
            'variants': [
                {'id': self.variant.pk, 'variety_name': '수미', 'grade_name': '상품'},
                {'id': self.other_grade.pk, 'variety_name': '수미', 'grade_name': '중품'},
            ],
        })
        missing_url = reverse('ingredients:ingredient-detail', args=[99999])
        self.assertEqual(self.client.get(missing_url).status_code, 404)

    def test_market_prices_use_latest_comparable_observations_and_previous_calendar_day(self):
        response = self.client.get(
            self.ingredient_url('ingredient-prices'), {'variant_id': self.variant.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            'survey_date': self.latest_date.isoformat(),
            'channel': PriceChannel.WHOLESALE,
            'prices': [
                {
                    'market_id': self.market.pk, 'market_name': '서울시장',
                    'price_per_kg': '1250.00', 'prev_price_per_kg': '1000.00',
                    'change_1d_pct': '25.00',
                },
                {
                    'market_id': self.other_market.pk, 'market_name': '부산시장',
                    'price_per_kg': '900.00', 'prev_price_per_kg': None,
                    'change_1d_pct': None,
                },
            ],
        })

    def test_market_price_date_filter_and_missing_day(self):
        url = self.ingredient_url('ingredient-prices')
        response = self.client.get(url, {'variant_id': self.variant.pk, 'date': self.old_date})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['survey_date'], self.old_date.isoformat())
        empty = self.client.get(url, {'variant_id': self.variant.pk, 'date': '2025-12-05'})
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.json(), {'survey_date': None, 'channel': None, 'prices': []})

    def test_market_price_never_converts_missing_kg_price(self):
        self.create_price(self.market, date(2026, 12, 12), None)
        response = self.client.get(
            self.ingredient_url('ingredient-prices'), {'variant_id': self.variant.pk},
        )
        self.assertEqual(response.status_code, 200)
        price = response.json()['prices'][0]
        self.assertIsNone(price['price_per_kg'])
        self.assertEqual(price['prev_price_per_kg'], '1250.00')
        self.assertIsNone(price['change_1d_pct'])

    def test_market_price_channel_market_and_region_filters_apply_before_date_selection(self):
        new_date = date(2026, 12, 12)
        self.create_price(self.market, new_date, 1800, channel=PriceChannel.RETAIL)
        url = self.ingredient_url('ingredient-prices')
        variant = {'variant_id': self.variant.pk}

        latest = self.client.get(url, variant).json()
        self.assertEqual(latest['survey_date'], new_date.isoformat())
        self.assertEqual(latest['channel'], PriceChannel.RETAIL)

        result = self.client.get(url, variant | {'channel': PriceChannel.WHOLESALE}).json()
        self.assertEqual(result['survey_date'], self.latest_date.isoformat())
        self.assertEqual(result['channel'], PriceChannel.WHOLESALE)

        for filters in ({'market_id': self.other_market.pk}, {'region': '2100'}, {'region': '부산'}):
            with self.subTest(filters=filters):
                response = self.client.get(url, variant | filters)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()['survey_date'], self.latest_date.isoformat())
                self.assertEqual([row['market_id'] for row in response.json()['prices']], [self.other_market.pk])

        filtered = self.client.get(url, variant | {'region': '2100', 'channel': PriceChannel.RETAIL})
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(filtered.json(), {'survey_date': None, 'channel': 'retail', 'prices': []})

    def test_history_filters_the_inclusive_period_and_does_not_fill_gaps(self):
        url = self.ingredient_url('ingredient-price-history')
        params = {'variant_id': self.variant.pk, 'market_id': self.market.pk}
        response = self.client.get(url, params | {'from': self.old_date, 'to': self.latest_date})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            'market_id': self.market.pk,
            'series': [
                {'survey_date': self.old_date.isoformat(), 'price_per_kg': '800.00'},
                {'survey_date': self.previous_date.isoformat(), 'price_per_kg': '1000.00'},
                {'survey_date': self.latest_date.isoformat(), 'price_per_kg': '1250.00'},
            ],
        })
        last_day = self.client.get(url, params | {'from': self.latest_date, 'to': self.latest_date})
        self.assertEqual(last_day.json()['series'], response.json()['series'][-1:])
        no_data = self.client.get(url, params | {'from': '2026-01-01', 'to': '2026-07-01'})
        self.assertEqual(no_data.json(), {'market_id': self.market.pk, 'series': []})

    def test_history_keeps_one_channel_and_pack_size(self):
        url = self.ingredient_url('ingredient-price-history')
        variant = {'variant_id': self.variant.pk}
        observations = (
            (self.market, PriceChannel.RETAIL, '1600.00'),
            (self.other_market, PriceChannel.WHOLESALE, '900.00'),
        )
        for market, channel, price in observations:
            with self.subTest(market=market.pk, channel=channel):
                response = self.client.get(url, variant | {'market_id': market.pk, 'channel': channel})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()['series'], [{
                    'survey_date': self.latest_date.isoformat(), 'price_per_kg': price,
                }])

    def test_missing_or_invalid_query_parameters_return_400(self):
        prices = self.ingredient_url('ingredient-prices')
        history = self.ingredient_url('ingredient-price-history')
        variant = {'variant_id': self.variant.pk}
        history_params = variant | {'market_id': self.market.pk}
        cases = (
            (prices, {}, 'variant_id'),
            (prices, variant | {'date': '2026-02-30'}, 'date'),
            (prices, variant | {'date': '2026-1-01'}, 'date'),
            (prices, variant | {'date': ''}, 'date'),
            (prices, variant | {'channel': '01'}, 'channel'),
            (prices, variant | {'market_id': 'wrong'}, 'market_id'),
            (history, variant, 'market_id'),
            (history, history_params | {'from': '2026-12-12', 'to': '2026-12-02'}, 'to'),
            (history, history_params | {'from': '20261201'}, 'from'),
            (history, history_params | {'channel': 'wrong'}, 'channel'),
            (self.ingredient_url('ingredient-trends'), variant | {'channel': 'wrong'}, 'channel'),
        )
        for url, params, field in cases:
            with self.subTest(field=field, params=params):
                response = self.client.get(url, params)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json())

    def test_unknown_or_unrelated_ids_return_404(self):
        for name in ('ingredient-prices', 'ingredient-price-history', 'ingredient-trends'):
            params = {'variant_id': self.other_variant.pk}
            if name == 'ingredient-price-history':
                params['market_id'] = self.market.pk
            with self.subTest(name=name):
                self.assertEqual(self.client.get(self.ingredient_url(name), params).status_code, 404)

        history = self.ingredient_url('ingredient-price-history')
        response = self.client.get(history, {'variant_id': self.variant.pk, 'market_id': 99999})
        self.assertEqual(response.status_code, 404)

    def test_trends_return_matching_observation_date_only(self):
        url = self.ingredient_url('ingredient-trends')
        variant = {'variant_id': self.variant.pk}
        latest = self.client.get(url, variant)
        self.assertEqual(latest.status_code, 200)
        self.assertEqual(latest.json(), {
            'survey_date': None, 'avg_price_per_kg': None, 'change_1d_pct': None,
            'change_1w_pct': None, 'change_1m_pct': None,
        })
        old = self.client.get(url, variant | {'date': self.old_date})
        self.assertEqual(old.status_code, 200)
        self.assertEqual(old.json(), {
            'survey_date': self.old_date.isoformat(), 'avg_price_per_kg': '850.00',
            'change_1d_pct': '-1.25', 'change_1w_pct': '2.00', 'change_1m_pct': None,
        })

    def test_trend_only_ingredient_keeps_its_actual_trend_date(self):
        response = self.client.get(
            self.ingredient_url('ingredient-trends', self.trend_only_ingredient),
            {'variant_id': self.other_variant.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['survey_date'], self.old_date.isoformat())

    def test_trends_require_the_same_channel_and_sale_unit_as_market_prices(self):
        PriceTrend.objects.create(
            variant=self.variant, survey_date=self.latest_date, channel=PriceChannel.WHOLESALE,
            unit='kg', unit_size=10, average_price=9000, avg_price_per_kg=900,
        )
        PriceTrend.objects.create(
            variant=self.variant, survey_date=self.latest_date, channel=PriceChannel.RETAIL,
            unit='kg', unit_size=1, average_price=1550, avg_price_per_kg=1550,
        )
        url = self.ingredient_url('ingredient-trends')
        params = {'variant_id': self.variant.pk, 'date': self.latest_date}
        wholesale = self.client.get(url, params | {'channel': PriceChannel.WHOLESALE})
        retail = self.client.get(url, params | {'channel': PriceChannel.RETAIL})
        self.assertEqual(wholesale.status_code, 200)
        self.assertIsNone(wholesale.json()['survey_date'])
        self.assertEqual(retail.status_code, 200)
        self.assertEqual(retail.json()['survey_date'], self.latest_date.isoformat())
        self.assertEqual(retail.json()['avg_price_per_kg'], '1550.00')

    def test_summary_returns_one_latest_market_price_per_price_bearing_ingredient(self):
        response = self.client.get(reverse('ingredients:price-summary'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [{
            'ingredient_id': self.ingredient.pk, 'ingredient_name': '감자',
            'variant_id': self.variant.pk, 'market_name': '서울시장',
            'survey_date': self.latest_date.isoformat(), 'price_per_kg': '1250.00',
        }])
