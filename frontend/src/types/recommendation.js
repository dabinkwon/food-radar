// 구매 추천 화면이 다루는 데이터 모양.
// 지금은 data/recommendationMock.js + stores/recommendation.js가 같은 모양을 흉내 낸다.
// API 연결 시 store의 items / fees를 아래 RecommendationRequest로 바꿔 보내면 된다.

/**
 * 화면 입력 상태 (stores/recommendation.js)
 * @typedef {Object} CartItem
 * @property {string|number} ingredientId  → API: 선택한 품종의 variant_id 로 변환
 * @property {string|number} variantId     → API: items[].variant_id
 * @property {number} kg                   → API: items[].quantity_kg
 */

/**
 * POST /api/v1/recommendations/ 요청
 * @typedef {Object} RecommendationRequest
 * @property {string} [survey_date]   YYYY-MM-DD, 생략하면 서버가 공통 최근 조사일 선택
 * @property {'wholesale'|'retail'} [channel]
 * @property {string} region_code
 * @property {number} budget_krw
 * @property {{variant_id:number, quantity_kg:number}[]} items
 * @property {{market_id:number, cost_krw:number}[]} transport_costs  비워 둔 시장은 0원
 */

/**
 * @typedef {Object} RecommendationLine   (candidates[].items 한 줄. 상세 필드는 API 확정 후 맞춘다)
 * @property {number} variant_id
 * @property {number} quantity_kg
 * @property {number} price_per_kg
 * @property {number} subtotal_krw
 */

/**
 * @typedef {Object} RecommendationCandidate
 * @property {number} rank
 * @property {number} market_id
 * @property {number} subtotal_krw
 * @property {number} transport_cost_krw
 * @property {number} total_krw
 * @property {RecommendationLine[]} items
 */

/**
 * @typedef {Object} RecommendationExcluded
 * @property {number} market_id
 * @property {string} reason
 * @property {number[]} missing_variant_ids   → 화면 문구 "…가격이 없어서 비교에서 뺐어요"
 */

/**
 * POST /api/v1/recommendations/ 응답 (200)
 * @typedef {Object} RecommendationResponse
 * @property {string} survey_date
 * @property {'wholesale'|'retail'} channel
 * @property {RecommendationCandidate[]} candidates   최대 3곳, total 오름차순
 * @property {RecommendationExcluded[]} excluded
 */

/**
 * POST /api/v1/purchase-plans/ 요청 (결과 화면의 "구매 계획 저장", 로그인 필요)
 * @typedef {Object} PurchasePlanRequest
 * @property {number} market_id
 * @property {string} survey_date
 * @property {'wholesale'|'retail'} channel
 * @property {string} region_code
 * @property {number} budget_krw
 * @property {{variant_id:number, quantity_kg:number}[]} items
 * @property {number} transport_cost_krw
 * @property {number} estimated_total_krw   서버 재계산 검증용, 다르면 409
 */

/**
 * 컴포넌트 props (components/recommendation) — API와 무관한 표시용
 * @typedef {Object} IngredientThumbProps
 * @property {string} name
 * @property {string} [image]
 * @property {'neutral'|'green'|'amber'|'sand'} [tone]
 * @property {number} [size]
 *
 * @typedef {Object} MoneyInputProps
 * @property {number|null} modelValue   숫자(원), 비우면 null
 * @property {string} [suffix]
 * @property {string} [placeholder]
 * @property {Object} [controlAttrs]    UiField slot의 control-attrs
 * @property {boolean} [invalid]
 */

export {}
