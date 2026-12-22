# 수집 데이터 활용 가이드 (개발자용)

설계서(`구미1반_7조_FOOD_RADAR.docx`)의 기능·API 명세와 현재 DB 모델을 연결해,
**어떤 기능에서 어떤 모델을 어떻게 조회하고, 새 모델은 어떻게 만들면 되는지** 정리한 문서입니다.
사용자 관점의 흐름은 [DATA_USAGE.md](DATA_USAGE.md)를 참고하세요.

- 구현됨: `ingredients`(모델, 수집, 시세 조회 API), `recommendations`, `purchases`(구매 계획·월별 요약·영수증 분석), `community`
- 프런트 연동: 시세 조회·추천·구매 계획·영수증 분석·회원 인증·마이페이지·커뮤니티 완료

---

## 1. 데이터 한눈에

| 항목 | 값 |
|---|---|
| 지역 | 서울 (`region_code='1101'`) |
| 채널 | 소매만 (`channel='retail'`) |
| 시장 5곳 | 경동, B·C·E·I-유통 (익명 업체는 "B-유통"처럼만 이름이 옴) |
| 품종 | 5곳이 모두 파는 43개 품종·등급 (식자재 37종) |
| 조사일 | 2026-12-01 ~ 12-14 중 9일 |
| 시세 | 1,825건 (시장당 365건) |
| 단위 | `kg`·`g`만 (개·포기 등은 제외) |

재현: `python manage.py loaddata ingredients.json`
다시 수집: `python manage.py import_prices --start-date 20261201 --end-date 20261214 --preset seoul-retail --all-items` → `python manage.py check_coverage --prune`

---

## 2. 현재 모델 (`ingredients/models.py`)

> **모델 정의의 기준은 [`ingredients/models.py`](ingredients/models.py)입니다.** 이 앱은 이미 구현되어 있으므로 새로 만들지 말고 가져다 쓰세요. 아래 표는 그 내용을 읽기 쉽게 정리한 것입니다.
> 다른 앱에서 참조할 때는 `'ingredients.Market'`, `'ingredients.Variant'`처럼 문자열로 FK를 겁니다.

```
Ingredient (식자재)        category_code, category_name, item_code, name
  └─ Variant (품종·등급)   ingredient FK, variety_code/name, grade_code/name        related_name='variants'
        ├─ MarketPrice (시세)  market FK, variant FK, survey_date, channel, unit, unit_size,
        │                      original_price, price_per_kg                          related_name='market_prices'
        └─ PriceTrend (등락)   variant FK, survey_date, channel, unit, unit_size,
                               average_price, avg_price_per_kg, change_1d/1w/1m/1y_pct   related_name='price_trends'
Market (시장)               market_code(unique, 외부 식별자), name, region_code, region_name   related_name='prices'
```

### 필드 상세

**공통 선택값** — `PriceChannel(TextChoices)`: `retail`(소매) 하나뿐입니다. 서울에는 같은 품종을 파는 도매시장이 1곳뿐이라 비교가 안 되어 도매는 제거했습니다(`0002_retail_only_channel` 마이그레이션).

**Ingredient** (식자재)

| 필드 | 타입 | 비고 |
|---|---|---|
| category_code | CharField(20) | 부류 코드 |
| category_name | CharField(50) | 식량작물, 채소류 등 |
| item_code | CharField(20) | 품목 코드 |
| name | CharField(100) | 품목명 |

- 제약 `unique_ingredient_code`: (category_code, item_code)

**Variant** (품종·등급)

| 필드 | 타입 | 비고 |
|---|---|---|
| ingredient | FK → Ingredient (CASCADE) | `related_name='variants'` |
| variety_code / variety_name | CharField(20) / CharField(100) | 품종 |
| grade_code / grade_name | CharField(20) / CharField(50) | 등급 (현재 데이터는 모두 "상품") |

- 제약 `unique_ingredient_variant`: (ingredient, variety_code, grade_code)

**Market** (시장)

