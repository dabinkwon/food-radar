<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { getPurchasePlans, getPurchaseSummary } from '../../api/purchases'
import { useAuthStore } from '../../stores/auth'
import MarketHeading from '../market/MarketHeading.vue'
import PaperNote from '../market/PaperNote.vue'
import ReceiptSlip from '../market/ReceiptSlip.vue'
import Stamp from '../market/Stamp.vue'
import StickerButton from '../market/StickerButton.vue'
import IngredientThumb from '../recommendation/IngredientThumb.vue'
import UiAlert from '../ui/UiAlert.vue'
import UiEmptyState from '../ui/UiEmptyState.vue'
import UiSkeleton from '../ui/UiSkeleton.vue'
import { dotted, marketLabel, todayISO, won } from '../../utils/format'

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
// 홈에서 비로그인 방문자에게는 내 구매 현황 영역을 보여 주지 않는다. 로그인은 헤더에 있다.
const visible = computed(() => props.profile || auth.isAuthenticated || auth.restoring || auth.sessionError)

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
  const requests = [getPurchaseSummary(token, month, controller.signal)]
  // 최근 계획 목록과 지난달 요약은 마이페이지에서만 쓴다. 홈은 이번 달 지출만 보여 준다.
  if (props.profile) requests.push(getPurchasePlans(token, controller.signal), getPurchaseSummary(token, previousMonth, controller.signal))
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
  if (recent?.status === 'fulfilled') plans.value = recent.value.slice(0, 3)
  else if (recent) plansError.value = true
}, { immediate: true })
</script>

<template>
  <section v-if="visible" class="overview" :class="{ 'overview--profile': profile, 'overview--home': !profile }" :aria-labelledby="profile ? undefined : 'overview-title'" :aria-label="profile ? '내 구매 현황' : undefined">
    <MarketHeading v-if="!profile" id="overview-title" title="내 구매 현황" />

    <PaperNote v-if="auth.restoring" role="status" aria-label="로그인 상태 확인 중"><UiSkeleton height="64px" /></PaperNote>
    <PaperNote v-else-if="auth.sessionError">
      <UiEmptyState title="로그인 상태를 확인하지 못했어요" icon="exclamation-circle"><StickerButton size="sm" @click="auth.restoreSession()">다시 시도</StickerButton></UiEmptyState>
    </PaperNote>
    <PaperNote v-else-if="!auth.isAuthenticated" class="guest-card">
      <div class="guest-copy"><h3>로그인하고 내 구매 현황을 확인하세요</h3><p>최근 저장한 구매 계획과 이번 달 실제 지출을 볼 수 있어요.</p></div>
      <StickerButton :to="{ name: 'login' }">로그인</StickerButton>
      <UiAlert v-if="loginError" class="login-error" tone="warning">{{ loginError }}</UiAlert>
    </PaperNote>
    <template v-else>
      <div v-if="loading" class="stats" role="status" aria-label="개인 구매 현황 조회 중">
        <PaperNote v-for="n in (profile ? 3 : 1)" :key="n" class="loading-stat"><UiSkeleton width="55%" /><UiSkeleton height="32px" /></PaperNote>
      </div>
      <div v-else-if="profile" class="stats">
        <ReceiptSlip v-if="summary" accent :label="`${monthLabel} 실제 지출`" :value="won(summary.actual_spend_krw)" />
        <UiAlert v-else-if="summaryError" tone="danger">이번 달 지출 조회 실패 <button type="button" class="retry-link" @click="retry++">다시 시도</button></UiAlert>
        <ReceiptSlip v-if="previousSummary" :label="`${previousMonthLabel} 실제 지출`" :value="won(previousSummary.actual_spend_krw)" />
        <UiAlert v-else-if="previousSummaryError" tone="danger">지난달 지출 조회 실패 <button type="button" class="retry-link" @click="retry++">다시 시도</button></UiAlert>
        <ReceiptSlip v-if="summary" label="구매 예정" :value="`${summary.pending_count}건`" />
      </div>
      <UiAlert v-else-if="summaryError" tone="danger">월별 지출을 불러오지 못했습니다. <button type="button" class="retry-link" @click="retry++">다시 시도</button></UiAlert>
      <ReceiptSlip
        v-else-if="summary"
        :label="`${monthLabel} 실제 지출`"
        :value="won(summary.actual_spend_krw)"
        accent
      >
        <template #aside>
          <div class="pending">
            <p class="pending__label">{{ summary.pending_count ? '기록 안 한 계획' : '기록할 계획' }}</p>
            <p class="pending__value">{{ summary.pending_count ? `${summary.pending_count}건` : '없음' }}</p>
            <StickerButton :to="{ name: 'purchases' }" variant="ghost" size="sm">구매 관리로 가기</StickerButton>
          </div>
        </template>
      </ReceiptSlip>

      <div v-if="profile" class="recent-plans">
        <MarketHeading title="최근 구매 계획">
          <StickerButton :to="{ name: 'purchases' }" variant="ghost" size="sm">전체 보기 <span aria-hidden="true">→</span></StickerButton>
        </MarketHeading>
        <PaperNote v-if="loading" role="status" aria-label="최근 구매 계획 조회 중"><UiSkeleton height="76px" /></PaperNote>
        <UiAlert v-else-if="plansError" tone="danger">구매 계획을 불러오지 못했습니다. <button type="button" class="retry-link" @click="retry++">다시 시도</button></UiAlert>
        <PaperNote v-else-if="!plans.length"><UiEmptyState title="저장된 구매 계획이 없어요" description="구매 계획을 저장하면 여기에 표시됩니다." icon="basket" /></PaperNote>
        <PaperNote v-else :padded="false">
          <ul class="recent-list">
            <li v-for="plan in plans" :key="plan.id">
              <RouterLink :to="{ name: 'purchase-plan-detail', params: { id: plan.id } }" class="recent-row">
                <div class="recent-list__plan">
                  <IngredientThumb v-if="plan.item_names?.length" :name="plan.item_names[0]" :size="44" />
                  <div>
                    <strong>{{ marketLabel(plan.market_name) }}</strong>
                    <small>{{ dotted(plan.created_at.slice(0, 10)) }} 저장</small>
                    <small v-if="plan.item_names?.length">{{ plan.item_names[0] }}<template v-if="plan.item_names.length > 1"> 외 {{ plan.item_names.length - 1 }}품목</template></small>
                  </div>
                </div>
                <div class="recent-list__cost">
                  <Stamp :tone="plan.status === 'completed' ? 'leaf' : 'ink'" :dashed="plan.status !== 'completed'">{{ plan.status === 'completed' ? '완료' : '저장' }}</Stamp>
                  <strong>{{ won(plan.actual_total_krw ?? plan.estimated_total_krw) }}</strong>
                </div>
              </RouterLink>
            </li>
          </ul>
        </PaperNote>
      </div>
    </template>
  </section>
