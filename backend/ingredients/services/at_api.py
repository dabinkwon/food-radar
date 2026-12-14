import requests
import time
from django.conf import settings


# 공공데이터 API 호출 주소
DAILY_PRICE_URL = 'https://apis.data.go.kr/B552845/perDay/price'
PRICE_FLUCTUATION_URL = 'https://apis.data.go.kr/B552845/risesAndFalls/info'


# API 요청 및 연결 실패 시 재시도
def request_api(url, params):
    max_retries = 3

    for attempt in range(1, max_retries + 1):
        try:
            response = requests.get(
                url,
                params=params,
                timeout=60,
            )

        except requests.RequestException as e:
            print(
                f'API 연결 실패 ({attempt}/{max_retries}): '
                f'{type(e).__name__}'
            )

        else:
            print('HTTP 상태 코드:', response.status_code)

            # 일시적인 서버 오류 및 요청 제한
            if response.status_code in (429, 500, 502, 503, 504):
                print('API 서버 오류 또는 요청 제한')

            elif not response.ok:
                print('API 요청 실패')
                return None

            else:
                try:
                    return response.json()

                except ValueError:
                    print('JSON 응답 변환 실패')

        # 실패 시 재시도
        if attempt < max_retries:
            delay = attempt * 3
            print(f'{delay}초 후 재시도합니다.')
            time.sleep(delay)

    print('API 최대 요청 횟수 초과')
    return None


# 일별 도소매 가격정보 조회
def get_daily_prices(
    start_date,
    end_date,
    category_code,
    item_code,
    page=1,
    num_rows=1000,
    channel_code=None
):
    params = {
        'serviceKey': settings.AT_DAILY_PRICE_API_KEY,
        'pageNo': page,
        'numOfRows': num_rows,
        'cond[exmn_ymd::GTE]': start_date,
        'cond[exmn_ymd::LTE]': end_date,
        'cond[ctgry_cd::EQ]': category_code,
        'cond[item_cd::EQ]': item_code,
        'returnType': 'JSON',
    }

    # 도소매 구분 조건 추가
    if channel_code is not None:
        params['cond[se_cd::EQ]'] = channel_code

    return request_api(DAILY_PRICE_URL, params)


# 가격 등락 정보 조회
def get_price_fluctuations(
    survey_date,
    page=1,
    num_rows=1000,
    channel_code=None
):
    params = {
        'serviceKey': settings.AT_PRICE_FLUCTUATION_API_KEY,
        'pageNo': page,
        'numOfRows': num_rows,
        'cond[exmn_ymd::EQ]': survey_date,
        'returnType': 'JSON',
    }

    # 도소매 구분 조건 추가
    if channel_code is not None:
        params['cond[se_cd::EQ]'] = channel_code

    return request_api(PRICE_FLUCTUATION_URL, params)