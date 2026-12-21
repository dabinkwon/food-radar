<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import PageHeading from '../components/ui/PageHeading.vue'
import PlanStatusBadge from '../components/purchase/PlanStatusBadge.vue'
import IngredientThumb from '../components/recommendation/IngredientThumb.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiChip from '../components/ui/UiChip.vue'
import UiIcon from '../components/ui/UiIcon.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiStat from '../components/ui/UiStat.vue'
import UiTable from '../components/ui/UiTable.vue'
import { useAuthStore } from '../stores/auth'
import { usePurchaseStore } from '../stores/purchases'
import { monthDay, todayISO, won } from '../utils/format'

const router = useRouter()
const auth = useAuthStore()
const store = usePurchaseStore()

// 구매 계획이 있는 달과 이번 달을 최근 순으로 보여 주고, 처음에는 이번 달을 고른다.
const month = ref(todayISO().slice(0, 7))
const months = computed(() => {
  const set = new Set(store.plans.map((p) => (p.purchasedAt ?? p.createdAt).slice(0, 7)))
  set.add(todayISO().slice(0, 7))
  set.add(month.value)
  return [...set].sort().reverse()
})
const monthLabel = (m) => `${m.slice(0, 4)}년 ${Number(m.slice(5))}월`
const filter = ref('all')

const summary = ref({ actual: 0, estimated: 0, count: 0 })
const summaryError = ref(false)
const gap = computed(() => summary.value.actual - summary.value.estimated)
const gapText = computed(() => (gap.value === 0 ? '0원' : `${gap.value < 0 ? '−' : '+'}${won(Math.abs(gap.value))}`))

const counts = computed(() => ({
  all: store.plans.length,
  planned: store.plans.filter((p) => p.status === 'planned').length,
  completed: store.plans.filter((p) => p.status === 'completed').length,
}))
const rows = computed(() => store.sorted.filter((p) => filter.value === 'all' || p.status === filter.value))

const nextPending = computed(() => store.sorted.find((p) => p.status === 'planned'))
const itemsLabel = (plan) => {
  const [first, ...rest] = plan.itemNames
  if (!first) return ''
  return rest.length ? `${first} 외 ${rest.length}품목` : first
}
const open = (plan) => router.push({ name: 'purchase-plan-detail', params: { id: plan.id } })

// 로그인 상태가 바뀌면 목록을 다시 받고, 로그아웃하면 이전 사용자의 내역을 비운다.
const retry = ref(0)
watch([() => auth.isAuthenticated, () => auth.account?.id, retry], ([loggedIn], _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  if (!loggedIn) return store.reset()
  store.loadPlans(controller.signal)
}, { immediate: true })

watch([() => auth.isAuthenticated, () => auth.account?.id, month, retry], async ([loggedIn, , selected], _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  summaryError.value = false
  summary.value = { actual: 0, estimated: 0, count: 0 }
  if (!loggedIn) return
  try {
    const data = await store.loadSummary(selected, controller.signal)
    if (!controller.signal.aborted) summary.value = data
  } catch {
    if (!controller.signal.aborted) summaryError.value = true
  }
}, { immediate: true })
</script>

