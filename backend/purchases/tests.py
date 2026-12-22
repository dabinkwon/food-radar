from datetime import date, timedelta

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.authtoken.models import Token

from accounts.models import User
from ingredients.models import Ingredient, Market, MarketPrice, PriceChannel, Variant

from .models import PurchasePlan, PurchasePlanItem

BASE = '/api/v1/purchase-plans/'
SURVEY = date(2026, 12, 14)


class PurchasePlanTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('owner', password='pw123456!', nickname='주인')
        cls.other = User.objects.create_user('other', password='pw123456!', nickname='타인')
        cls.token = Token.objects.create(user=cls.user).key
        cls.other_token = Token.objects.create(user=cls.other).key

        ingredient = Ingredient.objects.create(
            name='감자', category_code='100', category_name='식량작물', item_code='152',
        )
        cls.potato = Variant.objects.create(
            ingredient=ingredient, variety_code='01', variety_name='수미', grade_code='04', grade_name='상품',
        )
        cls.onion = Variant.objects.create(
            ingredient=Ingredient.objects.create(
                name='양파', category_code='200', category_name='채소류', item_code='211',
            ),
            variety_code='01', variety_name='양파', grade_code='04', grade_name='상품',
        )
        cls.market = Market.objects.create(
            name='경동', market_code='1', region_code='1101', region_name='서울',
        )
        cls.other_market = Market.objects.create(
            name='부산시장', market_code='2', region_code='2100', region_name='부산',
        )
        cls.add_price(cls.market, cls.potato, 3500)
        cls.add_price(cls.market, cls.onion, 2450)

    @classmethod
    def add_price(cls, market, variant, price, survey_date=SURVEY):
        return MarketPrice.objects.create(
            market=market, variant=variant, survey_date=survey_date, channel=PriceChannel.RETAIL,
            unit='kg', unit_size=1, original_price=price, price_per_kg=price,
        )

    def auth(self, token=None):
        return {'HTTP_AUTHORIZATION': f'Token {token or self.token}'}

    def body(self, **overrides):
        # 감자 10kg 35,000 + 양파 20kg 49,000 = 84,000, 운송비 3,000
        return {
            'market_id': self.market.pk, 'survey_date': '2026-12-14', 'channel': 'retail',
            'budget_krw': 100000,
            'items': [
                {'variant_id': self.potato.pk, 'quantity_kg': 10},
                {'variant_id': self.onion.pk, 'quantity_kg': 20},
            ],
            'transport_cost_krw': 3000,
        } | overrides

    def create(self, token=None, **overrides):
        return self.client.post(BASE, self.body(**overrides), content_type='application/json', **self.auth(token))

    def make_plan(self, user=None, **fields):
        plan = PurchasePlan.objects.create(**({
            'user': user or self.user, 'market': self.market, 'survey_date': SURVEY,
            'channel': 'retail', 'estimated_subtotal_krw': 84000,
            'estimated_transport_krw': 3000, 'estimated_total_krw': 87000,
        } | fields))
        PurchasePlanItem.objects.create(
            plan=plan, variant=self.potato, quantity_kg=10, price_per_kg=3500, line_total_krw=35000,
        )
        return plan

    def complete(self, plan, token=None, **overrides):
        body = {'status': 'completed', 'purchased_at': '2026-12-15', 'actual_total_krw': 85400} | overrides
        return self.client.patch(
            f'{BASE}{plan.pk}/', body, content_type='application/json', **self.auth(token),
        )


class AuthenticationTests(PurchasePlanTestCase):
    def test_every_endpoint_requires_login(self):
        plan = self.make_plan()
        requests = (
            self.client.get(BASE),
            self.client.post(BASE, self.body(), content_type='application/json'),
            self.client.get(f'{BASE}{plan.pk}/'),
            self.client.patch(f'{BASE}{plan.pk}/', {}, content_type='application/json'),
            self.client.get(f'{BASE}summary/?month=2026-12'),
        )
        for response in requests:
            with self.subTest(url=response.request['PATH_INFO'], method=response.request['REQUEST_METHOD']):
                self.assertEqual(response.status_code, 401)


