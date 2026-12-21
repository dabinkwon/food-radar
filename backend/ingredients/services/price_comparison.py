from collections import defaultdict

from ingredients.models import MarketPrice


def comparison_stats(rows):
    """대표 시세 행마다 같은 날·같은 지역·같은 판매 단위의 시장별 가격을 비교한 값을 돌려준다.

    {행 pk: (최저 kg당 가격, 최저가 시장 이름, 비교한 시장 수)}
    대표 시세는 한 시장의 가격이라, 목록에서 "가장 싼 곳이 얼마인가"를 보여 주려면 이 값이 필요하다.
    """
    if not rows:
        return {}

    candidates = (
        MarketPrice.objects.filter(
            variant_id__in={r.variant_id for r in rows},
            survey_date__in={r.survey_date for r in rows},
            price_per_kg__isnull=False, price_per_kg__gt=0,
        )
        .select_related('market')
    )
    groups = defaultdict(list)
    for price in candidates:
        key = (price.variant_id, price.survey_date, price.channel, price.unit, price.unit_size, price.market.region_code)
        groups[key].append(price)

    stats = {}
    for row in rows:
        key = (row.variant_id, row.survey_date, row.channel, row.unit, row.unit_size, row.market.region_code)
        group = groups.get(key)
        if not group:
            continue
        lowest = min(group, key=lambda p: (p.price_per_kg, p.pk))
        stats[row.pk] = (lowest.price_per_kg, lowest.market.name, len({p.market_id for p in group}))
    return stats
