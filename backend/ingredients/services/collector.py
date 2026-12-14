from math import ceil

from .at_api import (
    get_daily_prices,
    get_price_fluctuations,
)

from .preprocessing import (
    extract_items,
    extract_total_count,
)



# API 전체 페이지 데이터 수집
def collect_all_pages(
    api_function,
    num_rows=1000,
    **kwargs
):
    if num_rows <= 0:
        raise ValueError('요청 건수는 1 이상이어야 합니다.')

    all_items = []

    # 첫 번째 페이지 요청
    data = api_function(
        page=1,
        num_rows=num_rows,
        **kwargs
    )

    # 전체 데이터 건수 확인
    total_count = extract_total_count(data)

    # 첫 번째 페이지의 데이터 추출
    items = extract_items(data)

    # API가 반환한 실제 페이지 크기 확인
    body = data['response']['body']
    page_size = int(body.get('numOfRows', num_rows))

    if page_size <= 0:
        raise ValueError('잘못된 페이지 크기입니다.')

    if total_count == 0:
        if items:
            raise ValueError('전체 건수와 응답 데이터가 일치하지 않습니다.')

        print('수집할 데이터가 없습니다.')
        return []

    if not items:
        raise ValueError('첫 번째 페이지의 데이터가 비어 있습니다.')

    # 전체 페이지 수 계산
    total_pages = ceil(total_count / page_size)

    # 첫 번째 페이지 데이터 저장
    all_items.extend(items)

    print(f'전체 데이터 건수: {total_count}')
    print(f'전체 페이지 수: {total_pages}')
    print(f'1/{total_pages} 페이지 수집 완료')

    # 두 번째 페이지부터 반복 수집
    for page in range(2, total_pages + 1):

        data = api_function(
            page=page,
            num_rows=page_size,
            **kwargs
        )

        items = extract_items(data)

        if not items:
            raise ValueError(
                f'{page} 페이지의 데이터가 비어 있습니다.'
            )

        body = data['response']['body']

        if int(body['pageNo']) != page:
            raise ValueError('요청 페이지와 응답 페이지가 다릅니다.')

        if extract_total_count(data) != total_count:
            raise ValueError('수집 도중 전체 데이터 건수가 변경됐습니다.')

        all_items.extend(items)

        print(
            f'{page}/{total_pages} 페이지 수집 완료 '
            f'({len(all_items)}건)'
        )

    # 전체 데이터 수집 여부 확인
    if len(all_items) != total_count:
        raise ValueError(
            f'데이터 건수 불일치: '
            f'예상 {total_count}건, '
            f'실제 {len(all_items)}건'
        )

    print(f'전체 데이터 수집 완료: {len(all_items)}건')

    return all_items


# 일별 도소매 전체 가격 데이터 수집
def collect_daily_prices(
    start_date,
    end_date,
    category_code,
    item_code,
    num_rows=1000,
    channel_code=None
):
    return collect_all_pages(
        get_daily_prices,
        num_rows=num_rows,
        start_date=start_date,
        end_date=end_date,
        category_code=category_code,
        item_code=item_code,
        channel_code=channel_code
    )

# 전체 가격 등락 데이터 수집
def collect_price_fluctuations(
    survey_date,
    num_rows=1000,
    channel_code=None
):
    return collect_all_pages(
        get_price_fluctuations,
        num_rows=num_rows,
        survey_date=survey_date,
        channel_code=channel_code
    )