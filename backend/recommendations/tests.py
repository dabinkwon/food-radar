from datetime import date

from django.test import TestCase
from django.urls import reverse

from ingredients.models import Ingredient, Market, MarketPrice, PriceChannel, Variant


class RecommendationSetupMixin:
    url = '/api/v1/recommendations/'

    @classmethod
    def make_variant(cls, name, variety='기본'):
        ingredient, _ = Ingredient.objects.get_or_create(
            name=name, defaults={'category_code': '100', 'category_name': '채소', 'item_code': name},
        )
        return Variant.objects.create(
            ingredient=ingredient, variety_code=variety, variety_name=variety,
            grade_code='04', grade_name='상품',
        )

    @classmethod
    def add_price(cls, market, variant, price, survey_date, **overrides):
        fields = {
            'market': market, 'variant': variant, 'survey_date': survey_date,
            'channel': PriceChannel.RETAIL, 'unit': 'kg', 'unit_size': 1,
            'original_price': price, 'price_per_kg': price,
        }
        return MarketPrice.objects.create(**(fields | overrides))

    def post(self, body):
        return self.client.post(self.url, body, content_type='application/json')


class RecommendationCalculationTests(RecommendationSetupMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.potato = cls.make_variant('감자')
        cls.onion = cls.make_variant('양파')
        cls.latest = date(2026, 12, 14)
        cls.markets = {
            name: Market.objects.create(
                name=name, market_code=name, region_code='1101', region_name='서울',
            )
            for name in ('가', '나', '다', '라', '마')
        }
        # 감자 10kg + 양파 20kg 기준 합계: 가 70,000 / 나 60,000 / 다 80,000 / 라 90,000 / 마 100,000
        prices = {'가': (3000, 2000), '나': (2000, 2000), '다': (4000, 2000), '라': (5000, 2000), '마': (6000, 2000)}
        for name, (potato, onion) in prices.items():
            cls.add_price(cls.markets[name], cls.potato, potato, cls.latest)
            cls.add_price(cls.markets[name], cls.onion, onion, cls.latest)

    def body(self, **overrides):
        body = {
            'region_code': '1101', 'budget_krw': 1_000_000,
            'items': [
                {'variant_id': self.potato.pk, 'quantity_kg': 10},
                {'variant_id': self.onion.pk, 'quantity_kg': 20},
            ],
        }
        return body | overrides

    def test_returns_three_cheapest_markets_with_ranks(self):
        response = self.post(self.body())
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['survey_date'], '2026-12-14')
        self.assertEqual(data['channel'], 'retail')
        self.assertEqual(
            [(c['rank'], c['market_name'], c['total_krw']) for c in data['candidates']],
            [(1, '나', 60000), (2, '가', 70000), (3, '다', 80000)],
        )
        self.assertEqual(data['excluded'], [])

    def test_candidate_lists_items_with_prices_and_line_totals(self):
        candidate = self.post(self.body()).json()['candidates'][0]
        self.assertEqual(candidate['subtotal_krw'], 60000)
        self.assertEqual(candidate['transport_cost_krw'], 0)
        self.assertEqual(candidate['items'][0], {
            'variant_id': self.potato.pk, 'ingredient_name': '감자', 'variety_name': '기본',
            'grade_name': '상품', 'quantity_kg': '10.000', 'price_per_kg': '2000.00',
            'line_total_krw': 20000,
        })

    def test_transport_cost_can_change_the_ranking(self):
        transport = [{'market_id': self.markets['나'].pk, 'cost_krw': 15000}]
        data = self.post(self.body(transport_costs=transport)).json()
        self.assertEqual(
            [(c['market_name'], c['total_krw']) for c in data['candidates']],
            [('가', 70000), ('나', 75000), ('다', 80000)],
        )
        self.assertEqual(data['candidates'][1]['transport_cost_krw'], 15000)
        self.assertEqual(data['candidates'][1]['subtotal_krw'], 60000)

    def test_over_budget_markets_are_excluded_with_their_total(self):
        data = self.post(self.body(budget_krw=75000)).json()
        self.assertEqual([c['market_name'] for c in data['candidates']], ['나', '가'])
        over = {e['market_name']: e for e in data['excluded']}
        self.assertEqual(set(over), {'다', '라', '마'})
        self.assertEqual(over['다']['reason'], 'over_budget')
        self.assertEqual(over['다']['total_krw'], 80000)

    def test_budget_is_optional(self):
        body = self.body()
        del body['budget_krw']
        self.assertEqual(len(self.post(body).json()['candidates']), 3)

    def test_market_without_a_price_is_excluded_with_missing_variants(self):
        MarketPrice.objects.filter(market=self.markets['나'], variant=self.onion).delete()
        data = self.post(self.body()).json()
        excluded = data['excluded']
        self.assertEqual(len(excluded), 1)
        self.assertEqual(excluded[0]['market_id'], self.markets['나'].pk)
        self.assertEqual(excluded[0]['reason'], 'missing_price')
        self.assertEqual(excluded[0]['missing_variant_ids'], [self.onion.pk])
        self.assertEqual([c['market_name'] for c in data['candidates']], ['가', '다', '라'])

    def test_market_without_any_price_is_listed_as_excluded(self):
        Market.objects.create(name='바', market_code='바', region_code='1101', region_name='서울')
        excluded = self.post(self.body()).json()['excluded']
        self.assertEqual([e['market_name'] for e in excluded], ['바'])
        self.assertEqual(excluded[0]['missing_variant_ids'], [self.potato.pk, self.onion.pk])

    def test_region_defaults_to_seoul_when_omitted(self):
        other = Market.objects.create(name='부산', market_code='부산', region_code='2100', region_name='부산')
        self.add_price(other, self.potato, 100, self.latest)
        self.add_price(other, self.onion, 100, self.latest)
        body = self.body()
        del body['region_code']
        data = self.post(body).json()
        self.assertEqual([c['market_name'] for c in data['candidates']], ['나', '가', '다'])

    def test_region_can_be_given_as_name_and_other_regions_are_ignored(self):
        other = Market.objects.create(name='부산', market_code='부산', region_code='2100', region_name='부산')
        self.add_price(other, self.potato, 100, self.latest)
        self.add_price(other, self.onion, 100, self.latest)
        data = self.post(self.body(region_code='서울')).json()
        self.assertNotIn('부산', [c['market_name'] for c in data['candidates']])
        self.assertEqual(len(data['candidates']), 3)

    def test_default_date_is_latest_day_where_two_markets_sell_everything(self):
        earlier = date(2026, 12, 11)
        for name in ('가', '나'):
            self.add_price(self.markets[name], self.potato, 1000, earlier)
            self.add_price(self.markets[name], self.onion, 1000, earlier)
        # 12-15에는 한 곳만 모든 품목을 판다.
        later = date(2026, 12, 15)
        self.add_price(self.markets['가'], self.potato, 1, later)
        self.add_price(self.markets['가'], self.onion, 1, later)
        self.assertEqual(self.post(self.body()).json()['survey_date'], '2026-12-14')

    def test_explicit_date_is_used(self):
        earlier = date(2026, 12, 11)
        self.add_price(self.markets['가'], self.potato, 1000, earlier)
        self.add_price(self.markets['가'], self.onion, 1000, earlier)
        data = self.post(self.body(survey_date='2026-12-11')).json()
        self.assertEqual(data['survey_date'], '2026-12-11')
        self.assertEqual([c['market_name'] for c in data['candidates']], ['가'])
        self.assertEqual(data['candidates'][0]['total_krw'], 30000)
        self.assertEqual(len(data['excluded']), 4)

    def test_no_comparable_date_returns_empty_candidates(self):
        MarketPrice.objects.all().delete()
        data = self.post(self.body()).json()
        self.assertIsNone(data['survey_date'])
        self.assertEqual(data['candidates'], [])
        self.assertEqual(len(data['excluded']), 5)

    def test_prices_without_kg_conversion_or_in_other_units_are_ignored(self):
        MarketPrice.objects.filter(market=self.markets['나'], variant=self.onion).update(price_per_kg=None)
        self.add_price(self.markets['나'], self.onion, 1, self.latest, unit='개', price_per_kg=1)
        excluded = self.post(self.body()).json()['excluded']
        self.assertEqual(excluded[0]['missing_variant_ids'], [self.onion.pk])

    def test_line_totals_are_rounded_to_won_and_added_up(self):
        MarketPrice.objects.filter(market=self.markets['나'], variant=self.potato).update(price_per_kg='1234.56')
        body = self.body(items=[
            {'variant_id': self.potato.pk, 'quantity_kg': '0.5'},
            {'variant_id': self.onion.pk, 'quantity_kg': '0.333'},
        ])
        candidate = self.post(body).json()['candidates'][0]
        lines = [item['line_total_krw'] for item in candidate['items']]
        self.assertEqual(lines, [617, 666])
        self.assertEqual(candidate['subtotal_krw'], sum(lines))

    def test_ties_are_ordered_by_market_id(self):
        MarketPrice.objects.filter(market=self.markets['가']).delete()
        for variant, price in ((self.potato, 2000), (self.onion, 2000)):
            self.add_price(self.markets['가'], variant, price, self.latest)
        names = [c['market_name'] for c in self.post(self.body()).json()['candidates'][:2]]
        self.assertEqual(names, ['가', '나'])

    def test_stale_token_header_does_not_block_the_public_api(self):
        response = self.client.post(
            self.url, self.body(), content_type='application/json',
            HTTP_AUTHORIZATION='Token deadbeef',
        )
        self.assertEqual(response.status_code, 200)