| 필드 | 타입 | 비고 |
|---|---|---|
| market_code | CharField(20), unique | 공공데이터 외부 식별자. 화면·API에는 내부 `id`를 씀 |
| name | CharField(100) | 익명 업체는 "B-유통" 형태 |
| region_code / region_name | CharField(20) / CharField(100) | 서울은 `1101` / `서울` |

**MarketPrice** (시장별 시세)

| 필드 | 타입 | 비고 |
|---|---|---|
| market | FK → Market (CASCADE) | `related_name='prices'` |
| variant | FK → Variant (CASCADE) | `related_name='market_prices'` |
| survey_date | DateField | 조사일 |
| channel | CharField(10), choices=PriceChannel | |
| unit | CharField(50) | 원본 단위 (이 데이터는 `kg`, `g`) |
| unit_size | Decimal(10,3), null | 원본 단위 수량 (예: 20kg 포대면 20) |
| original_price | Decimal(14,2), ≥ 0 | 원본 단위 가격 |
| price_per_kg | Decimal(14,2), null, ≥ 0 | **kg당 환산가. 비교·합계 계산에 쓰는 값** |

- 제약 `unique_market_price`: (market, variant, survey_date, channel, unit)
- 인덱스: (variant, survey_date, channel), (market, survey_date, channel)
- 기본 정렬: `-survey_date`

**PriceTrend** (품종별 평균·등락, 시장 없음)

| 필드 | 타입 | 비고 |
|---|---|---|
| variant | FK → Variant (CASCADE) | `related_name='price_trends'` |
| survey_date, channel, unit, unit_size | MarketPrice와 동일 | |
| average_price | Decimal(14,2), ≥ 0 | 원본 단위 평균가 |
| avg_price_per_kg | Decimal(14,2), null | kg당 평균가 |
| change_1d_pct / 1w / 1m / 1y | Decimal(10,2), null | 전일·전주·전월·전년 등락률 (%) |

- 제약 `unique_price_trend`: (variant, survey_date, channel, unit)
- 현재 데이터는 12-01 하루치(48건)뿐이라 화면에는 쓰지 않고, 시세에서 계산한 값이 없을 때의 대체로만 쓰입니다.

### 읽을 때 주의

- 시세 비교는 항상 `price_per_kg`로 합니다. `original_price`는 20kg 포대 가격처럼 단위가 제각각입니다.
- `price_per_kg`가 `null`이면 그 시세는 비교에서 빼야 합니다.
- 같은 조건의 (시장, 품종, 날짜, 채널, 단위)는 한 건뿐이어서 `get_or_create`나 `update_or_create`로 안전하게 적재할 수 있습니다.

---

## 3. 기능별로 데이터 쓰는 법

### F01 시세 조회 — 구현됨

| API | 쓰는 모델 | 핵심 쿼리 |
|---|---|---|
| `GET /markets/?region=` | Market | `Market.objects.filter(region_code=...)` |
| `GET /ingredients/?q=` | Ingredient | `name__icontains=q` |
| `GET /ingredients/{id}/` | Ingredient, Variant | `ingredient.variants` |
| `GET /ingredients/{id}/prices/` | MarketPrice | 같은 날짜·채널·단위의 시장별 `price_per_kg`와 직전 영업일 대비 |
| `GET /ingredients/{id}/prices/history/` | MarketPrice | `variant`+`market` 고정, 날짜순 |
| `GET /ingredients/{id}/trends/` | MarketPrice(→ PriceTrend 대체) | 날짜별 5곳 평균, 직전 영업일·1주 전 대비 |
| `GET /prices/summary/` | MarketPrice | 품목마다 최신 시세 1건 (홈 대표 시세) + 같은 날 같은 지역의 최저가 |

- 전일 대비 = 같은 시장의 **직전 조사일**(4일 이내) 값과 비교. 주말·연휴는 건너뜁니다.
- 1개월·1년 대비는 수집 기간이 짧아 `null`입니다.
- `GET /prices/summary/`의 `price_per_kg`·`market_name`은 **대표 시세(한 시장의 값)**입니다. 목록처럼 "가장 싼 곳이 얼마인가"를 보여 줄 때는 같이 내려가는 `lowest_price_per_kg`(최저 kg당 가격), `lowest_market_name`(최저가 시장), `market_count`(비교한 시장 수)를 쓰세요. 같은 조사일·같은 지역·같은 판매 단위끼리만 비교하며, 비교할 자료가 없으면 세 값은 `null`입니다.

