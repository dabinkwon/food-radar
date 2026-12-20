<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { getPurchasePlans, getPurchaseSummary } from '../../api/purchases'
import { useAuthStore } from '../../stores/auth'
import PlanStatusBadge from '../purchase/PlanStatusBadge.vue'
import UiAlert from '../ui/UiAlert.vue'
import UiButton from '../ui/UiButton.vue'
import UiCard from '../ui/UiCard.vue'
import UiEmptyState from '../ui/UiEmptyState.vue'
import UiField from '../ui/UiField.vue'
import UiSkeleton from '../ui/UiSkeleton.vue'
import UiStat from '../ui/UiStat.vue'
import UiTable from '../ui/UiTable.vue'
import { dotted, todayISO, won } from '../../utils/format'

const auth = useAuthStore()
const router = useRouter()
const month = todayISO().slice(0, 7)
const monthLabel = `${month.slice(0, 4)}년 ${Number(month.slice(5))}월`
const summary = ref(null)
const plans = ref([])
const loading = ref(false)
const summaryError = ref(false)
const plansError = ref(false)
const retry = ref(0)

const username = ref('')
const password = ref('')
const loginLoading = ref(false)
const loginError = ref('')

watch([() => auth.token, () => auth.account?.id, retry], async ([token, accountId], _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  // 사용자 변경·로그아웃 시 이전 구매 정보를 즉시 비운다.
  summary.value = null
  plans.value = []
  summaryError.value = false
  plansError.value = false
  loading.value = Boolean(token && accountId)
  if (!token || !accountId) return

  const [monthly, recent] = await Promise.allSettled([
    getPurchaseSummary(token, month, controller.signal),
    getPurchasePlans(token, controller.signal),
  ])
  if (controller.signal.aborted) return
  loading.value = false
  if ([monthly, recent].some(result => result.status === 'rejected' && [401, 403].includes(result.reason.response?.status))) {
    auth.clearSession()
    loginError.value = '로그인 상태가 만료되었습니다. 다시 로그인해 주세요.'
    return
  }

  if (monthly.status === 'fulfilled') summary.value = monthly.value
  else summaryError.value = true
  if (recent.status === 'fulfilled') plans.value = recent.value.slice(0, 3)
  else plansError.value = true
}, { immediate: true })

async function submitLogin() {
  loginLoading.value = true
  loginError.value = ''
  try {
    await auth.login({ username: username.value.trim(), password: password.value })
    username.value = ''
    password.value = ''
  } catch (error) {
    loginError.value = error.response?.status === 400
      ? '아이디 또는 비밀번호를 확인해 주세요.' : '로그인 요청을 처리하지 못했습니다. 다시 시도해 주세요.'
  } finally {
    loginLoading.value = false
  }
}
</script>

<template>
  <section class="overview" aria-labelledby="overview-title">
    <header class="section-heading">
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
      <UiButton v-if="router.hasRoute('login')" :to="{ name: 'login' }">로그인</UiButton>
      <form v-else class="login-form" @submit.prevent="submitLogin">
        <UiField label="아이디" v-slot="{ controlAttrs }"><input v-model="username" v-bind="controlAttrs" autocomplete="username" required :disabled="loginLoading"></UiField>
        <UiField label="비밀번호" v-slot="{ controlAttrs }"><input v-model="password" v-bind="controlAttrs" type="password" autocomplete="current-password" required :disabled="loginLoading"></UiField>
        <UiButton type="submit" :loading="loginLoading">로그인</UiButton>
        <p v-if="loginError" class="login-error" role="alert">{{ loginError }}</p>
      </form>
    </UiCard>
    <template v-else>
      <div v-if="loading" class="stats" role="status" aria-label="개인 구매 현황 조회 중">
        <UiCard v-for="n in 3" :key="n" class="loading-stat"><UiSkeleton width="55%" /><UiSkeleton height="32px" /></UiCard>
      </div>
      <UiAlert v-else-if="summaryError" tone="danger">월별 지출을 불러오지 못했습니다. <button type="button" class="retry-link" @click="retry++">다시 시도</button></UiAlert>
      <div v-else-if="summary" class="stats">
        <UiStat tone="primary" label="이번 달 실제 지출" :value="won(summary.actual_spend_krw)" :note="`${monthLabel} · 실제 구매일 기준`" icon="wallet2" />
        <UiStat label="이번 달 구매 완료" :value="`${summary.completed_count}건`" :note="`완료 건 예상액 ${won(summary.estimated_spend_krw)}`" icon="check-circle" />
        <UiStat label="구매 예정" :value="`${summary.pending_count}건`" note="저장된 미완료 계획 전체" icon="basket" />
      </div>

      <div class="recent-plans">
        <h3>최근 구매 계획</h3>
        <UiCard v-if="loading" role="status" aria-label="최근 구매 계획 조회 중"><UiSkeleton height="76px" /></UiCard>
        <UiAlert v-else-if="plansError" tone="danger">구매 계획을 불러오지 못했습니다. <button type="button" class="retry-link" @click="retry++">다시 시도</button></UiAlert>
        <UiCard v-else-if="!plans.length"><UiEmptyState title="저장된 구매 계획이 없어요" description="구매 계획을 저장하면 여기에 표시됩니다." icon="basket" /></UiCard>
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
.login-form { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)) auto; gap: 12px; align-items: end; flex: 1 1 500px; max-width: 100%; }
.login-form :deep(.ui-button) { min-height: 46px; }
.login-error { grid-column: 1 / -1; color: var(--color-danger); margin: 0; font-size: 14px; }
.stats { display: grid; grid-template-columns: 1.25fr 1fr 1fr; gap: 16px; }
.loading-stat { display: grid; gap: 16px; min-height: 112px; }
.recent-plans { margin-top: 22px; }
.recent-plans h3 { font-size: 18px; margin: 0 0 12px; }
.recent-plans small { display: block; color: var(--color-muted); font-size: 12px; }
.retry-link { padding: 0; background: none; border: 0; color: inherit; text-decoration: underline; font: inherit; font-weight: 700; cursor: pointer; }
@media (max-width: 760px) { .stats { grid-template-columns: 1fr; } }
@media (max-width: 540px) { .login-form { grid-template-columns: minmax(0, 1fr); } }
</style>