class RecommendationValidationTests(RecommendationSetupMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.variant = cls.make_variant('감자')
        cls.market = Market.objects.create(
            name='가', market_code='가', region_code='1101', region_name='서울',
        )

    def valid(self, **overrides):
        return {
            'region_code': '1101', 'budget_krw': 50000,
            'items': [{'variant_id': self.variant.pk, 'quantity_kg': 5}],
        } | overrides

    def test_invalid_requests_return_400_with_the_field_name(self):
        cases = (
            ({'items': []}, 'items'),
            ({'items': [{'variant_id': self.variant.pk, 'quantity_kg': 0}]}, 'items'),
            ({'items': [{'variant_id': 99999, 'quantity_kg': 1}]}, 'items'),
            ({'items': [{'variant_id': self.variant.pk, 'quantity_kg': 1}] * 2}, 'items'),
            ({'budget_krw': -1}, 'budget_krw'),
            ({'channel': 'wholesale'}, 'channel'),
            ({'survey_date': '2026-13-01'}, 'survey_date'),
            ({'survey_date': '20261201'}, 'survey_date'),
            ({'transport_costs': [{'market_id': 99999, 'cost_krw': 0}]}, 'transport_costs'),
            ({'transport_costs': [{'market_id': self.market.pk, 'cost_krw': -5}]}, 'transport_costs'),
            ({'transport_costs': [{'market_id': self.market.pk, 'cost_krw': 1}] * 2}, 'transport_costs'),
        )
        for overrides, field in cases:
            with self.subTest(overrides=overrides):
                response = self.post(self.valid(**overrides))
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json())

    def test_items_are_required(self):
        body = self.valid()
        del body['items']
        response = self.post(body)
        self.assertEqual(response.status_code, 400)
        self.assertIn('items', response.json())

    def test_too_many_items_are_rejected(self):
        items = [{'variant_id': self.variant.pk + i, 'quantity_kg': 1} for i in range(31)]
        self.assertEqual(self.post(self.valid(items=items)).status_code, 400)

    def test_only_post_is_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)