class CreatePlanTests(PurchasePlanTestCase):
    def test_create_recalculates_prices_on_the_server(self):
        response = self.create()
        self.assertEqual(response.status_code, 201)
        plan = PurchasePlan.objects.get(pk=response.json()['id'])
        self.assertEqual(response.json(), {'id': plan.pk, 'status': 'planned', 'estimated_total_krw': 87000})
        self.assertEqual(plan.user, self.user)
        self.assertEqual(
            (plan.estimated_subtotal_krw, plan.estimated_transport_krw, plan.estimated_total_krw),
            (84000, 3000, 87000),
        )
        self.assertEqual(plan.budget_krw, 100000)
        items = {i.variant_id: i for i in plan.items.all()}
        self.assertEqual(items[self.potato.pk].price_per_kg, 3500)
        self.assertEqual(items[self.potato.pk].line_total_krw, 35000)
        self.assertEqual(items[self.onion.pk].line_total_krw, 49000)

    def test_client_sent_prices_are_ignored(self):
        body = self.body()
        body['items'][0]['price_per_kg'] = 1
        body['items'][0]['line_total_krw'] = 1
        plan = PurchasePlan.objects.get(pk=self.create(items=body['items']).json()['id'])
        self.assertEqual(plan.items.get(variant=self.potato).price_per_kg, 3500)

    def test_matching_estimated_total_is_accepted(self):
        self.assertEqual(self.create(estimated_total_krw=87000).status_code, 201)

    def test_mismatching_estimated_total_returns_409_and_saves_nothing(self):
        response = self.create(estimated_total_krw=80000)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()['estimated_total_krw'], 87000)
        self.assertFalse(PurchasePlan.objects.exists())

    def test_missing_price_returns_400(self):
        MarketPrice.objects.filter(variant=self.onion).delete()
        response = self.create()
        self.assertEqual(response.status_code, 400)
        self.assertIn('items', response.json())
        self.assertFalse(PurchasePlan.objects.exists())

    def test_plan_for_a_date_without_prices_returns_400(self):
        self.assertEqual(self.create(survey_date='2026-12-01').status_code, 400)

    def test_invalid_input_returns_400_with_the_field_name(self):
        item = {'variant_id': self.potato.pk, 'quantity_kg': 1}
        cases = (
            ({'market_id': 99999}, 'market_id'),
            ({'items': []}, 'items'),
            ({'items': [{'variant_id': 99999, 'quantity_kg': 1}]}, 'items'),
            ({'items': [item, item]}, 'items'),
            ({'items': [{'variant_id': self.potato.pk, 'quantity_kg': 0}]}, 'items'),
            ({'transport_cost_krw': -1}, 'transport_cost_krw'),
            ({'budget_krw': -1}, 'budget_krw'),
            ({'survey_date': '20261214'}, 'survey_date'),
            ({'channel': 'wholesale'}, 'channel'),
            ({'region_code': '2100'}, 'region_code'),
        )
        for overrides, field in cases:
            with self.subTest(overrides=overrides):
                response = self.create(**overrides)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json())
        self.assertFalse(PurchasePlan.objects.exists())

    def test_region_code_or_name_of_the_market_is_accepted(self):
        for region in ('1101', '서울'):
            with self.subTest(region=region):
                self.assertEqual(self.create(region_code=region).status_code, 201)

    def test_transport_cost_and_budget_are_optional(self):
        body = self.body()
        del body['transport_cost_krw'], body['budget_krw']
        response = self.client.post(BASE, body, content_type='application/json', **self.auth())
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['estimated_total_krw'], 84000)

    def test_saved_prices_do_not_change_when_the_market_price_changes(self):
        plan_id = self.create().json()['id']
        MarketPrice.objects.filter(variant=self.potato).update(price_per_kg=9999, original_price=9999)
        detail = self.client.get(f'{BASE}{plan_id}/', **self.auth()).json()
        self.assertEqual(detail['estimated_total_krw'], 87000)
        self.assertEqual(detail['items'][0]['price_per_kg'], '3500.00')


