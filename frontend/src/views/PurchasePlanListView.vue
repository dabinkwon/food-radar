<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import LedgerTable from '../components/market/LedgerTable.vue'
import MarketHeading from '../components/market/MarketHeading.vue'
import MarketPage from '../components/market/MarketPage.vue'
import PaperNote from '../components/market/PaperNote.vue'
import ReceiptSlip from '../components/market/ReceiptSlip.vue'
import Stamp from '../components/market/Stamp.vue'
import StickerButton from '../components/market/StickerButton.vue'
import IngredientThumb from '../components/recommendation/IngredientThumb.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import UiIcon from '../components/ui/UiIcon.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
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
const FILTERS = [{ value: 'all', label: '전체' }, { value: 'planned', label: '저장' }, { value: 'completed', label: '완료' }]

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
  <MarketPage>
    <MarketHeading level="h1" title="구매 관리" note="저장한 구매 계획과 실제 지출을 한곳에서 확인해요." />

    <PaperNote v-if="!auth.isAuthenticated">
      <UiEmptyState
        :title="auth.restoring ? '로그인 상태를 확인하는 중이에요' : '로그인이 필요해요'"
        description="구매 계획과 지출은 내 계정에만 저장돼요. 로그인해 주세요."
        icon="basket"
      >
        <StickerButton v-if="!auth.restoring" size="sm" :to="{ name: 'login', query: { redirect: '/purchase-plans' } }">로그인하기</StickerButton>
      </UiEmptyState>
    </PaperNote>

    <template v-else>
      <UiAlert v-if="store.status === 'error'" tone="danger" class="load-error">
        구매 계획을 불러오지 못했어요.
        <StickerButton size="sm" variant="ghost" @click="retry++">다시 시도</StickerButton>
      </UiAlert>

      <PaperNote v-if="nextPending" tape class="todo" aria-label="기록할 구매">
        <div>
          <strong>구매 후 기록하지 않은 계획이 {{ counts.planned }}건 있어요</strong>
          <p>{{ nextPending.marketName }} · {{ itemsLabel(nextPending) }} · 예상 {{ won(nextPending.estimatedTotal) }}. 영수증을 올리면 지출이 바로 반영돼요.</p>
        </div>
        <StickerButton :to="{ name: 'purchase-plan-detail', params: { id: nextPending.id } }">
          <UiIcon name="receipt" />구매 기록하러 가기
        </StickerButton>
      </PaperNote>

      <section class="block" aria-labelledby="summary-title">
        <MarketHeading id="summary-title" title="월별 요약">
          <label class="month">
            <span>월 선택</span>
            <select v-model="month" class="ui-control">
              <option v-for="m in months" :key="m" :value="m">{{ monthLabel(m) }}</option>
            </select>
          </label>
        </MarketHeading>
        <UiAlert v-if="summaryError" tone="danger" class="load-error">월별 요약을 불러오지 못했어요.</UiAlert>
        <div class="stats">
          <ReceiptSlip
            accent
            :label="`${Number(month.slice(5))}월 실제 지출`"
            :value="won(summary.actual)"
            :note="summary.count ? `완료된 구매 ${summary.count}건 · 실제 구매일 기준` : '이 달에 완료된 구매가 없어요'"
          />
          <ReceiptSlip
            label="예상 대비 실제"
            :value="summary.count ? gapText : '-'"
            :note="summary.count ? `완료 건의 예상액 ${won(summary.estimated)} 대비` : '완료된 구매가 생기면 계산해 드려요'"
            :class="{ 'is-saved': summary.count && gap < 0, 'is-over': summary.count && gap > 0 }"
          />
          <ReceiptSlip
            label="완료 전 계획"
            :value="`${counts.planned}건`"
            :note="counts.planned ? '구매 후 영수증으로 지출을 기록하세요' : '기록할 계획이 없어요'"
          />
        </div>
      </section>

      <section class="block" aria-labelledby="list-title">
        <MarketHeading id="list-title" title="계획 목록">
          <StickerButton :to="{ name: 'recommendations' }" size="sm"><UiIcon name="plus-lg" />새 구매 계획 세우기</StickerButton>
        </MarketHeading>
        <div class="filters" role="group" aria-label="상태 필터">
          <button v-for="option in FILTERS" :key="option.value" type="button" :aria-pressed="filter === option.value" @click="filter = option.value">
            {{ option.label }} <span>{{ counts[option.value] }}</span>
          </button>
        </div>

        <PaperNote v-if="!rows.length && store.status === 'loading'">
          <UiEmptyState title="구매 계획을 불러오는 중이에요" description="잠시만 기다려 주세요." icon="basket" />
        </PaperNote>
        <PaperNote v-else-if="!rows.length">
          <UiEmptyState
            :title="store.plans.length ? '이 상태의 계획이 없어요' : '아직 저장한 구매 계획이 없어요'"
            description="구매 추천에서 시장을 고르고 계획을 저장해 보세요."
            icon="basket"
          >
            <StickerButton size="sm" :to="{ name: 'recommendations' }">구매 추천 받기</StickerButton>
          </UiEmptyState>
        </PaperNote>

        <template v-else>
          <!-- 넓은 화면: 표 -->
          <LedgerTable class="plan-table" caption="구매 계획 목록">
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
                      <RouterLink :to="{ name: 'purchase-plan-detail', params: { id: plan.id } }" class="market" @click.stop>{{ plan.marketName }}</RouterLink>
                      <span class="items">{{ itemsLabel(plan) }}</span>
                    </div>
                  </div>
                </td>
                <td><Stamp :tone="plan.status === 'completed' ? 'leaf' : 'ink'" :dashed="plan.status !== 'completed'">{{ plan.status === 'completed' ? '완료' : '저장' }}</Stamp></td>
                <td class="num">{{ won(plan.estimatedTotal) }}</td>
                <td class="num actual">
                  <template v-if="plan.actualTotal != null">{{ won(plan.actualTotal) }}</template>
                  <StickerButton v-else size="sm" variant="ghost" :to="{ name: 'purchase-plan-detail', params: { id: plan.id } }" @click.stop>구매 기록하기</StickerButton>
                </td>
              </tr>
            </tbody>
          </LedgerTable>

          <!-- 좁은 화면: 계획마다 카드 한 장 (표를 옆으로 밀지 않아도 금액이 보인다) -->
          <ul class="plan-cards" aria-label="구매 계획 목록">
            <li v-for="plan in rows" :key="plan.id">
              <PaperNote class="pcard">
                <div class="pcard__head">
                  <div class="plan-items">
                    <IngredientThumb v-if="plan.itemNames.length" :name="plan.itemNames[0]" :size="42" />
                    <div>
                      <RouterLink :to="{ name: 'purchase-plan-detail', params: { id: plan.id } }" class="market">{{ plan.marketName }}</RouterLink>
                      <p class="items">{{ itemsLabel(plan) }} · {{ monthDay(plan.createdAt) }} 저장</p>
                    </div>
                  </div>
                  <Stamp :tone="plan.status === 'completed' ? 'leaf' : 'ink'" :dashed="plan.status !== 'completed'">{{ plan.status === 'completed' ? '완료' : '저장' }}</Stamp>
                </div>
                <dl class="pcard__money">
                  <div><dt>예상 총비용</dt><dd>{{ won(plan.estimatedTotal) }}</dd></div>
                  <div><dt>실제 지출</dt><dd>{{ plan.actualTotal != null ? won(plan.actualTotal) : '아직 기록 전' }}</dd></div>
                </dl>
                <StickerButton v-if="plan.actualTotal == null" size="sm" block :to="{ name: 'purchase-plan-detail', params: { id: plan.id } }">구매 기록하기</StickerButton>
              </PaperNote>
            </li>
          </ul>
        </template>
      </section>
    </template>
  </MarketPage>
