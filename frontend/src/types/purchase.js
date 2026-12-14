// 구매 계획 화면이 다루는 데이터 모양. (설계서 6장 8~12, 18번 API 기준. 지금은 stores/purchases.js의 camelCase 모양)
// API 연결 시 응답(snake_case, *_krw)을 이 모양으로 바꿔 store에 넣는다.

/**
 * 저장 당시 항목. 단가는 저장 시점 값이라 이후 시세가 바뀌어도 유지된다.
 * @typedef {Object} PlanItem
 * @property {string} name
 * @property {string} variantLabel   예: '일반 · 상품'
 * @property {number} kg             → API: quantity_kg
 * @property {number} pricePerKg
 * @property {number} subtotal
 * @property {string} [tone]         썸네일 자리표시 색
 * @property {string|null} [image]
 */

/**
 * @typedef {Object} PurchasePlan
 * @property {number} id
 * @property {'planned'|'completed'} status   완료된 계획은 수정 불가
 * @property {string} marketName
 * @property {string} createdAt               YYYY-MM-DD
 * @property {string} surveyDate
 * @property {'wholesale'|'retail'} channel
 * @property {string} regionName
 * @property {number} budget                  → API: budget_krw
 * @property {PlanItem[]} items
 * @property {number} estimatedSubtotal       → API: estimated_subtotal_krw
 * @property {number} estimatedTransport
 * @property {number} estimatedTotal
 * @property {string|null} purchasedAt        완료 시 실제 구매일
 * @property {number|null} actualTotal        완료 시 실제 총지출
 */

/**
 * 영수증 인식 결과 (POST /purchase-plans/{id}/receipt/ 200)
 * @typedef {Object} ReceiptRead
 * @property {string} purchasedAt    → API: purchased_at
 * @property {number} total          → API: total_krw
 * @property {string} storeName      → API: store_name
 * @property {{name:string, amount:number}[]} items   → API: items[].amount_krw
 */

export {}
