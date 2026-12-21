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
        self.assertEqual(Market.objects.count(), 5)
        self.assertGreaterEqual(
            MarketPrice.objects.filter(original_price__gt=0).count(), 500
        )

        for model, original_field, kg_field in (
            (MarketPrice, 'original_price', 'price_per_kg'),
            (PriceTrend, 'average_price', 'avg_price_per_kg'),
        ):
            with self.subTest(model=model.__name__):
                # 추천은 서울 소매 5곳만 비교하므로 소매 데이터만 수집한다.
                self.assertEqual(
                    set(model.objects.values_list('channel', flat=True).order_by().distinct()),
                    {PriceChannel.RETAIL},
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

        cls.create_price(cls.other_market, cls.previous_date, 400, unit_size=10)
        cls.create_price(cls.other_market, cls.latest_date, 900)
        cls.create_price(cls.third_market, cls.latest_date, 100, unit='g')
        cls.create_price(cls.third_market, cls.latest_date, 200, variant=cls.other_grade)

        for variant in (cls.variant, cls.other_variant):
            PriceTrend.objects.create(
                variant=variant, survey_date=cls.old_date, channel=PriceChannel.RETAIL,
                unit='kg', unit_size=1, average_price=850, avg_price_per_kg=850,
                change_1d_pct=-1.25, change_1w_pct=2, change_1m_pct=None,
            )

    @classmethod
    def create_price(cls, market, survey_date, price_per_kg, **overrides):
        fields = {
            'market': market, 'variant': cls.variant, 'survey_date': survey_date,
            'channel': PriceChannel.RETAIL, 'unit': 'kg', 'unit_size': 1,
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

    def test_market_prices_use_latest_comparable_observations_and_previous_observation(self):
        response = self.client.get(
            self.ingredient_url('ingredient-prices'), {'variant_id': self.variant.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            'survey_date': self.latest_date.isoformat(),
            'channel': PriceChannel.RETAIL,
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

    def test_change_compares_with_previous_business_day_across_weekend(self):
        variant = Variant.objects.create(
            ingredient=self.ingredient, variety_code='09', variety_name='두백',
            grade_code='04', grade_name='상품',
        )
        # 금요일 1000원 → 월요일 1100원, 일요일은 조사 없음
        self.create_price(self.market, date(2026, 12, 4), 1000, variant=variant)
        self.create_price(self.market, date(2026, 12, 7), 1100, variant=variant)
        # 4일을 넘게 떨어진 이전 값은 전일 대비로 쓰지 않는다.
        self.create_price(self.other_market, date(2026, 12, 1), 500, variant=variant)
        self.create_price(self.other_market, date(2026, 12, 7), 600, variant=variant)

        response = self.client.get(
            self.ingredient_url('ingredient-prices'), {'variant_id': variant.pk},
        )

        by_market = {price['market_id']: price for price in response.json()['prices']}
        self.assertEqual(by_market[self.market.pk]['prev_price_per_kg'], '1000.00')
        self.assertEqual(by_market[self.market.pk]['change_1d_pct'], '10.00')
        self.assertIsNone(by_market[self.other_market.pk]['prev_price_per_kg'])
        self.assertIsNone(by_market[self.other_market.pk]['change_1d_pct'])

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

    def test_market_price_market_and_region_filters_apply_before_date_selection(self):
        new_date = date(2026, 12, 12)
        self.create_price(self.market, new_date, 1800)
        url = self.ingredient_url('ingredient-prices')
        variant = {'variant_id': self.variant.pk}

        latest = self.client.get(url, variant).json()
        self.assertEqual(latest['survey_date'], new_date.isoformat())
        self.assertEqual(latest['channel'], PriceChannel.RETAIL)

        for filters in ({'market_id': self.other_market.pk}, {'region': '2100'}, {'region': '부산'}):
            with self.subTest(filters=filters):
                response = self.client.get(url, variant | filters)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()['survey_date'], self.latest_date.isoformat())
                self.assertEqual([row['market_id'] for row in response.json()['prices']], [self.other_market.pk])

        filtered = self.client.get(url, variant | {'region': '2100', 'channel': PriceChannel.RETAIL})
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(
            [row['market_id'] for row in filtered.json()['prices']], [self.other_market.pk],
        )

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

    def test_history_keeps_one_pack_size(self):
        url = self.ingredient_url('ingredient-price-history')
        variant = {'variant_id': self.variant.pk}
        # 부산시장의 12-10 값은 10kg 포장이라 kg 포장인 12-11 값과 섞지 않는다.
        response = self.client.get(url, variant | {
            'market_id': self.other_market.pk, 'channel': PriceChannel.RETAIL,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['series'], [{
            'survey_date': self.latest_date.isoformat(), 'price_per_kg': '900.00',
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
            (prices, variant | {'channel': 'wholesale'}, 'channel'),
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

    def test_trends_are_computed_from_comparable_market_prices(self):
        url = self.ingredient_url('ingredient-trends')
        variant = {'variant_id': self.variant.pk}
        # 12-11 비교 가능한 시세는 1250·900원(평균 1075), 12-10은 1000원
        latest = self.client.get(url, variant)
        self.assertEqual(latest.status_code, 200)
        self.assertEqual(latest.json(), {
            'survey_date': self.latest_date.isoformat(), 'avg_price_per_kg': '1075.00',
            'change_1d_pct': '7.50', 'change_1w_pct': None, 'change_1m_pct': None,
        })
        # 비교할 과거 조사일이 없으면 등락률은 비워 둔다.
        old = self.client.get(url, variant | {'date': self.old_date})
        self.assertEqual(old.status_code, 200)
        self.assertEqual(old.json(), {
            'survey_date': self.old_date.isoformat(), 'avg_price_per_kg': '800.00',
            'change_1d_pct': None, 'change_1w_pct': None, 'change_1m_pct': None,
        })

    def test_trend_weekly_change_uses_observation_seven_to_ten_days_earlier(self):
        variant = Variant.objects.create(
            ingredient=self.ingredient, variety_code='08', variety_name='대서',
            grade_code='04', grade_name='상품',
        )
        self.create_price(self.market, date(2026, 12, 4), 1000, variant=variant)
        self.create_price(self.market, date(2026, 12, 11), 1200, variant=variant)

        response = self.client.get(
            self.ingredient_url('ingredient-trends'), {'variant_id': variant.pk},
        )

        self.assertEqual(response.json()['change_1w_pct'], '20.00')
        self.assertIsNone(response.json()['change_1d_pct'])

    def test_trend_only_ingredient_keeps_its_actual_trend_date(self):
        response = self.client.get(
            self.ingredient_url('ingredient-trends', self.trend_only_ingredient),
            {'variant_id': self.other_variant.pk},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['survey_date'], self.old_date.isoformat())

    def test_trends_use_only_prices_of_the_same_sale_unit(self):
        url = self.ingredient_url('ingredient-trends')
        params = {'variant_id': self.variant.pk, 'date': self.latest_date}
        # 같은 날 kg 단위 시세는 1250·900원이고 g 단위 시세는 평균에 섞지 않는다.
        response = self.client.get(url, params | {'channel': PriceChannel.RETAIL})
        self.assertEqual(response.json()['avg_price_per_kg'], '1075.00')

    def test_summary_returns_one_latest_market_price_per_price_bearing_ingredient(self):
        response = self.client.get(reverse('ingredients:price-summary'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [{
            'ingredient_id': self.ingredient.pk, 'ingredient_name': '감자',
            'variant_id': self.variant.pk, 'market_name': '서울시장',
            'survey_date': self.latest_date.isoformat(), 'price_per_kg': '1250.00',
            # 같은 지역(서울)에는 이 시장 하나뿐이라 자기 자신이 최저가다. 다른 지역·단위 시세는 섞이지 않는다.
            'lowest_price_per_kg': '1250.00', 'lowest_market_name': '서울시장', 'market_count': 1,
        }])

    def test_summary_reports_the_lowest_price_among_markets_of_the_same_day_and_region(self):
        cheaper = Market.objects.create(
            name='서울싼시장', market_code='004', region_code='1101', region_name='서울',
        )
        self.create_price(cheaper, self.latest_date, 980)
        # 다른 날짜의 더 싼 가격은 비교 대상이 아니다.
        self.create_price(cheaper, self.previous_date, 500)

        row = self.client.get(reverse('ingredients:price-summary')).json()[0]
        # 대표 시세는 그대로 한 시장의 값이다.
        self.assertEqual((row['market_name'], row['price_per_kg']), ('서울시장', '1250.00'))
        self.assertEqual(row['lowest_price_per_kg'], '980.00')
        self.assertEqual(row['lowest_market_name'], '서울싼시장')
        self.assertEqual(row['market_count'], 2)


def api_row(market_code, unit='kg', kg_price='1000', variety_code='01', date='20261211'):
    # 공공데이터 일별 가격 API 응답 한 행
    return {
        'ctgry_cd': '100', 'ctgry_nm': '식량작물', 'item_cd': '152', 'item_nm': '감자',
        'vrty_cd': variety_code, 'vrty_nm': '수미', 'grd_cd': '04', 'grd_nm': '상품',
        'mrkt_cd': market_code, 'mrkt_nm': market_code, 'sgg_cd': '1101', 'sgg_nm': '서울',
        'se_cd': '01', 'exmn_ymd': date, 'unit': unit, 'unit_sz': '1',
        'exmn_dd_prc': '1000', 'exmn_dd_cnvs_prc': kg_price,
    }


class TargetImportTests(TestCase):
    def test_import_keeps_only_target_markets_and_units_with_kg_price(self):
        from ingredients.services.importer import import_market_prices
        from ingredients.services.targets import SEOUL_RETAIL_MARKET_CODES, TARGET_UNITS

        target = SEOUL_RETAIL_MARKET_CODES[0]
        rows = [
            api_row(target),
            api_row('9999999'),
            api_row(target, unit='개', variety_code='02'),
            api_row(target, kg_price='-', variety_code='03'),
        ]

        stats = import_market_prices(
            rows, market_codes=SEOUL_RETAIL_MARKET_CODES, units=TARGET_UNITS
        )

        self.assertEqual((stats['created'], stats['skipped']), (1, 3))
        self.assertEqual(MarketPrice.objects.count(), 1)

    def test_import_without_filters_keeps_previous_behavior(self):
        from ingredients.services.importer import import_market_prices

        stats = import_market_prices([api_row('9999999', unit='개')])

        self.assertEqual(stats['created'], 1)


class CoverageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        from ingredients.services.targets import SEOUL_RETAIL_MARKET_CODES

        cls.codes = SEOUL_RETAIL_MARKET_CODES
        ingredient = Ingredient.objects.create(
            name='감자', category_name='식량작물', category_code='100', item_code='152',
        )
        cls.common = Variant.objects.create(
            ingredient=ingredient, variety_code='01', variety_name='수미',
            grade_code='04', grade_name='상품',
        )
        cls.partial = Variant.objects.create(
            ingredient=ingredient, variety_code='02', variety_name='대지',
            grade_code='04', grade_name='상품',
        )
        cls.markets = [
            Market.objects.create(
                market_code=code, name=code, region_code='1101', region_name='서울',
            )
            for code in cls.codes
        ]
        for market in cls.markets:
            cls.add_price(market, cls.common)
        for market in cls.markets[:4]:
            cls.add_price(market, cls.partial)

    @classmethod
    def add_price(cls, market, variant):
        MarketPrice.objects.create(
            market=market, variant=variant, survey_date=date(2026, 12, 11),
            channel=PriceChannel.RETAIL, unit='kg', unit_size=1,
            original_price=1000, price_per_kg=1000,
        )

    def test_report_counts_only_variants_sold_by_all_markets(self):
        from ingredients.services.coverage import coverage_report

        report = coverage_report(self.codes)

        self.assertEqual(report['common_variants'], 1)
        self.assertEqual(set(report['rows_by_market'].values()), {1})
        self.assertEqual(len(report['rows_by_market']), 5)

    def test_prune_removes_prices_missing_from_some_markets(self):
        from ingredients.services.coverage import prune_to_common

        self.assertEqual(prune_to_common(self.codes), 4)
        self.assertEqual(MarketPrice.objects.count(), 5)
        self.assertFalse(MarketPrice.objects.filter(variant=self.partial).exists())


class ComparableIngredientTests(APITestCase):
    """?comparable=true 는 서울 소매에서 같은 날 2곳 이상이 파는 품종만 남긴다."""

    @classmethod
    def setUpTestData(cls):
        cls.potato = Ingredient.objects.create(
            name='감자', category_name='식량작물', category_code='100', item_code='152',
        )
        cls.banana = Ingredient.objects.create(
            name='바나나', category_name='과일', category_code='400', item_code='411',
        )
        cls.high = Variant.objects.create(
            ingredient=cls.potato, variety_code='01', variety_name='수미', grade_code='04', grade_name='상품',
        )
        cls.mid = Variant.objects.create(
            ingredient=cls.potato, variety_code='01', variety_name='수미', grade_code='05', grade_name='중품',
        )
        cls.import_high = Variant.objects.create(
            ingredient=cls.banana, variety_code='99', variety_name='수입', grade_code='04', grade_name='상품',
        )
        markets = [
            Market.objects.create(
                name=f'시장{i}', market_code=f'00{i}', region_code='1101', region_name='서울',
            )
            for i in range(3)
        ]
        cls.busan = Market.objects.create(
            name='부산시장', market_code='900', region_code='2100', region_name='부산',
        )
        day = date(2026, 12, 14)

        def price(market, variant, survey_date=day, **overrides):
            MarketPrice.objects.create(**({
                'market': market, 'variant': variant, 'survey_date': survey_date,
                'channel': PriceChannel.RETAIL, 'unit': 'kg', 'unit_size': 1,
                'original_price': 3000, 'price_per_kg': 3000,
            } | overrides))

        # 상품: 같은 날 두 곳이 판다. 중품: 한 곳만 판다. 수입: 다른 날짜에 한 곳씩, 부산에서만 같은 날.
        price(markets[0], cls.high)
        price(markets[1], cls.high)
        price(markets[0], cls.mid)
        price(markets[0], cls.import_high, date(2026, 12, 13))
        price(markets[1], cls.import_high, date(2026, 12, 14))
        price(cls.busan, cls.import_high, date(2026, 12, 14))
        price(markets[2], cls.import_high, date(2026, 12, 12), price_per_kg=None, unit='개')

    def test_list_is_unchanged_without_the_option(self):
        response = self.client.get(reverse('ingredients:ingredient-list'))
        self.assertEqual({i['name'] for i in response.json()}, {'감자', '바나나'})

    def test_list_keeps_only_ingredients_that_can_be_compared(self):
        url = reverse('ingredients:ingredient-list')
        for value in ('true', '1'):
            response = self.client.get(url, {'comparable': value})
            self.assertEqual(response.json(), [{'id': self.potato.pk, 'name': '감자'}])

    def test_detail_keeps_only_variants_that_can_be_compared(self):
        url = reverse('ingredients:ingredient-detail', args=[self.potato.pk])
        self.assertEqual(len(self.client.get(url).json()['variants']), 2)
        variants = self.client.get(url, {'comparable': 'true'}).json()['variants']
        self.assertEqual([v['id'] for v in variants], [self.high.pk])

    def test_detail_of_an_ingredient_with_nothing_comparable_has_no_variants(self):
        url = reverse('ingredients:ingredient-detail', args=[self.banana.pk])
        self.assertEqual(self.client.get(url, {'comparable': 'true'}).json()['variants'], [])
