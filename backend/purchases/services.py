from decimal import Decimal

from django.db import transaction
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError

from ingredients.models import Market, Variant
from recommendations.services import collect_prices, to_won

from .models import PurchasePlan, PurchasePlanItem


class PriceMismatch(APIException):
    """클라이언트가 보낸 예상 총액이 서버가 다시 계산한 값과 다를 때 (409)."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = '시세가 바뀌어 예상 비용이 달라졌습니다. 추천을 다시 확인해 주세요.'
    default_code = 'price_mismatch'


def calculate_lines(market, survey_date, channel, items):
    """저장 시점의 DB 시세로 품목별 단가와 금액을 계산한다. 가격이 없으면 400."""
    variant_ids = [item['variant_id'] for item in items]
    prices = collect_prices([market], variant_ids, channel, survey_date)
    prices = prices.get(survey_date, {}).get(market.pk, {})

    missing = [v for v in variant_ids if v not in prices]
    if missing:
        raise ValidationError({
            'items': [f'{survey_date} {market.name}에 가격이 없는 품종입니다: {missing}'],
        })

    lines = []
    for item in items:
        price = prices[item['variant_id']]
        quantity = Decimal(item['quantity_kg'])
        lines.append({
            'variant_id': item['variant_id'],
            'quantity_kg': quantity,
            'price_per_kg': price,
            'line_total_krw': to_won(price * quantity),
        })
    return lines


@transaction.atomic
def create_plan(user, data):
    market = Market.objects.get(pk=data['market_id'])
    lines = calculate_lines(market, data['survey_date'], data['channel'], data['items'])

    subtotal = sum(line['line_total_krw'] for line in lines)
    transport = data['transport_cost_krw']
    total = subtotal + transport

    sent_total = data.get('estimated_total_krw')
    if sent_total is not None and sent_total != total:
        error = PriceMismatch()
        error.detail = {'detail': error.detail, 'estimated_total_krw': total}
        raise error

    plan = PurchasePlan.objects.create(
        user=user, market=market, survey_date=data['survey_date'], channel=data['channel'],
        budget_krw=data.get('budget_krw'),
        estimated_subtotal_krw=subtotal, estimated_transport_krw=transport,
        estimated_total_krw=total,
    )
    PurchasePlanItem.objects.bulk_create(
        PurchasePlanItem(plan=plan, **line) for line in lines
    )
    return plan


@transaction.atomic
def complete_plan(plan_id, user, data):
    """본인 계획을 완료 처리한다. 이미 완료된 계획은 바꿀 수 없다."""
    plan = PurchasePlan.objects.select_for_update().get(pk=plan_id, user=user)
    if plan.status == PurchasePlan.Status.COMPLETED:
        raise ValidationError({'detail': '이미 완료된 계획은 수정할 수 없습니다.'})

    plan.status = PurchasePlan.Status.COMPLETED
    plan.purchased_at = data['purchased_at']
    plan.actual_total_krw = data['actual_total_krw']
    plan.save(update_fields=['status', 'purchased_at', 'actual_total_krw'])
    return plan
