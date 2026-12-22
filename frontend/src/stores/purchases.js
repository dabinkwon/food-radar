import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import {
  analyzeReceipt,
  completePurchasePlan,
  deletePurchasePlan,
  createPurchasePlan,
  getPurchasePlan,
  getPurchasePlans,
  getPurchaseSummary,
} from '../api/purchases'
import { marketLabel } from '../utils/format'
import { useAuthStore } from './auth'

// 목록 한 줄 (GET /purchase-plans/)
const toRow = (plan) => ({
  id: plan.id,
  marketName: marketLabel(plan.market_name),
  status: plan.status,
  surveyDate: plan.survey_date,
  createdAt: plan.created_at.slice(0, 10),
  purchasedAt: plan.purchased_at,
  estimatedTotal: plan.estimated_total_krw,
  actualTotal: plan.actual_total_krw,
  itemNames: plan.item_names ?? [],
})

// 상세 (GET /purchase-plans/{id}/). 금액·수량 문자열은 숫자로 바꾼다.
const toDetail = (plan) => ({
  id: plan.id,
  marketName: marketLabel(plan.market_name),
  regionName: plan.region_name,
  status: plan.status,
  surveyDate: plan.survey_date,
  createdAt: plan.created_at.slice(0, 10),
  channel: plan.channel,
  budget: plan.budget_krw ?? 0,
  items: plan.items.map((item) => ({
    variantId: item.variant_id,
    name: item.ingredient_name,
    variantLabel: [item.variety_name, item.grade_name].filter(Boolean).join(' · '),
    kg: Number(item.quantity_kg),
    pricePerKg: Number(item.price_per_kg),
    subtotal: item.line_total_krw,
    tone: 'neutral',
    image: null,
  })),
  estimatedSubtotal: plan.estimated_subtotal_krw,
  estimatedTransport: plan.estimated_transport_krw,
  estimatedTotal: plan.estimated_total_krw,
  purchasedAt: plan.purchased_at,
  actualTotal: plan.actual_total_krw,
})

export const usePurchaseStore = defineStore('purchases', () => {
  const auth = useAuthStore()

  const plans = ref([])
  const status = ref('idle') // idle | loading | ready | error

  const sorted = computed(() => [...plans.value].sort((a, b) => b.createdAt.localeCompare(a.createdAt) || b.id - a.id))

  // 토큰이 만료됐으면 로그인 상태를 비우고 오류는 그대로 다시 던진다.
  async function guard(request) {
    try {
      return await request(auth.token)
    } catch (error) {
      if ([401, 403].includes(error.response?.status)) auth.clearSession()
      throw error
    }
  }

  async function loadPlans(signal) {
    status.value = 'loading'
    try {
      plans.value = (await guard((token) => getPurchasePlans(token, signal))).map(toRow)
      status.value = 'ready'
    } catch (error) {
      if (signal?.aborted) return
      status.value = 'error'
    }
  }

  function reset() {
    plans.value = []
    status.value = 'idle'
  }

  async function loadPlan(id, signal) {
    return toDetail(await guard((token) => getPurchasePlan(token, id, signal)))
  }

  // 월별 요약: 완료 건을 실제 구매일 기준으로 서버가 집계한다.
  async function loadSummary(month, signal) {
    const data = await guard((token) => getPurchaseSummary(token, month, signal))
    return {
      actual: data.actual_spend_krw,
      estimated: data.estimated_spend_krw,
      count: data.completed_count,
    }
  }

  // 추천 결과에서 고른 시장으로 계획을 저장한다. 반환값은 새 계획 id.
  async function create(body) {
    const created = await guard((token) => createPurchasePlan(token, body))
    status.value = 'idle' // 목록은 다음에 다시 받아 온다.
    return created.id
  }

  // 완료된 계획은 서버가 400으로 막는다.
  async function complete(id, { purchasedAt, actualTotal }) {
    await guard((token) => completePurchasePlan(token, id, { purchased_at: purchasedAt, actual_total_krw: actualTotal }))
    status.value = 'idle'
  }

  // 완료한 계획도 지울 수 있다. 지우면 그 지출은 월별 집계에서도 빠진다.
  async function remove(id) {
    await guard((token) => deletePurchasePlan(token, id))
    plans.value = plans.value.filter((plan) => plan.id !== id)
    status.value = 'idle'
  }

  // 영수증 사진을 읽어 구매일·총액 후보를 돌려준다. 서버에는 저장되지 않는다.
  async function readReceipt(id, file) {
    const data = await guard((token) => analyzeReceipt(token, id, file))
    return {
      purchasedAt: data.purchased_at,
      total: data.total_krw,
      storeName: data.store_name ?? '',
      items: (data.items ?? []).map((line) => ({ name: line.name, amount: line.amount_krw })),
    }
  }

  return { plans, status, sorted, loadPlans, loadPlan, loadSummary, create, complete, remove, readReceipt, reset }
})
