# FOOD RADAR 프런트엔드 개발 가이드

FOOD RADAR의 Vue 기반 사용자 화면은 식자재 시세 조회, 시장별 총비용 추천, 구매 계획·영수증 기록, 회원 인증 및 커뮤니티 기능을 제공하며 Django REST API와 연동됩니다.

전체 서비스 소개와 실행 화면은 [프로젝트 README](../README.md)를 참고하세요.

## 1. 기술 스택

| 기술 | 역할 |
| --- | --- |
| Vue 3 | 반응형 화면 및 컴포넌트 |
| Vite | 개발 서버 및 프로덕션 빌드 |
| Vue Router | 페이지 라우팅, 로그인 접근 제어 |
| Pinia | 로그인 상태, 장보기 목록, 추천 결과, 구매 계획, 알림 |
| Axios | Django REST API 요청 |
| Chart.js | 시장별 식자재 가격 추이 그래프 |
| Bootstrap Icons | 내비게이션, 버튼, 상태 표시 아이콘 |

Node.js 요구 조건은 `^22.18.0 || >=24.12.0`이며 의존성은 `package-lock.json`으로 관리합니다.

## 2. 실행 환경

프로젝트 루트에서 백엔드가 실행되어 있어야 합니다. 상세 준비 방법은 [프로젝트 README의 실행 방법](../README.md#7-서비스-url-및-실행-방법)을 참고하세요.

```bash
cd frontend
npm ci
npm run dev
```

개발 서버는 기본적으로 http://localhost:5173 에서 실행됩니다. Vite의 `/api/v1` 프록시는 http://127.0.0.1:8000 으로 요청을 전달합니다.

프로덕션 빌드 및 미리보기

```bash
npm run build
npm run preview
```

`npm run build`는 `dist/`에 정적 파일을 생성합니다. 환경에 따라 API가 다른 서버에 있다면 `VITE_API_BASE_URL`을 설정하고 빌드할 수 있습니다. 기본 API 기준 경로는 `/api/v1/`입니다.

공공데이터 및 GMS 인증키는 백엔드 환경변수에서 관리합니다.

## 3. 폴더 구조

```text
frontend/
├── public/
├── src/
│   ├── api/               Axios 공통 클라이언트 및 기능별 API
│   ├── assets/
│   │   ├── ingredients/  식자재 사진 WebP
│   │   ├── ingredients-cutout/  배경 제거 식자재 이미지
│   │   ├── base.css       공통 토큰과 기본 스타일
│   │   ├── market-theme.css    시장 가격표 테마
│   │   └── market-calm.css     가독성 중심 테마
│   ├── components/
│   │   ├── accounts/      회원 폼 공통 레이아웃
│   │   ├── home/          대표 시세 및 구매 요약
│   │   ├── ingredients/   가격 추이 차트
│   │   ├── layout/        헤더·푸터·토스트
│   │   ├── market/        공통 시장 테마 컴포넌트
│   │   ├── purchase/      구매 상태 및 영수증 업로더
│   │   ├── recommendation/   품목 썸네일·금액 입력
│   │   └── ui/           버튼·입력·알림·뱃지·표·확인 대화상자
│   ├── router/           페이지 경로 및 인증 가드
│   ├── stores/           Pinia 상태 관리
│   ├── types/            화면·API 데이터 타입 정의(JSDoc)
│   ├── utils/            가격·날짜·시장명·오류·사진 매핑
│   ├── views/            페이지 단위 컴포넌트
│   ├── App.vue
│   └── main.js
├── package.json
└── vite.config.js
```

## 4. 페이지와 라우팅

라우팅은 [src/router/index.js](src/router/index.js)에서 관리합니다. 레이아웃 공통 헤더·푸터와 라우트 뷰 렌더링은 [App.vue](src/App.vue)가 담당합니다.

| URL | View | 접근 권한 |
| --- | --- | --- |
| `/` | HomeView | 공개 |
| `/ingredients` | IngredientListView | 공개 |
| `/ingredients/:id` | IngredientDetailView | 공개 |
| `/recommendations` | RecommendationInputView | 공개 |
| `/recommendations/result` | RecommendationResultView | 공개 |
| `/purchase-plans` | PurchasePlanListView | 로그인 필수 |
| `/purchase-plans/:id` | PurchasePlanDetailView | 로그인 필수, 본인 계획 |
| `/login` | LoginView | 비로그인 |
| `/signup` | SignUpView | 비로그인 |
| `/mypage` | MyPageView | 로그인 필수 |
| `/community` | PostListView | 공개 |
| `/community/:id` | PostDetailView | 공개 |
| `/community/new` | PostFormView | 로그인 필수 |
| `/community/:id/edit` | PostFormView | 로그인 필수, 작성자 본인 |
| `/ui` | UiKitView | 개발 모드 전용 |

보호 경로는 라우트의 `meta.requiresAuth`와 `router.beforeEach()`로 제어합니다. 비로그인 사용자가 접근하면 로그인 페이지에 `redirect` 정보를 전달하여 로그인 성공 후 기존 내부 경로로 복귀시킵니다. 이미 로그인한 사용자의 로그인·회원가입 진입은 `guestOnly` 메타 설정으로 제어합니다.

## 5. 상태 관리

| Store | 주요 상태와 역할 |
| --- | --- |
| [auth.js](src/stores/auth.js) | 로그인, 로그아웃, 토큰 복원, 프로필 갱신 |
| [recommendation.js](src/stores/recommendation.js) | 식자재·수량·예산·운송비 입력, 시장 후보 및 추천 결과 |
| [purchases.js](src/stores/purchases.js) | 본인 구매 계획 목록·상세·월별 지출 조회, 저장·완료·삭제 및 영수증 분석 |
| [toast.js](src/stores/toast.js) | 공통 성공·실패·안내 메시지 |

- 인증 토큰은 LocalStorage의 `food-radar.token`으로 관리합니다. 새로고침 후 서버에서 프로필을 조회해 인증 상태를 복원합니다.
- 구매 추천 입력은 LocalStorage의 `food-radar.recommendation.input.v1`, 추천 결과는 SessionStorage의 `food-radar.recommendation.result.v1`을 사용하여 화면 이동·새로고침 시 입력 흐름을 유지합니다.
- 구매 계획·월별 지출은 서버 API에서 조회하며 로그아웃이나 사용자 변경 시 이전 구매 상태를 초기화합니다.
- 게시글·댓글 상태와 시세 목록·상세의 조회 상태는 각 View에서 관리합니다.

## 6. API 연동

[api/client.js](src/api/client.js)의 Axios 인스턴스를 공통으로 사용합니다.

| 모듈 | 주요 기능 |
| --- | --- |
| [accounts.js](src/api/accounts.js) | 회원가입, 로그인, 로그아웃, 회원정보 조회 및 수정 |
| [ingredients.js](src/api/ingredients.js) | 시장·품목 목록, 품종 정보, 시세 및 추이·등락률 조회 |
| [recommendations.js](src/api/recommendations.js) | 시장별 총비용 추천 |
| [purchases.js](src/api/purchases.js) | 구매 계획, 월별 지출, 영수증 인식 |
| [community.js](src/api/community.js) | 게시글·댓글 목록·상세 및 작성·수정·삭제 |

인증이 필요한 요청은 `Authorization: Token <key>` 헤더를 사용합니다. 프런트엔드에서는 소유자에 따라 수정·삭제 버튼을 표시하고 Django가 실제 접근 권한을 검증합니다.

- 입력 오류는 필드별 안내나 `UiAlert`로 표시합니다.
- 조회 실패 시 다시 시도할 수 있는 화면을 제공하고 작성·저장 중 중복 제출을 방지합니다.
- 토큰 만료(401)는 인증 상태 초기화 후 로그인으로 연결합니다.
- 추천 비용과 저장 시 재계산 가격이 불일치하는 409 응답은 최신 추천 재조회 안내로 처리합니다.
- 조회 요청에는 필요에 따라 AbortController를 사용하여 이전 요청이 최신 화면에 반영되지 않도록 처리합니다.

## 7. UI/UX 및 디자인 시스템

공통 UI는 [components/ui](src/components/ui)와 [components/market](src/components/market)에서 관리합니다.

| 파일 | 역할 |
| --- | --- |
| [base.css](src/assets/base.css) | 기본 색상·간격·입력 필드·접근성 스타일 |
| [market-theme.css](src/assets/market-theme.css) | 시장 가격표 디자인 기본 컴포넌트 스타일 |
| [market-calm.css](src/assets/market-calm.css) | 따뜻한 배경색과 가독성 중심의 공통 테마 |
| [MarketPage.vue](src/components/market/MarketPage.vue) | 화면 단위 테마 적용 |
| [ingredientPhotos.js](src/utils/ingredientPhotos.js) | 식자재 이름과 이미지 매핑 |
| [IngredientThumb.vue](src/components/recommendation/IngredientThumb.vue) | 사진 또는 이름 기반 대체 썸네일 표시 |
| [MarketPriceChart.vue](src/components/ingredients/MarketPriceChart.vue) | Chart.js 시세 추이 차트 |

`<MarketPage calm>`을 사용하여 전체 화면에 현재 테마를 적용합니다. 색상과 공통 스타일은 CSS 변수로 관리하며, 금액은 원 단위 포맷, 날짜는 사용자에게 읽기 쉬운 조합으로 표시합니다.

사진은 식자재 이름을 기준으로 연결해 DB ID가 달라져도 같은 썸네일을 사용합니다. 미등록 품목에는 이름 기반 대체 표시가 적용됩니다.

추천 결과와 구매 관리에서 화면 폭에 따라 표 또는 시장·계획 카드로 표시하고, 공통 입력 컨트롤의 접근성 라벨과 키보드 포커스 스타일을 활용합니다.

## 8. 주요 사용자 흐름 및 확인 포인트

| 기능 | 실행 및 확인 방법 |
| --- | --- |
| 시세 조회 | 품목을 검색하고 상세에서 품종·조사일을 변경한 후 시장별 가격과 차트를 확인 |
| 시장 추천 | 여러 품목과 수량을 입력하고 선택적 예산·운송비로 후보 시장과 총비용을 비교 |
| 인증 | 회원가입 후 로그인, 새로고침 후 상태 복원, 로그아웃 및 보호 경로 복귀 확인 |
| 구매 계획 | 추천 시장을 선택해 저장하고 상세 화면에서 저장 당시 단가가 유지되는지 확인 |
| 영수증 | JPG·PNG 사진 업로드 후 인식값을 확인·수정하여 완료 처리, 실패 시 수동 입력 진행 |
| 커뮤니티 | 시장 태그 필터·페이지네이션, 본인 글·댓글 작성·수정·삭제, 비로그인 및 타인 권한 확인 |
| 모바일 | 좁은 화면의 내비게이션, 추천 시장 카드, 구매 계획 카드, 폼 가독성 확인 |

```mermaid
flowchart TD
    A["홈 · 시세 조회"] --> B["구매 추천 입력"]
    B --> C["시장별 비교 결과"]
    C --> D{"로그인 여부"}
    D -->|"비로그인"| E["로그인 후 결과 화면 복귀"]
    E --> F["구매 계획 저장"]
    D -->|"로그인"| F
    F --> G["구매 상세 및 영수증 인식"]
    G --> H["구매 완료 · 월별 지출"]
```

## 9. 빌드 및 유지보수

- 변경된 화면의 PC·모바일 레이아웃과 요청 실패 상태를 함께 확인합니다.
- 페이지별 API 데이터 형식은 백엔드 Serializer 및 API 가이드를 기준으로 유지합니다.
- 새 화면에서 반복되는 기능은 기존 공통 UI, API 클라이언트, 인증 스토어를 활용합니다.
- 기능 브랜치 작업 완료 후 `npm run build`로 프로덕션 빌드를 확인합니다.
- GitLab Merge Request에는 변경 범위, 검증 결과, 필요한 실행 화면을 포함합니다.

## 10. 관련 문서

- [전체 프로젝트 소개 및 실행 화면](../README.md)
- [데이터 모델·API 가이드](../backend/DATA_GUIDE.md)
- [데이터 활용 가이드](../backend/DATA_USAGE.md)
- [영수증 인식 정확도 평가](../backend/RECEIPT_EVAL.md)
- [시장 공통 UI 컴포넌트 사용법](src/components/market/README.md)
