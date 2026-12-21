from django.db.models import Count

from ingredients.models import MarketPrice, PriceChannel

from .targets import SEOUL_REGION_CODE, TARGET_UNITS

# 시장 추천이 가격을 비교하려면 같은 날 시세가 있는 시장이 이만큼은 있어야 한다.
MIN_MARKETS = 2


def comparable_variant_ids(region_code=SEOUL_REGION_CODE, channel=PriceChannel.RETAIL):
    """시장 추천에서 비교할 수 있는 품종 id 집합.

    같은 조사일에 kg 환산가가 있는 시장이 MIN_MARKETS곳 이상인 날이 하루라도 있는 품종이다.
    """
    rows = (
        MarketPrice.objects.filter(
            market__region_code=region_code, channel=channel,
            unit__in=TARGET_UNITS, price_per_kg__isnull=False, price_per_kg__gt=0,
        )
        .values('variant_id', 'survey_date')
        .annotate(market_count=Count('market_id', distinct=True))
        .filter(market_count__gte=MIN_MARKETS)
        .values_list('variant_id', flat=True)
    )
    return set(rows)
