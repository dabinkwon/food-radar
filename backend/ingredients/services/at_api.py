import requests
from django.conf import settings


# 공공데이터 API 호출 주소
DAILY_PRICE_URL = 'https://apis.data.go.kr/B552845/perDay/price'
PRICE_FLUCTUATION_URL = 'https://apis.data.go.kr/B552845/risesAndFalls/info'


# 공통 API 요청 함수
def request_api(url, params):
    try:
        response = requests.get(
            url,
            params=params,
            timeout=30
        )
    except requests.RequestException:
        print('API 연결 실패')
        return None

    print('HTTP 상태 코드:', response.status_code)

    # 요청 실패 시 인증키를 가리고 오류 출력
    if not response.ok:
        error_message = response.text.replace(
            str(params['serviceKey']),
            '[API KEY HIDDEN]'
        )

        print('API 오류 응답:', error_message)
        return None

    # JSON 응답 반환
    try:
        return response.json()
    except ValueError:
        print('JSON 응답 변환 실패')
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