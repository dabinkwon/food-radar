<script setup>
import { ref, watch } from 'vue'
import { getPurchasePlans, getPurchaseSummary } from '../../api/purchases'
import { useAuthStore } from '../../stores/auth'
import PlanStatusBadge from '../purchase/PlanStatusBadge.vue'
import UiAlert from '../ui/UiAlert.vue'
import UiButton from '../ui/UiButton.vue'
import UiCard from '../ui/UiCard.vue'
import UiEmptyState from '../ui/UiEmptyState.vue'
import UiSkeleton from '../ui/UiSkeleton.vue'
import UiStat from '../ui/UiStat.vue'
import UiTable from '../ui/UiTable.vue'
import { dotted, todayISO, won } from '../../utils/format'

const props = defineProps({ profile: Boolean })
const auth = useAuthStore()
const now = new Date()
const month = todayISO(now).slice(0, 7)
const previousMonth = todayISO(new Date(now.getFullYear(), now.getMonth() - 1, 1)).slice(0, 7)
const monthLabel = `${month.slice(0, 4)}년 ${Number(month.slice(5))}월`
const previousMonthLabel = `${previousMonth.slice(0, 4)}년 ${Number(previousMonth.slice(5))}월`
const summary = ref(null)
const previousSummary = ref(null)
const plans = ref([])
const loading = ref(false)
const summaryError = ref(false)
const previousSummaryError = ref(false)
const plansError = ref(false)
const retry = ref(0)

const loginError = ref('')

watch([() => auth.token, () => auth.account?.id, retry], async ([token, accountId], _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  // 사용자 변경·로그아웃 시 이전 구매 정보를 즉시 비운다.
  summary.value = null
  previousSummary.value = null
  plans.value = []
  summaryError.value = false
  previousSummaryError.value = false
  plansError.value = false
  loading.value = Boolean(token && accountId)
  if (!token || !accountId) return

  loginError.value = ''
  const requests = [
    getPurchaseSummary(token, month, controller.signal),
    getPurchasePlans(token, controller.signal),
  ]
  if (props.profile) requests.push(getPurchaseSummary(token, previousMonth, controller.signal))
  const results = await Promise.allSettled(requests)
  const [monthly, recent, previous] = results
  if (controller.signal.aborted) return
  loading.value = false
  if (results.some(result => result.status === 'rejected' && [401, 403].includes(result.reason.response?.status))) {
    auth.clearSession()
    loginError.value = '로그인 상태가 만료되었습니다. 다시 로그인해 주세요.'
    return
  }

  if (monthly.status === 'fulfilled') summary.value = monthly.value
  else summaryError.value = true
  if (previous?.status === 'fulfilled') previousSummary.value = previous.value
  else if (previous) previousSummaryError.value = true
  if (recent.status === 'fulfilled') plans.value = recent.value.slice(0, 3)
  else plansError.value = true
}, { immediate: true })
</script>