class RecommendationFixtureTests(RecommendationSetupMixin, TestCase):
    """실제 수집 데이터(서울 소매 5곳)로 설계서의 예시 시나리오를 확인한다."""

    fixtures = ['ingredients.json']

    def variant_id(self, name, variety=None):
        variants = Variant.objects.filter(ingredient__name=name)
        if variety:
            variants = variants.filter(variety_name=variety)
        return variants.first().pk

    def test_scenario_with_transport_costs_ranks_gyeongdong_first(self):
        gyeongdong = Market.objects.get(name='경동').pk
        b_market = Market.objects.get(name='B-유통').pk
        response = self.post({
            'region_code': '1101', 'budget_krw': 105000,
            'items': [
                {'variant_id': self.variant_id('감자', '수미(노지)'), 'quantity_kg': 10},
                {'variant_id': self.variant_id('양파'), 'quantity_kg': 20},
                {'variant_id': self.variant_id('파', '대파'), 'quantity_kg': 5},
            ],
            'transport_costs': [
                {'market_id': gyeongdong, 'cost_krw': 3000},
                {'market_id': b_market, 'cost_krw': 15000},
            ],
        })
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['survey_date'], '2026-12-14')
        self.assertEqual(
            [(c['market_name'], c['total_krw']) for c in data['candidates']],
            [('경동', 101150), ('I-유통', 103450), ('B-유통', 104250)],
        )
        self.assertEqual(
            {e['market_name']: e['reason'] for e in data['excluded']},
            {'C-유통': 'over_budget', 'E-유통': 'over_budget'},
        )

    def test_recommended_markets_come_from_the_markets_endpoint(self):
        listed = {m['id'] for m in self.client.get(reverse('ingredients:market-list')).json()}
        data = self.post({
            'region_code': '1101',
            'items': [{'variant_id': self.variant_id('감자', '수미(노지)'), 'quantity_kg': 1}],
        }).json()
        self.assertEqual(len(data['candidates']), 3)
        self.assertTrue({c['market_id'] for c in data['candidates']} <= listed)
