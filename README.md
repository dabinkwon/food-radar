# FOOD RADAR

**시장별 식자재 가격과 운송비를 비교하고, 구매 계획부터 실제 지출까지 관리하는 소규모 식당 운영자를 위한 웹 서비스**

SSAFY 최종 관통 프로젝트 · 구미 1반 7조

개발 기간(계획 기준) 2026.12.10 ~ 2026.12.24

> 장 보러 가기 전에, 어디에서 사야 총비용이 가장 저렴한지 확인하세요.

![FOOD RADAR 홈 화면](docs/screenshots/home.png)

## 1. 팀원 정보 및 업무 분담

| 팀원 | 백엔드 (Django REST Framework) | 프론트엔드 (Vue 3) |
| --- | --- | --- |
| **김석환** | Django 초기 환경 구축 및 DB 모델링<br>회원가입·로그인·로그아웃·프로필 API<br>공공데이터 수집·전처리·DB 적재<br>식자재 및 시세 조회 API<br>커뮤니티 게시글·댓글 API | 식자재 목록·상세 및 시세 차트<br>홈 대시보드·개인 구매 현황 연동<br>회원가입·로그인·로그아웃·마이페이지<br>인증 상태 관리 및 라우팅<br>커뮤니티 목록·상세·작성·댓글<br>식자재 이미지 생성 및 적용 |
| **권다빈** | 공공데이터 수집 개선 및 Fixture 확장<br>시세 등락률 계산 로직 개선<br>시장별 총비용 추천 알고리즘 및 API<br>구매 계획·완료·지출 관리 API<br>생성형 AI 기반 영수증 분석 API<br>영수증 인식 정확도 개선 및 평가<br>커뮤니티 댓글 수정 API | 공통 UI 컴포넌트 및 레이아웃<br>랜딩 페이지 디자인<br>구매 추천 입력·결과 화면<br>구매 관리 목록·상세 화면<br>영수증 업로드 및 AI 분석 연동<br>전체 서비스 UI/UX 디자인 및 개선 |

**공동 업무** — 서비스 기획·설계, API 및 ERD 협의, 기능별 브랜치와 Merge Request를 통한 Git 협업, 통합 검증 및 발표 준비

## 2. 목표 서비스 및 실제 구현 정도

### 개발 배경

소규모 식당 운영자는 여러 시장을 직접 조사하거나 사이트를 오가며 식자재 단가를 비교하고, 구매 후 영수증과 지출을 따로 기록해야 합니다. FOOD RADAR는 공공 소매 시세를 동일한 기준으로 비교하고 사용자 입력 운송비를 포함한 실제 장보기 예상 비용을 계산하여 이 과정을 간소화합니다.

### 구현 현황

| 목표 | 실제 구현 상태 |
| --- | --- |
| 공공데이터 수집 | 서울 소매 시장 5곳, 식자재 37종, 품종·등급 43개, 시세 1,825건 Fixture 구축 |
| 식자재 시세 조회 | 검색, 최저가 비교, 품종·등급 및 조사일 선택, 평균가·등락률·시장별 가격 추이 구현 |
| 시장별 구매 추천 | 품목·수량·선택적 예산·운송비를 기반으로 총비용 최저 시장 최대 3곳 추천 |
| 구매 계획 및 지출 관리 | 계획 저장·조회·삭제, 실제 구매일 및 총지출 기록, 월별 예상·실제 지출 비교 |
| 영수증 인식 | GMS OpenAI 호환 비전 모델 연동, 인식 결과 검증·자동 입력·수동 보정 |
| 회원 인증 | 회원가입, 로그인, 로그아웃, 닉네임 수정, 인증 유지 및 보호 경로 접근 제어 |
| 개인 대시보드 | 홈 지출 요약, 마이페이지 이번 달·지난달 지출 및 최근 구매 계획 |
| 커뮤니티 | 공개 목록·상세, 시장 태그 필터, 페이지네이션, 게시글·댓글 작성·수정·삭제 및 소유자 검증 |
| 반응형 UI | PC·모바일 화면, 사진형 식자재 아이콘, 공통 테마, 로딩·오류 안내 및 확인 대화상자 |
| 통합 및 배포 | 로컬 기능 연동·테스트·빌드 완료, 배포 및 배포 환경 최종 검증 예정 |

