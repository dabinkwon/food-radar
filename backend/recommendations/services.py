from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Q

from ingredients.models import Market, MarketPrice, Variant

MAX_CANDIDATES = 3
KG_UNITS = ('kg', 'g')

REASON_MISSING_PRICE = 'missing_price'
REASON_OVER_BUDGET = 'over_budget'


def to_won(value):
    return int(Decimal(value).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def format_decimal(value, places='0.01'):
    return format(Decimal(value).quantize(Decimal(places)), 'f')


def region_markets(region):
    # 시장 목록 API와 같이 지역 코드나 지역 이름으로 찾는다.
    return list(
        Market.objects.filter(Q(region_code=region) | Q(region_name=region)).order_by('pk')
    )


def collect_prices(markets, variant_ids, channel, survey_date=None):
    """{조사일: {시장 id: {품종 id: kg당 가격}}}. kg 환산가가 있는 kg·g 단위 시세만 쓴다."""
    prices = MarketPrice.objects.filter(
        market__in=markets, variant_id__in=variant_ids, channel=channel,
        unit__in=KG_UNITS, price_per_kg__isnull=False, price_per_kg__gt=0,
    )
    if survey_date is not None:
        prices = prices.filter(survey_date=survey_date)

    by_date = defaultdict(lambda: defaultdict(dict))
    # 같은 품종에 단위가 둘이면 kg 단위를 우선한다.
    for price in prices.order_by('unit', 'pk').values(
        'survey_date', 'market_id', 'variant_id', 'price_per_kg'
    ):
        by_date[price['survey_date']][price['market_id']].setdefault(
            price['variant_id'], price['price_per_kg']
        )
    return by_date


def latest_common_date(by_date, variant_ids):
    """선택한 품목을 모두 파는 시장이 2곳 이상인 가장 최근 조사일. 없으면 None."""
    usable = [
        survey_date for survey_date, markets in by_date.items()
        if sum(all(v in prices for v in variant_ids) for prices in markets.values()) >= 2
    ]
    return max(usable) if usable else None


def build_items(variants, quantities, prices):
    items = []
    for variant_id, quantity in quantities.items():
        variant = variants[variant_id]
        price = prices[variant_id]
        items.append({
            'variant_id': variant_id,
            'ingredient_name': variant.ingredient.name,
            'variety_name': variant.variety_name,
            'grade_name': variant.grade_name,
            'quantity_kg': format_decimal(quantity, '0.001'),
            'price_per_kg': format_decimal(price),
            'line_total_krw': to_won(price * quantity),
        })
    return items


def recommend(data):
    """검증된 요청 데이터로 추천 후보와 제외 시장을 계산한다."""
    channel = data['channel']
    budget = data.get('budget_krw')
    quantities = {item['variant_id']: item['quantity_kg'] for item in data['items']}
    variant_ids = list(quantities)
    transport = {t['market_id']: t['cost_krw'] for t in data.get('transport_costs', [])}

    markets = region_markets(data['region_code'])
    variants = {
        v.pk: v for v in Variant.objects.filter(pk__in=variant_ids).select_related('ingredient')
    }

    by_date = collect_prices(markets, variant_ids, channel, data.get('survey_date'))
    survey_date = data.get('survey_date') or latest_common_date(by_date, variant_ids)
    prices_by_market = by_date.get(survey_date, {})

    candidates, excluded = [], []
    for market in markets:
        prices = prices_by_market.get(market.pk, {})
        missing = [v for v in variant_ids if v not in prices]
        if missing:
            excluded.append({
                'market_id': market.pk, 'market_name': market.name,
                'reason': REASON_MISSING_PRICE, 'missing_variant_ids': missing,
            })
            continue

        items = build_items(variants, quantities, prices)
        subtotal = sum(item['line_total_krw'] for item in items)
        transport_cost = transport.get(market.pk, 0)
        total = subtotal + transport_cost

        if budget is not None and total > budget:
            excluded.append({
                'market_id': market.pk, 'market_name': market.name,
                'reason': REASON_OVER_BUDGET, 'missing_variant_ids': [], 'total_krw': total,
            })
            continue

        candidates.append({
            'market_id': market.pk, 'market_name': market.name,
            'subtotal_krw': subtotal, 'transport_cost_krw': transport_cost,
            'total_krw': total, 'items': items,
        })

    candidates.sort(key=lambda c: (c['total_krw'], c['market_id']))
    ranked = [
        {'rank': rank, **candidate}
        for rank, candidate in enumerate(candidates[:MAX_CANDIDATES], start=1)
    ]

    return {
        'survey_date': survey_date.isoformat() if survey_date else None,
        'channel': channel,
        'candidates': ranked,
        'excluded': excluded,
    }
