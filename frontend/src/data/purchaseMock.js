import { todayISO } from '../utils/format'

// 구매 계획 API가 생기기 전까지 쓰는 예시 데이터. (types/purchase.js 참고)
// 금액은 원, 수량은 kg. 항목 단가는 "저장 당시" 값이라 이후 시세가 바뀌어도 그대로다.

const tones = { 양파: 'amber', 대파: 'green', 감자: 'sand', 당근: 'amber', 배추: 'green' }
const item = (name, variantLabel, kg, pricePerKg) => ({
  name, variantLabel, kg, pricePerKg, subtotal: kg * pricePerKg, tone: tones[name] ?? 'neutral', image: null,
})

const plan = (id, marketName, createdAt, status, items, transport, purchasedAt = null, actualTotal = null) => {
  const subtotal = items.reduce((sum, i) => sum + i.subtotal, 0)
  return {
    id, marketName, status, createdAt, surveyDate: '2026-12-10', channel: 'wholesale',
    regionName: '서울 성동구', budget: 40000, items,
    estimatedSubtotal: subtotal, estimatedTransport: transport, estimatedTotal: subtotal + transport,
    purchasedAt, actualTotal,
  }
}

export const SEED_PLANS = [
  plan(5, '가락시장', '2026-12-10', 'planned', [
    item('양파', '일반 · 상품', 5, 2400), item('대파', '일반 · 상품', 2, 3600), item('감자', '수미 · 상품', 4, 3000),
  ], 4000),
  plan(4, '강서시장', '2026-12-08', 'completed', [
    item('배추', '일반 · 상품', 10, 1200), item('양파', '일반 · 상품', 5, 2300), item('감자', '일반 · 상품', 4, 2700), item('무', '일반 · 상품', 1, 1200),
  ], 6500, '2026-12-08', 41300),
  plan(3, '가락시장', '2026-12-05', 'completed', [
    item('양파', '일반 · 상품', 6, 2400), item('당근', '일반 · 상품', 5, 2000),
  ], 4000, '2026-12-05', 28900),
  plan(2, '청량리시장', '2026-12-03', 'completed', [
    item('감자', '수미 · 상품', 6, 3250), item('양파', '일반 · 상품', 3, 2600), item('무', '일반 · 상품', 6, 1150),
  ], 4500, '2026-12-03', 37600),
  plan(1, '가락시장', '2026-12-01', 'completed', [
    item('대파', '일반 · 상품', 3, 3600), item('양파', '일반 · 상품', 4, 2400), item('마늘', '일반 · 상품', 1, 9800), item('무', '일반 · 상품', 1, 1300),
  ], 4000, '2026-12-01', 34800),
]

// 영수증 인식 예시. 실제로는 POST /api/v1/purchase-plans/{id}/receipt/ (서버가 GMS로 분석)를 호출하고
// 응답 {purchased_at, total_krw, store_name, items:[{name, amount_krw}]}을 아래 모양으로 바꿔 쓴다.
// 여기서는 이미지를 읽지 않고 계획 내용으로 그럴듯한 값을 만들어 주므로 화면 흐름 확인에만 쓴다.
export function mockRecognizeReceipt(plan) {
  const items = plan.items.map((i) => ({ name: i.name, amount: i.subtotal }))
  items[0] = { ...items[0], amount: items[0].amount - 700 }
  if (plan.estimatedTransport) items.push({ name: '운송비', amount: plan.estimatedTransport })
  return new Promise((resolve) => {
    setTimeout(() => resolve({
      purchasedAt: todayISO(),
      total: items.reduce((sum, i) => sum + i.amount, 0),
      storeName: plan.marketName,
      items,
    }), 1100)
  })
}