현재 Fixture의 조사 기간은 2026년 12월 1일~14일 중 9개 조사일입니다. 공공데이터에서 업체명이 익명으로 제공된 시장은 소매점 B·C·E·I로 표시합니다.

### 기술 스택 및 시스템 구조

| 구분 | 기술 |
| --- | --- |
| Frontend | Vue 3, Vite, Vue Router, Pinia, Axios, Chart.js |
| Backend | Python 3.11, Django 5.2, Django REST Framework, dj-rest-auth, django-allauth |
| Database | SQLite |
| Data | 한국농수산식품유통공사(aT) 공공 가격 API, JSON Fixture |
| AI | SSAFY GMS OpenAI 호환 API, 기본 비전 모델 GPT-4o |
| 협업 | Git, GitLab, 기능별 브랜치, Merge Request |

```mermaid
flowchart LR
    User["식당 운영자"] --> Vue["Vue 3 / Pinia / Chart.js"]
    Vue -->|"Axios · REST API"| DRF["Django REST Framework"]
    DRF --> DB[("SQLite")]
    DRF -->|"관리 명령으로 수집"| AT["aT 공공 가격 API"]
    DRF -->|"영수증 이미지 분석"| AI["SSAFY GMS OpenAI"]
    AI -->|"검증할 JSON 결과"| DRF
```

## 3. 데이터베이스 모델링 (ERD)

```mermaid
erDiagram
    USER ||--o| AUTH_TOKEN : authenticates
    USER ||--o{ PURCHASE_PLAN : creates
    USER ||--o{ POST : writes
    USER ||--o{ COMMENT : writes
    INGREDIENT ||--o{ VARIANT : has
    VARIANT ||--o{ MARKET_PRICE : records
    MARKET ||--o{ MARKET_PRICE : provides
    VARIANT ||--o{ PRICE_TREND : has
    MARKET ||--o{ PURCHASE_PLAN : selected
    PURCHASE_PLAN ||--|{ PURCHASE_PLAN_ITEM : includes
    VARIANT ||--o{ PURCHASE_PLAN_ITEM : selected
    MARKET o|--o{ POST : tagged
    POST ||--o{ COMMENT : contains

    USER {
        bigint id PK
        string username UK
        string password
        string nickname
        datetime date_joined
    }
    AUTH_TOKEN {
        string key PK
        bigint user_id FK
        datetime created
    }
    INGREDIENT {
        bigint id PK
        string category_code
        string category_name
        string item_code
        string name
    }
    VARIANT {
        bigint id PK
        bigint ingredient_id FK
        string variety_code
        string variety_name
        string grade_code
        string grade_name
    }
    MARKET {
        bigint id PK
        string market_code UK
        string name
        string region_code
        string region_name
    }
    MARKET_PRICE {
        bigint id PK
        bigint market_id FK
        bigint variant_id FK
        date survey_date
        string channel
        string unit
        decimal unit_size
        decimal original_price
        decimal price_per_kg
    }
    PRICE_TREND {
        bigint id PK
        bigint variant_id FK
        date survey_date
        string channel
        string unit
        decimal unit_size
        decimal average_price
        decimal avg_price_per_kg
        decimal change_1d_pct
        decimal change_1w_pct
        decimal change_1m_pct
        decimal change_1y_pct
    }
    PURCHASE_PLAN {
        bigint id PK
        bigint user_id FK
        bigint market_id FK
        date survey_date
        string channel
        int budget_krw
        int estimated_subtotal_krw
        int estimated_transport_krw
        int estimated_total_krw
        string status
        date purchased_at
        int actual_total_krw
        datetime created_at
    }
    PURCHASE_PLAN_ITEM {
        bigint id PK
        bigint plan_id FK
        bigint variant_id FK
        decimal quantity_kg
        decimal price_per_kg
        int line_total_krw
    }
    POST {
        bigint id PK
        bigint author_id FK
        bigint market_id FK
        string title
        text content
        datetime created_at
        datetime updated_at
    }
    COMMENT {
        bigint id PK
        bigint post_id FK
        bigint author_id FK
        text content
        datetime created_at
    }
```

