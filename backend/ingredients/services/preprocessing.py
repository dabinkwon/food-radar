from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


# 도소매 구분코드 매핑
CHANNEL_MAP = {
    '01': 'retail',
    '02': 'wholesale',
}


# API 응답에서 실제 데이터 목록 추출
def extract_items(data):
    if not isinstance(data, dict):
        raise ValueError('API 응답이 없습니다.')

    response = data.get('response', {})
    header = response.get('header', {})

    # API 응답 성공 여부 확인
    if str(header.get('resultCode')) != '0':
        raise ValueError('API 데이터 조회 실패')

    body = response.get('body', {})
    items = body.get('items')

    # 정상 응답이지만 데이터가 없는 경우
    if items in (None, '', []):
        return []

    if not isinstance(items, dict):
        raise ValueError('알 수 없는 items 응답 구조')

    rows = items.get('item', [])

    # 데이터가 한 건인 경우 리스트로 변환
    if isinstance(rows, dict):
        return [rows]

    if isinstance(rows, list):
        return rows

    if rows in (None, ''):
        return []

    raise ValueError('알 수 없는 item 응답 구조')


# API에서 제공하는 전체 데이터 건수
def extract_total_count(data):
    # 응답 성공 여부 검증
    extract_items(data)

    body = data['response']['body']

    return int(body.get('totalCount', 0))


# 문자열을 날짜 객체로 변환
def parse_date(value):
    return datetime.strptime(
        str(value),
        '%Y%m%d'
    ).date()


# 문자열을 Decimal 자료형으로 변환
def parse_decimal(value):
    if value is None:
        return None

    value = str(value).strip()

    # 결측값 처리
    if value in ('', '-', 'None', 'null'):
        return None

    # 숫자에 포함된 쉼표 제거
    value = value.replace(',', '')

    try:
        result = Decimal(value)

        if not result.is_finite():
            return None

        return result

    except InvalidOperation:
        return None


# 등락률을 소수점 둘째 자리까지 변환
def parse_rate(value):
    result = parse_decimal(value)

    if result is None:
        return None

    return result.quantize(
        Decimal('0.01'),
        rounding=ROUND_HALF_UP
    )


# 품목 및 품종·등급 정보 변환
def normalize_ingredient(row):
    return {
        'category_code': row['ctgry_cd'],
        'category_name': row['ctgry_nm'],
        'item_code': row['item_cd'],
        'name': row['item_nm'],
    }


def normalize_variant(row):
    return {
        'variety_code': row['vrty_cd'],
        'variety_name': row['vrty_nm'],
        'grade_code': row['grd_cd'],
        'grade_name': row['grd_nm'],
    }


# 시장 및 지역 정보 변환
def normalize_market(row):
    return {
        'market_code': row['mrkt_cd'],
        'name': row['mrkt_nm'],
        'region_code': row['sgg_cd'],
        'region_name': row['sgg_nm'],
    }


# 일별 도소매 가격 데이터 변환
def normalize_market_price(row):
    channel = CHANNEL_MAP.get(row['se_cd'])

    original_price = parse_decimal(
        row.get('exmn_dd_prc')
    )

    price_per_kg = parse_decimal(
        row.get('exmn_dd_cnvs_prc')
    )

    # 지원하지 않는 도소매 구분 제외
    if channel is None:
        return None

    # 유효하지 않은 원본 가격 제외
    if original_price is None or original_price <= 0:
        return None

    # 유효하지 않은 kg 환산 가격은 결측 처리
    if price_per_kg is not None and price_per_kg <= 0:
        price_per_kg = None

    return {
        'ingredient': normalize_ingredient(row),

        'variant': normalize_variant(row),

        'market': normalize_market(row),

        'price': {
            'survey_date': parse_date(row['exmn_ymd']),
            'channel': channel,
            'unit': row['unit'],
            'unit_size': parse_decimal(
                row.get('unit_sz')
            ),
            'original_price': original_price,
            'price_per_kg': price_per_kg,
        },
    }


# 평균 가격 및 등락률 데이터 변환
def normalize_price_trend(row):
    channel = CHANNEL_MAP.get(row['se_cd'])

    average_price = parse_decimal(
        row.get('exmn_dd_avg_prc')
    )

    avg_price_per_kg = parse_decimal(
        row.get('exmn_dd_cnvs_avg_prc')
    )

    # 지원하지 않는 도소매 구분 제외
    if channel is None:
        return None

    # 유효하지 않은 평균 가격 제외
    if average_price is None or average_price <= 0:
        return None

    # 유효하지 않은 kg 환산 가격은 결측 처리
    if avg_price_per_kg is not None and avg_price_per_kg <= 0:
        avg_price_per_kg = None

    return {
        'ingredient': normalize_ingredient(row),

        'variant': normalize_variant(row),

        'trend': {
            'survey_date': parse_date(row['exmn_ymd']),
            'channel': channel,
            'unit': row['unit'],
            'unit_size': parse_decimal(
                row.get('unit_sz')
            ),
            'average_price': average_price,
            'avg_price_per_kg': avg_price_per_kg,

            'change_1d_pct': parse_rate(
                row.get('dd1_bfr_cmpr_rafrt')
            ),
            'change_1w_pct': parse_rate(
                row.get('ww1_bfr_cmpr_rafrt')
            ),
            'change_1m_pct': parse_rate(
                row.get('mm1_bfr_cmpr_rafrt')
            ),
            'change_1y_pct': parse_rate(
                row.get('yy1_bfr_cmpr_rafrt')
            ),
        },
    }