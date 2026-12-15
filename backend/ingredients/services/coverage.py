from collections import defaultdict

from ingredients.models import MarketPrice, PriceChannel

from .targets import SEOUL_RETAIL_MARKET_CODES, TARGET_UNITS


# 대상 시장 전체에 시세가 있는 (품종, 조사일) 조합만 비교 가능한 데이터로 본다.
def target_prices(market_codes=SEOUL_RETAIL_MARKET_CODES):
    return MarketPrice.objects.filter(
        channel=PriceChannel.RETAIL,
        market__market_code__in=market_codes,
        unit__in=TARGET_UNITS,
        price_per_kg__isnull=False,
    )


def common_keys(market_codes=SEOUL_RETAIL_MARKET_CODES):
    markets_by_key = defaultdict(set)

    for variant_id, survey_date, market_id in target_prices(
        market_codes
    ).values_list('variant_id', 'survey_date', 'market_id'):
        markets_by_key[(variant_id, survey_date)].add(market_id)

    return {
        key
        for key, market_ids in markets_by_key.items()
        if len(market_ids) == len(market_codes)
    }


# 시장별 건수, 공통 품종 수, 공통 조사일을 집계
def coverage_report(market_codes=SEOUL_RETAIL_MARKET_CODES):
    keys = common_keys(market_codes)
    rows_by_market = defaultdict(int)

    for variant_id, survey_date, name in target_prices(
        market_codes
    ).values_list('variant_id', 'survey_date', 'market__name'):
        if (variant_id, survey_date) in keys:
            rows_by_market[name] += 1

    return {
        'rows_by_market': dict(rows_by_market),
        'common_pairs': len(keys),
        'common_variants': len({variant_id for variant_id, _ in keys}),
        'dates': sorted({survey_date for _, survey_date in keys}),
    }


# 5곳 모두에 없는 소매 시세를 삭제하고 삭제 건수를 반환
def prune_to_common(market_codes=SEOUL_RETAIL_MARKET_CODES):
    keys = common_keys(market_codes)
    removable = [
        price_id
        for price_id, variant_id, survey_date in target_prices(
            market_codes
        ).values_list('id', 'variant_id', 'survey_date')
        if (variant_id, survey_date) not in keys
    ]

    deleted, _ = MarketPrice.objects.filter(id__in=removable).delete()

    return deleted