- 식자재, 품종·등급, 시장을 분리하고 조사일·시장·품종·채널·단위 조합의 중복 저장을 방지합니다.
- 구매 계획 항목에 저장 당시의 kg당 단가와 금액을 함께 기록하여 시세가 바뀌어도 기존 계획을 유지합니다.
- 회원 비밀번호는 Django 인증 모델이 해시하여 저장하며, 개인 구매 계획과 게시글·댓글의 변경은 서버에서 사용자 권한을 확인합니다.
- 게시글의 시장 태그는 선택 사항입니다. 게시글 삭제 시 댓글도 함께 삭제됩니다.
- 영수증 이미지와 AI 인식 결과는 별도 모델에 저장하지 않고, 확인된 구매일과 총지출을 구매 계획에 반영합니다.

상세 데이터 모델과 조회 API는 [데이터 가이드](backend/DATA_GUIDE.md)를 참고하세요.

## 4. 추천 알고리즘에 대한 기술적 설명

### 입력 및 비교 기준

사용자가 식자재의 품종·등급, kg 수량, 선택적 예산, 시장별 운송비를 입력하면 Django에서 시장별 비용을 계산합니다. 서로 다른 날짜의 시세를 혼합하면 공정한 가격 비교가 어렵기 때문에, 지정 조사일이 없으면 **선택한 모든 품종의 유효 시세가 2개 이상의 시장에 함께 존재하는 가장 최근 조사일**을 찾습니다.

### 비용 계산 및 추천 절차

1. 서울 및 소매 채널 기준으로 후보 시장의 유효한 kg당 가격을 조회합니다.
2. 동일 조사일·품종·등급의 시세가 빠진 시장은 비교에서 제외합니다.
3. 품목별 비용은 kg당 가격 × 필요 수량으로 계산하며, Decimal 연산 후 원 단위로 반올림합니다.
4. 시장별 품목 비용 합계에 해당 시장의 운송비를 더합니다. 미입력 운송비는 0원으로 계산합니다.
5. 예산을 설정했다면 예산을 초과한 시장은 제외합니다.
6. 예상 총비용이 낮은 순서로 정렬하고 동률이면 시장 ID로 정렬하여 최대 3곳을 반환합니다.

```text
품목별 비용 = kg당 시세 × 구매 수량(kg)
시장별 예상 총비용 = 모든 품목별 비용의 합 + 시장별 운송비
추천 순위 = 예상 총비용 오름차순 (최대 3곳)
```

### 실제 Fixture 기준 계산 예시

2026.12.14 조사일, 양파 5kg·감자 4kg·당근 3kg, 예산 60,000원, 모든 시장의 운송비 2,500원을 입력한 실행 결과입니다.

| 순위 | 시장 | 식자재 비용 | 운송비 | 예상 총비용 |
| --- | --- | ---: | ---: | ---: |
| 1 | 소매점 B | 35,040원 | 2,500원 | **37,540원** |
| 2 | 소매점 C | 37,520원 | 2,500원 | 40,020원 |
| 3 | 경동 | 38,730원 | 2,500원 | 41,230원 |

구매 계획을 저장할 때 서버가 DB의 실제 단가로 예상 총비용을 다시 계산합니다. 클라이언트가 받은 추천 비용과 재계산 값이 달라졌다면 HTTP 409를 반환해 최신 추천을 다시 확인하도록 안내합니다.

핵심 구현은 [recommendations/services.py](backend/recommendations/services.py), [purchases/services.py](backend/purchases/services.py)에 있습니다.

## 5. 핵심 기능 및 실행 화면

아래 화면은 현재 애플리케이션을 실행하고, 공공데이터 Fixture와 시연용 계정·구매 계획·게시글을 별도 SQLite DB에 적재해 직접 캡처한 것입니다.

### 5.1 식자재 시세 조회