### F02 시장 추천 — 구현됨 (`recommendations` 앱)

> 구현 위치: `recommendations/services.py`(계산), `serializers.py`(요청 검증), `views.py`, `urls.py`. 아래 코드는 설명용 요약이고 실제 동작은 이 파일들이 기준입니다.
> 응답의 후보에는 설계서 항목 외에 화면용으로 `market_name`, 품목별 `ingredient_name`·`variety_name`·`grade_name`·`price_per_kg`·`line_total_krw`가 들어가고, 제외 시장에는 `market_name`이, 예산 초과 제외에는 `total_krw`가 추가로 들어갑니다. `budget_krw`를 생략하면 예산 제한 없이 정렬하고, `region_code`를 생략하면 서울(`1101`)로 봅니다.

`POST /api/v1/recommendations/`

입력: `{survey_date?, channel?, region_code, budget_krw, items:[{variant_id, quantity_kg}], transport_costs:[{market_id, cost_krw}]}`

처리 순서:

```python
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from ingredients.models import MarketPrice

variant_ids = [i['variant_id'] for i in items]
qty = {i['variant_id']: Decimal(str(i['quantity_kg'])) for i in items}
transport = {t['market_id']: t['cost_krw'] for t in transport_costs}   # 입력 없으면 0

base = MarketPrice.objects.filter(
    channel=channel or 'retail',          # 설계서 기본값은 도매지만 이 데이터는 소매 기준
    market__region_code=region_code,
    variant_id__in=variant_ids,
    unit__in=('kg', 'g'),
    price_per_kg__isnull=False,
)

# 1) survey_date 생략 시: 선택한 품목이 모두 있는 시장이 2곳 이상인 가장 최근 조사일
if survey_date is None:
    found = defaultdict(lambda: defaultdict(set))          # {날짜: {market_id: {variant_id}}}
    for d, m, v in base.values_list('survey_date', 'market_id', 'variant_id'):
        found[d][m].add(v)
    usable = [
        d for d, markets in found.items()
        if sum(len(vs) == len(variant_ids) for vs in markets.values()) >= 2
    ]
    survey_date = max(usable) if usable else None          # 없으면 빈 후보로 응답

# 2) 그 날짜의 시세로 시장별 합계를 계산
by_market = defaultdict(dict)                     # {market_id: {variant_id: price_per_kg}}
for p in base.filter(survey_date=survey_date):
    by_market[p.market_id][p.variant_id] = p.price_per_kg

candidates, excluded = [], []
for market_id, prices in by_market.items():
    missing = [v for v in variant_ids if v not in prices]
    if missing:                                   # 한 품목이라도 가격이 없으면 제외
        excluded.append({'market_id': market_id, 'reason': 'missing_price', 'missing_variant_ids': missing})
        continue
    subtotal = sum(prices[v] * qty[v] for v in variant_ids)
    total = subtotal + transport.get(market_id, 0)
    if total <= budget_krw:                       # 예산 초과 시장은 후보에서 제외
        candidates.append((total, market_id, subtotal))

candidates.sort()                                 # 총액 오름차순, 상위 3곳만 rank 부여
```

- 금액은 원 단위 정수로 반올림해 응답합니다(`quantize(Decimal('1'), ROUND_HALF_UP)`).
- 비교는 **같은 조사일 + 같은 채널 + 같은 품종**끼리만 합니다.
- 시세에 없는 시장은 `by_market`에 나타나지 않으므로 `Market`을 지역으로 조회해 "가격 전혀 없음"도 `excluded`에 넣어야 합니다.
- 위 조사일 선택 코드는 현재 DB(감자·양파·대파, 서울 소매)로 실행해 `2026-12-14`가 나오는 것을 확인했습니다. 나머지 코드는 흐름을 보여 주는 초안입니다.
- 프런트의 `stores/recommendation.js`가 이 API를 호출해 결과를 화면용 모양으로 바꿉니다.
- 품목 선택에는 `GET /ingredients/?comparable=true`(상세는 `/ingredients/{id}/?comparable=true`)를 씁니다. 서울 소매에서 같은 조사일에 2곳 이상이 kg 환산가를 가진 품종만 돌려주며, 옵션이 없으면 전체를 돌려줍니다.