<template>
  <section class="overview" :class="{ 'overview--profile': profile }" :aria-labelledby="profile ? undefined : 'overview-title'" :aria-label="profile ? '내 구매 현황' : undefined">
    <header v-if="!profile" class="section-heading">
      <div>
        <h2 id="overview-title">내 구매 현황</h2>
        <p v-if="auth.isAuthenticated">{{ auth.account.nickname || auth.account.username }}님의 {{ monthLabel }} 구매 현황</p>
      </div>
    </header>

    <UiCard v-if="auth.restoring" role="status" aria-label="로그인 상태 확인 중"><UiSkeleton height="64px" /></UiCard>
    <UiCard v-else-if="auth.sessionError">
      <UiEmptyState title="로그인 상태를 확인하지 못했어요" icon="exclamation-circle"><UiButton @click="auth.restoreSession()">다시 시도</UiButton></UiEmptyState>
    </UiCard>
    <UiCard v-else-if="!auth.isAuthenticated" class="guest-card">
      <div class="guest-copy"><h3>로그인하고 내 구매 현황을 확인하세요</h3><p>최근 저장한 구매 계획과 이번 달 실제 지출을 볼 수 있어요.</p></div>
      <UiButton :to="{ name: 'login' }">로그인</UiButton>
      <UiAlert v-if="loginError" class="login-error" tone="warning">{{ loginError }}</UiAlert>
    </UiCard>
    <template v-else>
      <div v-if="loading" class="stats" role="status" aria-label="개인 구매 현황 조회 중">
        <UiCard v-for="n in 3" :key="n" class="loading-stat"><UiSkeleton width="55%" /><UiSkeleton height="32px" /></UiCard>
      </div>
      <div v-else-if="profile" class="stats">
        <UiStat v-if="summary" tone="primary" :label="`${monthLabel} 실제 지출`" :value="won(summary.actual_spend_krw)" icon="wallet2" />
        <UiAlert v-else-if="summaryError" tone="danger">이번 달 지출 조회 실패 <button type="button" class="retry-link" @click="retry++">다시 시도</button></UiAlert>
        <UiStat v-if="previousSummary" :label="`${previousMonthLabel} 실제 지출`" :value="won(previousSummary.actual_spend_krw)" icon="wallet2" />
        <UiAlert v-else-if="previousSummaryError" tone="danger">지난달 지출 조회 실패 <button type="button" class="retry-link" @click="retry++">다시 시도</button></UiAlert>
        <UiStat v-if="summary" label="구매 예정" :value="`${summary.pending_count}건`" icon="basket" />
      </div>
      <UiAlert v-else-if="summaryError" tone="danger">월별 지출을 불러오지 못했습니다. <button type="button" class="retry-link" @click="retry++">다시 시도</button></UiAlert>
      <div v-else-if="summary" class="stats">
        <UiStat tone="primary" label="이번 달 실제 지출" :value="won(summary.actual_spend_krw)" :note="`${monthLabel} · 실제 구매일 기준`" icon="wallet2" />
        <UiStat label="이번 달 구매 완료" :value="`${summary.completed_count}건`" :note="`완료 건 예상액 ${won(summary.estimated_spend_krw)}`" icon="check-circle" />
        <UiStat label="구매 예정" :value="`${summary.pending_count}건`" note="저장된 미완료 계획 전체" icon="basket" />
      </div>

      <div class="recent-plans">
        <div class="recent-heading">
          <h3>최근 구매 계획</h3>
          <UiButton v-if="profile" :to="{ name: 'purchases' }" variant="ghost" size="small">전체 보기 →</UiButton>
        </div>
        <UiCard v-if="loading" role="status" aria-label="최근 구매 계획 조회 중"><UiSkeleton height="76px" /></UiCard>
        <UiAlert v-else-if="plansError" tone="danger">구매 계획을 불러오지 못했습니다. <button type="button" class="retry-link" @click="retry++">다시 시도</button></UiAlert>
        <UiCard v-else-if="!plans.length"><UiEmptyState title="저장된 구매 계획이 없어요" description="구매 계획을 저장하면 여기에 표시됩니다." icon="basket" /></UiCard>
        <UiCard v-else-if="profile">
          <ul class="recent-list">
            <li v-for="plan in plans" :key="plan.id">
              <div><strong>{{ plan.market_name }}</strong><small>{{ dotted(plan.created_at.slice(0, 10)) }} 저장</small></div>
              <div class="recent-list__cost">
                <PlanStatusBadge :status="plan.status" />
                <strong>{{ won(plan.actual_total_krw ?? plan.estimated_total_krw) }}</strong>
              </div>
            </li>
          </ul>
        </UiCard>
        <UiTable v-else caption="최근 구매 계획">
          <thead><tr><th scope="col">시장</th><th scope="col">저장일</th><th scope="col">상태</th><th scope="col" class="num">예상 총비용</th><th scope="col" class="num">실제 지출</th></tr></thead>
          <tbody>
            <tr v-for="plan in plans" :key="plan.id">
              <th scope="row">{{ plan.market_name }}</th>
              <td>{{ dotted(plan.created_at.slice(0, 10)) }}</td>
              <td><PlanStatusBadge :status="plan.status" /></td>
              <td class="num">{{ won(plan.estimated_total_krw) }}</td>
              <td class="num">{{ plan.actual_total_krw == null ? '—' : won(plan.actual_total_krw) }} <small v-if="plan.purchased_at">{{ dotted(plan.purchased_at) }}</small></td>
            </tr>
          </tbody>
        </UiTable>
      </div>
    </template>
  </section>
</template>

<style scoped>
.overview { margin-top: 38px; }
.section-heading { margin-bottom: 14px; }
.section-heading h2 { margin: 0; font-size: 22px; letter-spacing: -.025em; }
.section-heading p { margin: 4px 0 0; color: var(--color-muted); font-size: 14px; }
.guest-card { display: flex; flex-wrap: wrap; align-items: end; justify-content: space-between; gap: 24px; }
.guest-copy h3 { margin: 0; font-size: 19px; letter-spacing: -.025em; }
.guest-copy p { margin: 6px 0 0; color: var(--color-muted); font-size: 14px; }
.login-error { flex-basis: 100%; }
.stats { display: grid; grid-template-columns: 1.25fr 1fr 1fr; gap: 16px; }
.loading-stat { display: grid; gap: 16px; min-height: 112px; }
.recent-plans { margin-top: 22px; }
.recent-plans h3 { font-size: 18px; margin: 0 0 12px; }
.recent-heading { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.recent-heading h3 { margin: 0; }
.overview--profile { margin-top: 0; min-width: 0; }
.overview--profile .stats { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.overview--profile .stats :deep(.ui-stat) { padding: 20px; }
.overview--profile .stats :deep(.ui-stat__icon) { display: none; }
.overview--profile .stats :deep(.ui-stat__value) { overflow-wrap: anywhere; }
.recent-list { list-style: none; margin: 0; padding: 0; }
.recent-list li { display: flex; gap: 16px; align-items: center; justify-content: space-between; padding-block: 16px; border-bottom: 1px solid var(--color-border); }
.recent-list li:first-child { padding-top: 0; }
.recent-list li:last-child { padding-bottom: 0; border-bottom: 0; }
.recent-list__cost { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; justify-content: end; text-align: right; }
.recent-plans small { display: block; color: var(--color-muted); font-size: 12px; }
.retry-link { padding: 0; background: none; border: 0; color: inherit; text-decoration: underline; font: inherit; font-weight: 700; cursor: pointer; }
@media (max-width: 760px) { .stats { grid-template-columns: 1fr; } }
@media (max-width: 600px) { .overview--profile .stats { grid-template-columns: 1fr; } }
</style>