품목을 검색하고 시장별 최저가, 품종·등급 및 기준 조사일별 가격을 조회할 수 있습니다. Chart.js를 이용한 추이 그래프와 전일·전주 대비 등락률을 함께 확인합니다.

| 식자재 목록 | 품목별 시장 시세 |
| --- | --- |
| ![식자재 목록](docs/screenshots/ingredient-list.png) | ![식자재 상세](docs/screenshots/ingredient-detail.png) |

<details>
<summary>시장별 시세 추이 그래프</summary>

![시장별 가격 추이](docs/screenshots/price-chart.png)

</details>

### 5.2 시장별 구매 추천

구매하려는 식자재, 수량, 예산, 운송비를 입력하면 시장별 비용과 추천 순위가 계산됩니다. 추천 결과에서 시장을 선택해 구매 계획을 저장할 수 있습니다.

| 구매 추천 조건 입력 | 추천 결과 및 계획 저장 |
| --- | --- |
| ![구매 추천 입력](docs/screenshots/recommendation-input.png) | ![구매 추천 결과](docs/screenshots/recommendation-result.png) |

<details>
<summary>모바일 추천 결과 화면</summary>

![모바일 추천 결과](docs/screenshots/mobile-recommendation.png)

</details>

### 5.3 구매 관리 및 영수증 AI

구매 계획과 저장 당시 예상 비용을 조회하고, 영수증 사진을 올려 실제 지출을 기록합니다. 직접 값을 입력하는 방식도 지원하며 완료 후 월별 지출에 반영됩니다.

| 구매 계획 목록 | 구매 계획 상세 |
| --- | --- |
| ![구매 관리](docs/screenshots/purchase-list.png) | ![구매 계획 상세](docs/screenshots/purchase-detail.png) |

| AI 인식 결과 확인 | 구매 완료 및 지출 반영 |
| --- | --- |
| ![영수증 인식 결과](docs/screenshots/receipt-ai.png) | ![구매 완료](docs/screenshots/purchase-completed.png) |

> 영수증 화면은 합성 영수증을 업로드하고 외부 비전 모델의 응답에 테스트 데이터를 사용해 캡처했습니다. 실제 AI 호출 정확도 평가는 [RECEIPT_EVAL.md](backend/RECEIPT_EVAL.md)에 별도 기록되어 있습니다.

### 5.4 회원 인증 및 마이페이지

아이디·비밀번호·닉네임으로 가입하고 DRF 인증 토큰으로 로그인합니다. 개인 페이지에는 인증이 필요하며 로그인 성공 후 이전에 요청한 경로로 돌아갑니다.

| 회원가입 | 로그인 |
| --- | --- |
| ![회원가입](docs/screenshots/signup.png) | ![로그인](docs/screenshots/login.png) |

<details>
<summary>마이페이지 및 개인 월별 지출</summary>

![마이페이지](docs/screenshots/mypage.png)

</details>

### 5.5 커뮤니티

시장 태그로 게시글을 필터링하고 최신 시장 소식이나 구매 경험을 공유합니다. 조회는 공개되어 있으며 게시글·댓글 작성은 로그인해야 합니다. 본인이 작성한 글과 댓글의 수정·삭제 기능을 제공합니다.

| 커뮤니티 목록 | 게시글 상세 및 댓글 |
| --- | --- |
| ![커뮤니티 목록](docs/screenshots/community-list.png) | ![게시글 상세](docs/screenshots/community-detail.png) |

<details>
<summary>게시글 작성 화면</summary>

![게시글 작성](docs/screenshots/community-write.png)

</details>

## 6. 생성형 AI를 활용한 부분

### 6.1 AI 영수증 인식

영수증 사진을 입력받아 SSAFY GMS의 OpenAI 호환 비전 모델에 전달합니다. 기본 모델은 GPT-4o이며 서버 환경변수로 설정할 수 있습니다.

```mermaid
flowchart TD
    A["영수증 사진 업로드"] --> B["Django: 파일 형식·용량 검증 및 방향·크기 보정"]
    B --> C["GMS 비전 모델 호출"]
    C --> D["구매일·총결제액·구매처·품목 JSON 추출"]
    D --> E["금액·날짜·응답 형식 검증"]
    E --> F["Vue 자동 입력 및 사용자 확인·수정"]
    F --> G["구매 완료 처리 및 월별 지출 집계"]
```