</template>

<style scoped>
.load-error { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 16px; }
.todo { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px 24px; margin-bottom: 8px; }
.todo strong { display: block; font-family: var(--font-display); font-size: 22px; font-weight: 400; }
.todo p { margin: 4px 0 0; color: var(--ink-soft); font-size: 14px; }
.block { margin-top: 44px; }
.month { display: flex; align-items: center; gap: 10px; font-family: var(--font-note); font-size: 20px; font-weight: 700; letter-spacing: -0.03em; }
.month .ui-control { width: auto; min-width: 150px; min-height: 40px; font-family: inherit; font-size: 16px; font-weight: 400; letter-spacing: 0; }
.stats { display: grid; grid-template-columns: 1.3fr 1fr 1fr; gap: 24px; }
.is-saved :deep(.receipt-slip__value) { color: var(--leaf); }
.is-over :deep(.receipt-slip__value) { color: var(--marker); }

.filters { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 22px; }
.filters button {
  min-height: 40px; padding: 6px 16px; border: 2px dashed var(--ink-soft); border-radius: 999px;
  background: transparent; color: var(--ink); font-family: var(--font-display); font-size: 17px; cursor: pointer;
}
.filters button[aria-pressed='true'] { border: 2px solid var(--ink); background: var(--ink); color: var(--tag); }
.filters button:focus-visible { outline: 3px solid var(--leaf); outline-offset: 3px; }
.filters span { margin-inline-start: 4px; }

.row { cursor: pointer; }
.date { color: var(--ink-soft); }
.plan-items { display: flex; align-items: center; gap: 10px; min-width: 0; }
.market { display: block; color: var(--ink); font-family: var(--font-display); font-size: 19px; text-decoration: none; }
.market:hover { text-decoration: underline; }
.items { display: block; color: var(--ink-soft); font-size: 13px; }
.actual { font-weight: 800; }

.plan-cards { display: none; margin: 0; padding: 0; list-style: none; gap: 22px; }
.pcard__head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.pcard .market { font-size: 22px; }
.pcard .items { margin: 2px 0 0; }
.pcard__money { display: grid; gap: 6px; margin: 14px 0; padding-top: 12px; border-top: 2px dotted rgb(42 31 23 / 0.28); font-size: 14px; }
.pcard__money div { display: flex; justify-content: space-between; gap: 12px; }
.pcard__money dt { color: var(--ink-soft); }
.pcard__money dd { margin: 0; font-weight: 800; }

@media (max-width: 860px) { .stats { grid-template-columns: 1fr; } }
/* 표는 좁은 화면에서 옆으로 잘리므로 카드로 바꾼다 */
@media (max-width: 720px) {
  .plan-table { display: none; }
  .plan-cards { display: grid; }
}
</style>