### F03 구매 계획 저장 — 구현됨 (`purchases` 앱)

> 구현 위치: `purchases/models.py`, `services.py`(단가 재계산·완료 처리), `serializers.py`, `views.py`(`PurchasePlanViewSet`), `urls.py` (`/api/v1/purchase-plans/`). 아래 모델 초안과 달리 실제 코드는 `price_per_kg`·`line_total_krw`를 품목에 저장하고, 완료 계획에 구매일·실제 지출이 있는지 DB 제약(`completed_plan_has_actual_spend`)으로도 막습니다. 실제 동작은 이 파일들이 기준입니다.

**모델 초안** (설계서 ERD 설명 기준, 아직 실행·마이그레이션하지 않은 제안입니다)

```python
class PurchasePlan(models.Model):
    class Status(models.TextChoices):
        PLANNED = 'planned'
        COMPLETED = 'completed'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='purchase_plans')
    market = models.ForeignKey('ingredients.Market', on_delete=models.PROTECT)
    survey_date = models.DateField()                       # 가격을 가져온 조사일
    channel = models.CharField(max_length=10)
    region_code = models.CharField(max_length=20)
    budget_krw = models.PositiveIntegerField(null=True, blank=True)
    transport_cost_krw = models.PositiveIntegerField(default=0)
    estimated_total_krw = models.PositiveIntegerField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PLANNED)
    purchased_at = models.DateField(null=True, blank=True)  # 완료 시 입력
    actual_total_krw = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class PurchasePlanItem(models.Model):
    plan = models.ForeignKey(PurchasePlan, on_delete=models.CASCADE, related_name='items')
    variant = models.ForeignKey('ingredients.Variant', on_delete=models.PROTECT)
    quantity_kg = models.DecimalField(max_digits=10, decimal_places=3)
    unit_price_krw = models.DecimalField(max_digits=14, decimal_places=2)   # 저장 당시 kg당 단가
```

- 아래 항목은 초안에 없으니 구현할 때 직접 채워야 합니다: `__str__`, `Meta`(정렬·인덱스), 금액 필드의 `MinValueValidator`, `status` 전이 규칙(완료된 계획은 수정 시 400), 본인 데이터만 보게 하는 권한 클래스, `GET /purchase-plans/summary/`를 `{id}` 경로보다 먼저 매칭되게 하는 `detail=False` 액션, 시리얼라이저와 URL 등록.
- **저장 당시 단가를 복사해 둡니다.** 시세가 갱신돼도 계획의 예상 비용이 바뀌지 않아야 합니다(NF01).
- 저장 시 서버가 `MarketPrice`에서 단가를 **다시 조회·계산**하고, 클라이언트가 보낸 `estimated_total_krw`와 다르면 409를 돌려줍니다.
- `market`은 `PROTECT`로 두어 시장이 지워져 계획이 깨지지 않게 합니다.

### F04 완료·월별 지출 — 구현됨

> 월별 요약(`summary/?month=YYYY-MM`)은 설계서 항목(`actual_spend_krw`, `completed_count`) 외에 화면용 `estimated_spend_krw`(같은 달 완료 건의 예상 지출)와 `pending_count`(구매 예정 전체 건수)를 돌려줍니다.

- `PATCH /purchase-plans/{id}/` : `status=completed`, `purchased_at`, `actual_total_krw` 저장. 이미 완료된 계획은 400.
- `DELETE /purchase-plans/{id}/` : 본인 구매 계획을 삭제합니다. 완료된 계획도 삭제할 수 있습니다.
- 이 기능은 수집 데이터(시세)를 쓰지 않습니다.
- 월별 집계 (`summary/?month=YYYY-MM`):

```python
PurchasePlan.objects.filter(
    user=request.user, status='completed',
    purchased_at__year=y, purchased_at__month=m,
).aggregate(actual_spend_krw=Sum('actual_total_krw'), completed_count=Count('id'))
```