- 실제 이미지가 JPG 또는 PNG인지 검증하고, 5MB 이하만 허용합니다.
- 프롬프트에서 결제금액과 받은 금액·거스름돈·부가세 등 방해 숫자를 구분하도록 정의했습니다.
- 총액을 읽지 못했거나 AI 호출이 실패하면 오류를 안내하고 수동 입력을 지원합니다.
- 최종 저장은 사용자가 인식값을 확인한 뒤 직접 실행합니다.
- API 인증키는 Django 환경변수에서 관리합니다.

### 6.2 프롬프트 개선 및 평가

합성 영수증 개발용 14장과 검증용 14장을 각 3회씩 호출하여 초기 프롬프트와 개선 후 프롬프트를 비교했습니다. 두 자리 연도 처리와 날짜 확인 규칙을 추가했습니다.

| 항목 | 기존 | 개선 후 |
| --- | ---: | ---: |
| 개발용 구매일 오답률 | 14.3% | 0% |
| 검증용 구매일 오답률 | 7.1% | 0% |
| 총액 오답률 | 7.1% | 7.1% |

합성 이미지와 소규모 표본에 대한 결과이며, 심하게 흐린 영수증의 총액 오독은 해결되지 않았습니다. 실제 영수증 정확도를 일반화할 수 없어 사용자 확인 및 오류 안내를 함께 구현했습니다.

상세 평가 방법과 측정 한계는 [AI 영수증 인식 정확도 평가](backend/RECEIPT_EVAL.md)에 정리했습니다.

### 6.3 식자재 이미지와 개발 과정

- 생성형 AI 이미지 도구로 시세가 있는 식자재 37종의 실물 사진 스타일 아이콘을 제작했습니다.
- 승인된 이미지를 개별 WebP 파일로 변환하고 배경 제거 작업을 거쳐 시세, 추천, 구매 계획 등 공통 썸네일에 적용했습니다.
- 코드 구현, 충돌 해결, 오류 분석, 테스트 흐름 확인 및 README 작성 과정에서도 AI 도구를 활용했으며 최종 코드는 실제 실행과 테스트를 통해 검증했습니다.

## 7. 서비스 URL

**배포 전**이며, 배포 완료 후 서비스 URL을 추가할 예정입니다.

| 환경 | 주소 |
| --- | --- |
| 로컬 프론트엔드 | http://localhost:5173 |
| 로컬 백엔드 | http://127.0.0.1:8000 |
| 배포 서비스 | http://16.178.144.94 |

## 8. 프로젝트 구조 및 협업

```text
FOOD RADAR/
├── backend/
│   ├── accounts/          회원 인증 및 프로필
│   ├── ingredients/       공공데이터·시세·가격 추이
│   ├── recommendations/  시장별 총비용 추천
│   ├── purchases/         구매 계획·지출·영수증 AI
│   ├── community/         게시글·댓글
│   └── config/            Django 설정 및 URL
├── frontend/
│   └── src/               Vue 화면·컴포넌트·API·상태 관리
├── docs/
│   └── screenshots/       실제 실행 화면 캡처
└── README.md
```

`master`를 기준으로 기능별 브랜치에서 작업한 뒤 GitLab Merge Request로 변경사항을 검토하고 병합합니다.

## 9. 한계 및 향후 개선

- 현재 비교 범위는 수집 데이터가 확보된 서울 소매 시장 5곳입니다.
- 시장 4곳은 공공데이터에서 익명으로 제공됩니다.
- 시세는 실시간 거래가와 다를 수 있으며 조사일을 화면에 표시합니다.
- 시장 위치·거리 기반 운송비 데이터가 없어 비용은 사용자가 직접 입력합니다.
- 실제 영수증을 더 확보하여 AI 인식 정확도와 흐린 이미지에 대한 대응을 개선할 계획입니다.
- 배포 환경에서는 인증 설정, 환경변수, DB 마이그레이션·Fixture 적재 및 기능 통합 검증이 남아 있습니다.

