from django.db import transaction

from ingredients.models import (
    Ingredient,
    Variant,
    Market,
    MarketPrice,
    PriceTrend,
)

from .preprocessing import (
    normalize_market_price,
    normalize_price_trend,
)



# 식자재 품목 조회 또는 저장
def save_ingredient(data):
    ingredient, created = Ingredient.objects.update_or_create(
        category_code=data['category_code'],
        item_code=data['item_code'],
        defaults={
            'category_name': data['category_name'],
            'name': data['name'],
        }
    )

    return ingredient


# 식자재 품종 및 등급 조회 또는 저장
def save_variant(ingredient, data):
    variant, created = Variant.objects.update_or_create(
        ingredient=ingredient,
        variety_code=data['variety_code'],
        grade_code=data['grade_code'],
        defaults={
            'variety_name': data['variety_name'],
            'grade_name': data['grade_name'],
        }
    )

    return variant


# 시장 정보 조회 또는 저장
def save_market(data):
    market, created = Market.objects.update_or_create(
        market_code=data['market_code'],
        defaults={
            'name': data['name'],
            'region_code': data['region_code'],
            'region_name': data['region_name'],
        }
    )

    return market


# 시장별 가격 데이터 저장
@transaction.atomic
def save_market_price(data):
    # 관련 모델 저장
    ingredient = save_ingredient(data['ingredient'])

    variant = save_variant(
        ingredient,
        data['variant']
    )

    market = save_market(data['market'])

    price = data['price']

    # 가격 데이터의 고유 조건
    lookup = {
        'market': market,
        'variant': variant,
        'survey_date': price['survey_date'],
        'channel': price['channel'],
        'unit': price['unit'],
    }

    # 동일 조건에 다른 판매 단위가 있는지 확인
    existing = MarketPrice.objects.filter(**lookup).first()

    if existing and existing.unit_size != price['unit_size']:
        raise ValueError('시장 가격 판매 단위 충돌')

    # 시장별 가격 저장 또는 갱신
    market_price, created = MarketPrice.objects.update_or_create(
        **lookup,
        defaults={
            'unit_size': price['unit_size'],
            'original_price': price['original_price'],
            'price_per_kg': price['price_per_kg'],
        }
    )

    return created


# 가격 등락 데이터 저장
@transaction.atomic
def save_price_trend(data):
    ingredient = save_ingredient(data['ingredient'])

    variant = save_variant(
        ingredient,
        data['variant']
    )

    trend = data['trend']

    lookup = {
        'variant': variant,
        'survey_date': trend['survey_date'],
        'channel': trend['channel'],
        'unit': trend['unit'],
    }

    # 판매 단위 충돌 검사
    existing = PriceTrend.objects.filter(**lookup).first()

    if existing and existing.unit_size != trend['unit_size']:
        raise ValueError('가격 등락 판매 단위 충돌')

    price_trend, created = PriceTrend.objects.update_or_create(
        **lookup,
        defaults={
            'unit_size': trend['unit_size'],
            'average_price': trend['average_price'],
            'avg_price_per_kg': trend['avg_price_per_kg'],
            'change_1d_pct': trend['change_1d_pct'],
            'change_1w_pct': trend['change_1w_pct'],
            'change_1m_pct': trend['change_1m_pct'],
            'change_1y_pct': trend['change_1y_pct'],
        }
    )

    return created


# 수집 대상이 아닌 API 행인지 확인
def is_excluded(item, market_codes=None, units=None):
    if market_codes is not None and item.get('mrkt_cd') not in market_codes:
        return True

    if units is not None and item.get('unit') not in units:
        return True

    return False


# 전체 시장 가격 데이터 적재
# market_codes, units를 주면 해당 시장·단위만 저장하고,
# kg 환산가가 없는 행도 저장하지 않는다.
@transaction.atomic
def import_market_prices(items, market_codes=None, units=None):
    stats = {
        'total': len(items),
        'created': 0,
        'updated': 0,
        'skipped': 0,
    }

    restricted = market_codes is not None or units is not None

    for item in items:
        if is_excluded(item, market_codes, units):
            stats['skipped'] += 1
            continue

        # 데이터 전처리
        data = normalize_market_price(item)

        if data is None:
            stats['skipped'] += 1
            continue

        if restricted and data['price']['price_per_kg'] is None:
            stats['skipped'] += 1
            continue

        # DB 저장
        created = save_market_price(data)

        if created:
            stats['created'] += 1
        else:
            stats['updated'] += 1

    return stats


# 전체 가격 등락 데이터 적재
@transaction.atomic
def import_price_trends(items, units=None):
    stats = {
        'total': len(items),
        'created': 0,
        'updated': 0,
        'skipped': 0,
    }

    for item in items:
        if is_excluded(item, units=units):
            stats['skipped'] += 1
            continue

        # 데이터 전처리
        data = normalize_price_trend(item)

        if data is None:
            stats['skipped'] += 1
            continue

        # DB 저장
        created = save_price_trend(data)

        if created:
            stats['created'] += 1
        else:
            stats['updated'] += 1

    return stats