</template>

<style scoped>
.guest-card { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 18px 24px; padding: 26px 30px; }
.guest-copy h3 { margin: 0; font-size: 22px; font-weight: 700; letter-spacing: -0.03em; }
.guest-copy p { margin: 6px 0 0; color: var(--ink-soft); font-size: 14px; }
.login-error { flex-basis: 100%; }
.loading-stat { display: grid; gap: 16px; min-height: 112px; }
.retry-link { padding: 0; background: none; border: 0; color: inherit; text-decoration: underline; font: inherit; font-weight: 700; cursor: pointer; }

/* 마이페이지(profile): 요약 쪽지 3장과 최근 구매 계획 목록 */
.overview--profile { min-width: 0; }
.overview--profile .stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 22px; }
/* 칸이 좁아서 금액이 두 줄로 쪼개지지 않게 글자를 줄인다 */
.overview--profile .stats :deep(.receipt-slip__value) { font-size: clamp(26px, 2.4vw, 32px); white-space: nowrap; }
.overview--profile .stats :deep(.receipt-slip__value--accent) { font-size: clamp(30px, 2.9vw, 38px); }
.overview--profile .recent-plans { margin-top: 38px; }
.overview--profile .recent-plans :deep(.market-heading) { margin-bottom: 16px; }
.overview--profile .recent-plans :deep(.market-heading__title) { font-size: 26px; }
.recent-list { list-style: none; margin: 0; padding: 0; }
.recent-list li + li { border-top: 1px solid var(--calm-line, rgb(34 30 26 / 0.13)); }
.recent-row { display: flex; gap: 16px; align-items: center; justify-content: space-between; padding: 16px 22px; color: inherit; text-decoration: none; transition: background 0.12s; }
.recent-row:hover { background: rgb(255 255 255 / 0.6); }
.recent-row:focus-visible { outline: 2px solid var(--calm-button, #31492a); outline-offset: -2px; }
.recent-row strong { font-size: 17px; font-weight: 700; }
.recent-row small { display: block; color: var(--ink-soft); font-size: 12px; }
.recent-list__plan { display: flex; align-items: center; gap: 10px; min-width: 0; }
.recent-list__cost { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; justify-content: end; text-align: right; }
.recent-list__cost strong { font-family: inherit; font-size: 16px; font-weight: 800; }
@media (max-width: 600px) { .overview--profile .stats { grid-template-columns: 1fr; } }

/* 홈 전용 여백. 나머지 모양은 components/market/ 의 공통 컴포넌트가 가진다. */
.overview--home { margin-top: clamp(40px, 5vw, 64px); }
.pending { display: grid; justify-items: start; gap: 4px; }
.pending__label { margin: 0; color: var(--ink-soft); font-size: 15px; }
.pending__value { margin: 0 0 14px; font-size: 32px; font-weight: 700; letter-spacing: -0.03em; line-height: 1.1; }
</style>