## 10. 상세 개발 문서

- [프런트엔드 개발 및 유지보수 가이드](frontend/README.md)
- [백엔드 데이터 모델·API 가이드](backend/DATA_GUIDE.md)
- [공공데이터 활용 및 제약 사항](backend/DATA_USAGE.md)
- [AI 영수증 인식 정확도 평가](backend/RECEIPT_EVAL.md)
- [시장 UI 공통 컴포넌트 가이드](frontend/src/components/market/README.md)

공공데이터 출처는 [일별 도·소매 가격정보](https://www.data.go.kr/data/15156057/openapi.do), [가격 등락 정보](https://www.data.go.kr/data/15156070/openapi.do)입니다.


# FOOD RADAR 프로젝트 회고

## 김석환

### 어려웠던 부분

- 처음 기획하고 설계한 방향대로 프로젝트를 진행하는 것이 생각보다 어려웠다.
- 개발 과정에서 예상하지 못한 문제와 데이터의 제약 사항이 발생했다.
- 기존 기획 의도를 유지하면서 실제 상황에 맞게 기능과 설계를 수정해야 했다.
- 프로젝트 규모가 커질수록 코드와 파일 간의 관계를 파악하기 어려워졌다.
- 전체적인 개발 흐름을 유지하기 위해 코드 구조를 지속적으로 확인해야 했다.
- 특정 기능을 수정할 때 다른 기능에 미치는 영향도 고려해야 했다.
- 팀원과 Git으로 협업하는 과정에서 코드 충돌을 해결하는 데 어려움이 있었다.
- 백엔드와 프론트엔드를 연동하면서 발생하는 오류의 원인을 찾는 과정도 쉽지 않았다.
- 이러한 문제들을 해결하며 체계적인 코드 관리와 팀원 간 소통의 중요성을 알게 되었다.

### 새로 배운 것

- 서비스 기획부터 설계, 구현, 테스트, 배포까지 전체적인 개발 과정을 경험할 수 있었다.
- 요구사항을 정의하고 이를 데이터베이스와 API 설계에 반영하는 방법을 배웠다.
- 공공데이터를 수집하고 프로젝트의 목적에 맞게 전처리하는 방법을 익혔다.
- 데이터의 단위와 기준을 통일하고 유효성을 검증하는 과정의 중요성을 배웠다.
- Django REST Framework와 Vue를 활용한 백엔드·프론트엔드 연동 능력을 키웠다.
- Git 브랜치와 Merge Request를 활용한 협업 방식에 익숙해졌다.
- 생성형 AI를 서비스의 실제 기능과 UI에 활용하는 방법을 경험했다.
- 사용자 입장에서 화면의 가독성과 편의성을 고려하는 방법을 배웠다.
- 프로젝트 문서화와 테스트가 개발 및 유지보수에 미치는 영향을 이해하게 되었다.

### 느낀 점

- 프로젝트는 처음 계획한 대로 완벽하게 진행되기 어렵다는 것을 느꼈다.
- 예상하지 못한 문제가 발생했을 때 유연하게 대처하는 능력이 중요하다고 생각했다.
- 기획, 설계, 구현, 테스트 등 개발 과정에서 중요하지 않은 단계는 없다는 것을 깨달았다.
- 초기 설계가 체계적일수록 이후 기능을 구현하고 수정하기 수월하다는 것을 느꼈다.
- 기능 구현만큼 코드의 가독성과 유지보수성도 중요하다고 생각했다.
- 팀원과의 지속적인 소통과 업무 공유가 프로젝트의 완성도에 큰 영향을 준다는 것을 느꼈다.
- 개발자의 관점과 함께 실제 서비스를 사용하는 사용자의 관점도 고려해야 한다는 것을 배웠다.
- 여러 문제를 직접 해결하면서 개발에 대한 자신감과 문제 해결 능력을 키울 수 있었다.
- 이번 경험을 바탕으로 앞으로 더욱 체계적이고 완성도 높은 프로젝트를 개발하고 싶다.

---

## 권다빈

### 어려웠던 부분

- 데이터를 수집하는 과정에서 어려움이 있었습니다. 처음에는 대구를 기준으로 지역을 선정하고 싶었으나, 대구 내 5개의 소매시장에서 공통으로 가격을 비교할 수 있는 충분한 데이터를 확보하지 못했습니다. 이에 서울로 지역을 변경하여 5개의 시장을 선별할 수 있었지만, 경동시장을 제외한 나머지 4곳은 시장명이 공개되지 않아 아쉬움이 남았습니다.
- 아무래도 가장 어려웠던 부분은 기획이었던 것 같습니다. 나름대로 디테일하게 기획했다고 생각했지만, 실제 기능을 구현하는 과정에서 부족한 부분들이 발견되었습니다. 기획 단계에서 미처 고려하지 못한 부분으로 인해 기능 구현 도중 백엔드 API를 수정해야 하는 경우도 있었습니다.
- UI 디자인에서도 어려움이 있었습니다. 주어진 기한 내에 두 명이서 기획부터 기능 구현까지 진행해야 했기 때문에 AI를 활용해 빠르게 디자인을 구상했지만, 만족스럽지 않은 상태에서 구현을 시작했습니다. 이후 백엔드 기능 구현이 끝나고 시간적 여유가 생기면서 여러 레퍼런스를 찾아보고, 기능을 구현하는 동시에 디자인을 수정했습니다. 이러한 경험을 통해 초기 기획 단계에서 충분히 고민하고 완성도 높은 와이어프레임을 작성하는 것이 중요하다는 것을 느꼈습니다.

### 새로 배운 것

- ERD를 작성하는 방법을 배웠습니다. 실제 ERD 작성 툴을 사용해 데이터를 구조화하고 테이블 간의 관계를 설계해 보았습니다. 최종적으로 다듬는 과정에서는 AI의 도움을 받았지만, 직접 설계해 보면서 데이터베이스의 구조와 관계에 대한 이해도를 높일 수 있었습니다.
- AWS를 활용해 프로젝트를 배포하면서 EC2를 통해 가상 서버를 생성하고 서비스를 배포하는 과정을 경험했습니다. 기존에 알지 못했던 서버와 배포 관련 개념들을 새롭게 배울 수 있었습니다. 이번 프로젝트에서는 S3나 CI/CD를 적용하지 않았지만, 추후 규모가 더 큰 프로젝트를 진행하게 된다면 이러한 기술들도 직접 적용해 보고 싶습니다.

### 느낀 점

- AI를 본격적으로 활용하여 기획부터 배포까지 진행하면서 기획의 중요성을 다시 한번 깨닫게 되었습니다. AI를 활용할수록 오히려 기획의 중요성이 더 커진다고 생각합니다. 단순히 AI에게 명령을 내리는 것이 아니라, 개발자 스스로 어떤 서비스를 만들고자 하는지, 어떤 기능이 필요한지를 명확하게 인지하고 있어야 완성도 높은 서비스를 만들 수 있다고 느꼈습니다.
- 데이터 수집의 한계를 해결할 수 있었다면 대구에 거주하는 사람으로서 소상공인이 아니더라도 농산물 시세를 비교하고 어느 시장에서 구매하는 것이 합리적인지 직접 확인해 볼 수 있었을 텐데, 그러지 못한 점이 아쉽습니다. 그래도 소상공인뿐만 아니라 일반 소비자들도 충분히 활용할 수 있는 실용적인 아이디어라고 생각합니다. 추후 데이터 확보의 한계를 해결하고 서비스의 기능을 보완한다면 실제로도 활용 가치가 있는 서비스로 발전시킬 수 있을 것 같습니다.
- 이번 프로젝트를 통해 단순히 기능을 구현하는 능력뿐만 아니라 기획의 구체성, 데이터 확보의 가능성, 사용자 관점에서의 UI 설계 등 서비스 개발 전반에 걸쳐 고려해야 할 요소가 많다는 것을 배웠습니다. 다음 프로젝트에서는 이번에 아쉬웠던 부분들을 바탕으로 기획 단계부터 실현 가능성을 충분히 검토하고 개발을 진행하고 싶습니다.