class ReadPlanTests(PurchasePlanTestCase):
    def test_list_returns_only_my_plans_newest_first(self):
        first = self.make_plan()
        second = self.make_plan()
        self.make_plan(user=self.other)
        response = self.client.get(BASE, **self.auth())
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual([p['id'] for p in data], [second.pk, first.pk])
        self.assertEqual(data[0]['market_name'], '경동')
        self.assertEqual(data[0]['status'], 'planned')
        self.assertEqual(data[0]['estimated_total_krw'], 87000)
        self.assertIsNone(data[0]['actual_total_krw'])
        self.assertIsNone(data[0]['purchased_at'])

    def test_list_includes_item_names(self):
        self.make_plan()
        data = self.client.get(BASE, **self.auth()).json()
        self.assertEqual(data[0]['item_names'], [self.potato.ingredient.name])

    def test_detail_returns_items_with_saved_prices(self):
        plan = self.make_plan()
        data = self.client.get(f'{BASE}{plan.pk}/', **self.auth()).json()
        self.assertEqual(data['market_name'], '경동')
        self.assertEqual(data['region_name'], '서울')
        self.assertEqual(data['survey_date'], '2026-12-14')
        self.assertEqual(data['estimated_subtotal_krw'], 84000)
        self.assertEqual(data['estimated_transport_krw'], 3000)
        self.assertEqual(data['items'], [{
            'variant_id': self.potato.pk, 'ingredient_name': '감자', 'variety_name': '수미',
            'grade_name': '상품', 'quantity_kg': '10.000', 'price_per_kg': '3500.00',
            'line_total_krw': 35000,
        }])

    def test_other_users_plan_is_404_not_403(self):
        plan = self.make_plan(user=self.other)
        self.assertEqual(self.client.get(f'{BASE}{plan.pk}/', **self.auth()).status_code, 404)
        self.assertEqual(self.complete(plan).status_code, 404)
        plan.refresh_from_db()
        self.assertEqual(plan.status, 'planned')

    def test_unknown_plan_is_404(self):
        self.assertEqual(self.client.get(f'{BASE}99999/', **self.auth()).status_code, 404)

    def test_put_is_not_allowed(self):
        plan = self.make_plan()
        self.assertEqual(self.client.put(f'{BASE}{plan.pk}/', {}, content_type='application/json', **self.auth()).status_code, 405)


class DeletePlanTests(PurchasePlanTestCase):
    def delete(self, plan, token=None):
        return self.client.delete(f'{BASE}{plan.pk}/', **self.auth(token))

    def test_saved_plan_can_be_deleted_with_its_items(self):
        plan = self.make_plan()
        self.assertEqual(self.delete(plan).status_code, 204)
        self.assertFalse(PurchasePlan.objects.filter(pk=plan.pk).exists())
        self.assertFalse(PurchasePlanItem.objects.filter(plan_id=plan.pk).exists())
        self.assertEqual(self.client.get(f'{BASE}{plan.pk}/', **self.auth()).status_code, 404)

    def test_completed_plan_can_be_deleted_and_leaves_the_monthly_summary(self):
        plan = self.make_plan()
        self.assertEqual(self.complete(plan).status_code, 200)
        before = self.client.get(f'{BASE}summary/?month=2026-12', **self.auth()).json()
        self.assertEqual(before['actual_spend_krw'], 85400)
        self.assertEqual(self.delete(plan).status_code, 204)
        self.assertFalse(PurchasePlan.objects.filter(pk=plan.pk).exists())
        after = self.client.get(f'{BASE}summary/?month=2026-12', **self.auth()).json()
        self.assertEqual((after['actual_spend_krw'], after['completed_count']), (0, 0))

    def test_other_users_plan_is_404_and_stays(self):
        plan = self.make_plan()
        self.assertEqual(self.delete(plan, self.other_token).status_code, 404)
        self.assertTrue(PurchasePlan.objects.filter(pk=plan.pk).exists())

    def test_delete_requires_login(self):
        plan = self.make_plan()
        self.assertIn(self.client.delete(f'{BASE}{plan.pk}/').status_code, (401, 403))
        self.assertTrue(PurchasePlan.objects.filter(pk=plan.pk).exists())


