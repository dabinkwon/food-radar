# 서비스가 비교하는 수집 대상 (서울 소매 5곳)

# 수집·추천 대상 지역 (서울)
SEOUL_REGION_CODE = '1101'

# 소매 5곳: 같은 품종을 가장 많이 함께 파는 조합 (경동, C·B·E·I-유통)
SEOUL_RETAIL_MARKET_CODES = (
    '0110212',  # 경동
    '0110403',  # C-유통
    '0110406',  # B-유통
    '0110408',  # E-유통
    '0110409',  # I-유통
)

# kg로 환산할 수 있는 단위만 사용 (개·포기 등은 API가 환산가를 주지 않음)
TARGET_UNITS = ('kg', 'g')

# 시장마다 확보할 최소 시세 건수
MIN_ROWS_PER_MARKET = 100

PRESETS = {
    'seoul-retail': {
        'market_codes': SEOUL_RETAIL_MARKET_CODES,
        'units': TARGET_UNITS,
        'channel_code': '01',  # 소매만 수집
    },
}