<template>
  <div>
    <PageHeading title="구매 관리" description="저장한 구매 계획과 실제 지출을 한곳에서 확인해요." />

    <UiEmptyState
      v-if="!auth.isAuthenticated"
      :title="auth.restoring ? '로그인 상태를 확인하는 중이에요' : '로그인이 필요해요'"
      description="구매 계획과 지출은 내 계정에만 저장돼요. 로그인해 주세요."
      icon="basket"
    >
      <UiButton v-if="!auth.restoring" :to="{ name: 'login', query: { redirect: '/purchase-plans' } }">로그인하기</UiButton>
    </UiEmptyState>

    <template v-else>
    <UiAlert v-if="store.status === 'error'" tone="danger" class="load-error">
      구매 계획을 불러오지 못했어요.
      <UiButton size="small" variant="outline" @click="retry++">다시 시도</UiButton>
    </UiAlert>

    <section v-if="nextPending" class="todo" aria-label="기록할 구매">
      <div>
        <strong>구매 후 기록하지 않은 계획이 {{ counts.planned }}건 있어요</strong>
        <p>{{ nextPending.marketName }} · {{ itemsLabel(nextPending) }} · 예상 {{ won(nextPending.estimatedTotal) }}. 영수증을 올리면 지출이 바로 반영돼요.</p>
      </div>
      <UiButton :to="{ name: 'purchase-plan-detail', params: { id: nextPending.id } }">
        <UiIcon name="receipt" />구매 기록하러 가기
      </UiButton>
    </section>

    <header class="summary-head">
      <h2 id="summary-title">월별 요약</h2>
      <label class="month">
        <span>월 선택</span>
        <select v-model="month" class="ui-control">
          <option v-for="m in months" :key="m" :value="m">{{ monthLabel(m) }}</option>
        </select>
      </label>
    </header>
    <UiAlert v-if="summaryError" tone="danger" class="load-error">월별 요약을 불러오지 못했어요.</UiAlert>
    <section class="stats" aria-labelledby="summary-title">
      <UiStat
        tone="primary"
        :label="`${Number(month.slice(5))}월 실제 지출`"
        :value="won(summary.actual)"
        :note="summary.count ? `완료된 구매 ${summary.count}건 · 실제 구매일 기준` : '이 달에 완료된 구매가 없어요'"
      />
      <UiStat
        label="예상 대비 실제"
        :value="summary.count ? gapText : '-'"
        :note="summary.count ? `완료 건의 예상액 ${won(summary.estimated)} 대비` : '완료된 구매가 생기면 계산해 드려요'"
        :class="{ 'is-saved': summary.count && gap < 0, 'is-over': summary.count && gap > 0 }"
      />
      <UiStat
        label="완료 전 계획"
        :value="`${counts.planned}건`"
        :note="counts.planned ? '구매 후 영수증으로 지출을 기록하세요' : '기록할 계획이 없어요'"
      />
    </section>

    <section class="list" aria-labelledby="list-title">
      <header>
        <h2 id="list-title">계획 목록</h2>
        <div class="list__tools">
          <div class="filters" role="group" aria-label="상태 필터">
            <UiChip v-model="filter" value="all" :count="counts.all">전체</UiChip>
            <UiChip v-model="filter" value="planned" :count="counts.planned">저장</UiChip>
            <UiChip v-model="filter" value="completed" :count="counts.completed">완료</UiChip>
          </div>
          <UiButton :to="{ name: 'recommendations' }" size="small"><UiIcon name="plus-lg" />새 구매 계획 세우기</UiButton>
        </div>
      </header>

      <UiEmptyState
        v-if="!rows.length && store.status === 'loading'"
        title="구매 계획을 불러오는 중이에요"
        description="잠시만 기다려 주세요."
        icon="basket"
      />
      <UiEmptyState
        v-else-if="!rows.length"
        :title="store.plans.length ? '이 상태의 계획이 없어요' : '아직 저장한 구매 계획이 없어요'"
        description="구매 추천에서 시장을 고르고 계획을 저장해 보세요."
        icon="basket"
      >
        <UiButton :to="{ name: 'recommendations' }">구매 추천 받기</UiButton>
      </UiEmptyState>

      <UiTable v-else caption="구매 계획 목록">
        <thead>
          <tr>
            <th scope="col">저장일</th>
            <th scope="col">시장 · 품목</th>
            <th scope="col">상태</th>
            <th scope="col" class="num">예상 총비용</th>
            <th scope="col" class="num">실제 지출</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="plan in rows" :key="plan.id" class="row" @click="open(plan)">
            <td class="date">{{ monthDay(plan.createdAt) }}</td>
            <td>
              <div class="plan-items">
                <IngredientThumb v-if="plan.itemNames.length" :name="plan.itemNames[0]" :size="42" />
                <div>
                  <RouterLink :to="{ name: 'purchase-plan-detail', params: { id: plan.id } }" class="market" @click.stop>
                    {{ plan.marketName }}
                  </RouterLink>
                  <span class="items">{{ itemsLabel(plan) }}</span>
                </div>
              </div>
            </td>
            <td><PlanStatusBadge :status="plan.status" /></td>
            <td class="num">{{ won(plan.estimatedTotal) }}</td>
            <td class="num actual">
              <template v-if="plan.actualTotal != null">{{ won(plan.actualTotal) }}</template>
              <UiButton v-else size="small" variant="outline" :to="{ name: 'purchase-plan-detail', params: { id: plan.id } }" @click.stop>구매 기록하기</UiButton>
            </td>
          </tr>
        </tbody>
      </UiTable>
    </section>
    </template>
  </div>
</template>

<style scoped>
.load-error { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-top: 16px; }
.month { display: flex; align-items: center; gap: 10px; font-size: 14px; font-weight: 700; }
.month .ui-control { width: auto; min-width: 150px; min-height: 40px; font-weight: 400; }
.todo {
  margin-top: 24px;
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 24px; margin-bottom: 16px; padding: 16px 20px;
  border: 1px solid #f0d9b5; border-radius: var(--radius-card); background: var(--color-warning-soft); color: var(--color-warning);
}
.todo strong { display: block; font-size: 16px; }
.todo p { margin: 2px 0 0; font-size: 14px; }
.summary-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: 28px 0 14px; }
.list__tools { display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px; }
.stats { display: grid; grid-template-columns: 1.3fr 1fr 1fr; gap: 16px; }
.stats .is-saved :deep(.ui-stat__value) { color: var(--color-primary-hover); }
.stats .is-over :deep(.ui-stat__value) { color: var(--color-warning); }
.list { margin-top: 36px; }
.list header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 14px; }
h2 { margin: 0; font-size: 22px; letter-spacing: -0.03em; }
.filters { display: flex; gap: 8px; }
.row { cursor: pointer; }
.date { color: var(--color-muted); }
.plan-items { display: flex; align-items: center; gap: 10px; }
.market { display: block; color: var(--color-text); font-weight: 800; text-decoration: none; }
.market:hover { text-decoration: underline; }
.items { display: block; color: var(--color-muted); font-size: 13px; }
.actual { font-weight: 800; }
@media (max-width: 860px) { .stats { grid-template-columns: 1fr; } }
</style>
