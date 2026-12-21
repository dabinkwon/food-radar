import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { SEED_PLANS } from '../data/purchaseMock'
import { todayISO } from '../utils/format'

// 구매 계획 상태. API 연결 전에는 메모리에만 있다(새로고침하면 예시 데이터로 돌아간다).
export const usePurchaseStore = defineStore('purchases', () => {
  const plans = ref(structuredClone(SEED_PLANS))

  const sorted = computed(() => [...plans.value].sort((a, b) => b.createdAt.localeCompare(a.createdAt) || b.id - a.id))
  const byId = (id) => plans.value.find((p) => p.id === Number(id))

  // 추천 결과에서 고른 시장으로 계획을 저장한다. 반환값은 새 계획 id.
  function create({ marketName, surveyDate, channel, regionName, budget, items, transport }) {
    const subtotal = items.reduce((sum, i) => sum + i.subtotal, 0)
    const id = Math.max(0, ...plans.value.map((p) => p.id)) + 1
    plans.value.push({
      id, marketName, status: 'planned', createdAt: todayISO(),
      surveyDate, channel, regionName, budget, items,
      estimatedSubtotal: subtotal, estimatedTransport: transport, estimatedTotal: subtotal + transport,
      purchasedAt: null, actualTotal: null,
    })
    return id
  }

  // 완료된 계획은 다시 고칠 수 없다(false 반환).
  function complete(id, { purchasedAt, actualTotal }) {
    const plan = byId(id)
    if (!plan || plan.status === 'completed') return false
    Object.assign(plan, { status: 'completed', purchasedAt, actualTotal })
    return true
  }

  // 월별 요약: 완료 건을 실제 구매일 기준으로 집계한다.
  function monthSummary(month) {
    const done = plans.value.filter((p) => p.status === 'completed' && p.purchasedAt?.startsWith(month))
    const actual = done.reduce((sum, p) => sum + p.actualTotal, 0)
    const estimated = done.reduce((sum, p) => sum + p.estimatedTotal, 0)
    return { actual, estimated, count: done.length, pending: plans.value.filter((p) => p.status === 'planned').length }
  }

  function reset() {
    plans.value = structuredClone(SEED_PLANS)
  }

  return { plans, sorted, byId, create, complete, monthSummary, reset }
})