### F05 홈 요약
- 대표 시세: 기존 `GET /prices/summary/` 재사용.
- 로그인 시 최근 계획·이번 달 지출: 위 `PurchasePlan` 집계 재사용.

### F10 영수증 인식 — 구현됨 (`purchases/receipt.py`)
- `POST /api/v1/purchase-plans/{id}/receipt/` (multipart `image`, jpg·png, 5MB 이하). 수집 데이터(시세)와는 무관합니다.
- 이미지는 서버 메모리에서만 처리합니다: 형식 검증(파일 내용 기준) → 방향 보정·2000px로 축소 → GMS(OpenAI 호환) 비전 모델 호출 → 응답 검증. 이미지와 결과는 저장하지 않고, 인식 결과로 계획을 바꾸지도 않습니다(사용자가 확인한 값으로 완료 처리 PATCH를 호출).
- 응답: `{purchased_at, total_krw, store_name, items:[{name, amount_krw}]}`. 구매일을 못 읽었거나 미래 날짜면 `purchased_at`은 `null`입니다.
- 오류: 413(용량), 415(형식), 422(총액을 못 읽음), 502(AI 호출 실패), 완료된 계획은 400, 남의 계획은 404.
- 설정: `GMS_API_KEY`(필수), `GMS_BASE_URL`, `GMS_RECEIPT_MODEL`(기본 `gpt-4o`)은 환경변수로 바꿀 수 있습니다.

### F11·F12 커뮤니티
- `Post.market = ForeignKey('ingredients.Market', null=True, blank=True, on_delete=SET_NULL)` : 시장 태그는 `Market`을 그대로 참조합니다. 태그 후보는 `GET /markets/`.
- `GET /posts/`와 `GET /posts/{id}/`는 공개 조회이며, 게시글 목록 필터와 페이지네이션을 지원합니다. 게시글 및 댓글 작성은 로그인 사용자에게 허용됩니다.
- `PATCH`·`DELETE /posts/{id}/` 및 `PATCH`·`DELETE /posts/{post_id}/comments/{id}/`는 작성자 본인에게만 허용됩니다.

---

## 4. 프런트 mock → 실제 데이터 대응 (연동 전 기록)

`frontend/src/data/recommendationMock.js`의 값이 실제로 무엇이 되는지입니다.

| mock | 실제 |
|---|---|
| `INGREDIENTS` (품목 + variants) | `GET /ingredients/`, `GET /ingredients/{id}/` |
| `MARKETS` | `GET /markets/?region=1101` (현재 mock은 가락·강서·청량리·구리 → 실제는 경동, B·C·E·I-유통) |
| `KG_PRICES` | `MarketPrice.price_per_kg` |
| `SURVEY_DATE` | 추천 응답의 `survey_date` (현재 데이터 최신: 2026-12-14) |
| `CHANNELS` | `retail`만 사용 |
| `REGIONS` | 서울 한 곳 |

주의: mock의 품종 구성과 시장 이름이 실제와 다릅니다. 연동 시 화면의 시장 이름은 실제 응답을 쓰고, 익명 업체는 "소매점 B"처럼 표시하는 것을 권합니다.

---

## 5. 데이터 제약 (구현 시 꼭 확인)

1. **서울 한 지역, 소매 5곳만** 있습니다. 다른 지역·도매는 데이터가 없습니다.
2. 5곳 모두에 시세가 있는 품종만 저장했습니다. 사용자가 고를 수 있는 품종은 43개이고, 과일은 없습니다.
3. 운송비는 수집 데이터가 아니라 **사용자 입력**입니다(미입력 시 0원). 시장 거리·좌표는 없습니다.
4. `price_per_kg`는 `kg`·`g` 단위만 믿을 수 있습니다. 개·포기 단위는 API가 환산하지 못해 저장하지 않았습니다.
5. 조사일은 9일뿐이라 추이는 짧고, 새 날짜가 필요하면 다시 수집해야 합니다.
6. 설계서의 추천 `channel` 기본값은 도매이지만, 이 데이터는 소매뿐이라 API는 **소매를 기본값**으로 처리합니다(구현됨).