class CompletePlanTests(PurchasePlanTestCase):
    def test_complete_records_purchase_date_and_actual_spend(self):
        plan = self.make_plan()
        response = self.complete(plan)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            'id': plan.pk, 'status': 'completed', 'purchased_at': '2026-12-15', 'actual_total_krw': 85400,
        })
        plan.refresh_from_db()
        self.assertEqual((plan.status, plan.actual_total_krw), ('completed', 85400))
        self.assertEqual(plan.estimated_total_krw, 87000)

    def test_completed_plan_cannot_be_changed_again(self):
        plan = self.make_plan()
        self.assertEqual(self.complete(plan).status_code, 200)
        response = self.complete(plan, actual_total_krw=1)
        self.assertEqual(response.status_code, 400)
        plan.refresh_from_db()
        self.assertEqual(plan.actual_total_krw, 85400)

    def test_invalid_completion_input_returns_400(self):
        plan = self.make_plan()
        tomorrow = (timezone.localdate() + timedelta(days=1)).isoformat()
        cases = (
            ({'status': 'planned'}, 'status'),
            ({'purchased_at': tomorrow}, 'purchased_at'),
            ({'purchased_at': '15-12-2026'}, 'purchased_at'),
            ({'actual_total_krw': -1}, 'actual_total_krw'),
            ({'actual_total_krw': 'abc'}, 'actual_total_krw'),
        )
        for overrides, field in cases:
            with self.subTest(overrides=overrides):
                response = self.complete(plan, **overrides)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json())
        plan.refresh_from_db()
        self.assertEqual(plan.status, 'planned')

    def test_all_completion_fields_are_required(self):
        plan = self.make_plan()
        for field in ('status', 'purchased_at', 'actual_total_krw'):
            with self.subTest(field=field):
                body = {'status': 'completed', 'purchased_at': '2026-12-15', 'actual_total_krw': 1}
                del body[field]
                response = self.client.patch(
                    f'{BASE}{plan.pk}/', body, content_type='application/json', **self.auth(),
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json())

    def test_other_fields_cannot_be_edited_through_patch(self):
        plan = self.make_plan()
        self.complete(plan, estimated_total_krw=1, market_id=self.other_market.pk)
        plan.refresh_from_db()
        self.assertEqual((plan.estimated_total_krw, plan.market_id), (87000, self.market.pk))

    def test_database_rejects_a_completed_plan_without_actual_spend(self):
        plan = self.make_plan()
        with self.assertRaises(IntegrityError), transaction.atomic():
            PurchasePlan.objects.filter(pk=plan.pk).update(status='completed')


class MonthlySummaryTests(PurchasePlanTestCase):
    def done(self, purchased_at, actual, user=None, estimated=87000):
        return self.make_plan(
            user=user, status='completed', purchased_at=purchased_at,
            actual_total_krw=actual, estimated_total_krw=estimated,
        )

    def get(self, month, token=None):
        return self.client.get(f'{BASE}summary/?month={month}', **self.auth(token))

    def test_sums_completed_plans_of_the_month_by_purchase_date(self):
        self.done(date(2026, 12, 1), 40000, estimated=42000)
        self.done(date(2026, 12, 31), 60000, estimated=58000)
        self.done(date(2026, 11, 30), 99999)
        self.done(date(2027, 12, 5), 99999)
        self.done(date(2026, 12, 10), 99999, user=self.other)
        self.make_plan()
        self.make_plan()
        data = self.get('2026-12').json()
        self.assertEqual(data['month'], '2026-12')
        self.assertEqual(data['actual_spend_krw'], 100000)
        self.assertEqual(data['completed_count'], 2)
        self.assertEqual(data['estimated_spend_krw'], 100000)
        self.assertEqual(data['pending_count'], 2)

    def test_empty_month_returns_zeroes(self):
        data = self.get('2026-01').json()
        self.assertEqual((data['actual_spend_krw'], data['completed_count']), (0, 0))

    def test_summary_is_not_mistaken_for_a_plan_id(self):
        self.assertEqual(self.get('2026-12').status_code, 200)

    def test_invalid_month_returns_400(self):
        for month in ('', '2026-13', '2026-1', '202612', 'abc', '2026-00'):
            with self.subTest(month=month):
                response = self.get(month)
                self.assertEqual(response.status_code, 400)
                self.assertIn('month', response.json())

    def test_missing_month_returns_400(self):
        self.assertEqual(self.client.get(f'{BASE}summary/', **self.auth()).status_code, 400)
