<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import IngredientLine from '../components/recommendation/IngredientLine.vue'
import MoneyInput from '../components/recommendation/MoneyInput.vue'
import LedgerTable from '../components/market/LedgerTable.vue'
import MarketHeading from '../components/market/MarketHeading.vue'
import MarketPage from '../components/market/MarketPage.vue'
import PaperNote from '../components/market/PaperNote.vue'
import Stamp from '../components/market/Stamp.vue'
import StickerButton from '../components/market/StickerButton.vue'
import ReceiptUploader from '../components/purchase/ReceiptUploader.vue'
import UiBreadcrumb from '../components/ui/UiBreadcrumb.vue'
import UiConfirmDialog from '../components/ui/UiConfirmDialog.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiField from '../components/ui/UiField.vue'
import UiIcon from '../components/ui/UiIcon.vue'
import { useAuthStore } from '../stores/auth'
import { usePurchaseStore } from '../stores/purchases'
import { useToastStore } from '../stores/toast'
import { apiErrorMessage } from '../utils/errors'
import { dotted, spendGap, todayISO, won } from '../utils/format'
import { MIN_SHORT_SIDE, receiptWarnings, shortSide } from '../utils/receipt'

const props = defineProps({ id: { type: [String, Number], required: true } })

const router = useRouter()
const auth = useAuthStore()
const store = usePurchaseStore()
const toast = useToastStore()

// 계획은 서버에서 받아 온다. state: loading | ready | notfound | error | login
const plan = ref(null)
const state = ref('loading')
const retry = ref(0)
const done = computed(() => plan.value?.status === 'completed')
const today = todayISO()

// 입력값: 영수증을 읽으면 채워지고, 사용자가 고칠 수 있다.
const purchasedAt = ref(today)
const actualTotal = ref(null)
const submitted = ref(false)
const saving = ref(false)

// 영수증: state는 idle | reading | read | failed. 사진은 미리보기로만 쓰고 서버에 저장하지 않는다.
const MAX_BYTES = 5 * 1024 * 1024
const blankReceipt = () => ({ state: 'idle', name: '', preview: '', error: '', storeName: '', items: [], dateRead: false })
const receipt = ref(blankReceipt())
const readTotal = computed(() => receipt.value.items.reduce((sum, item) => sum + item.amount, 0))

function clearPreview() {
  if (receipt.value.preview) URL.revokeObjectURL(receipt.value.preview)
}
onBeforeUnmount(clearPreview)

watch([() => props.id, () => auth.isAuthenticated, () => auth.account?.id, () => auth.restoring, retry], async ([id, loggedIn, , restoring], _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  clearPreview()
  receipt.value = blankReceipt()
  submitted.value = false
  plan.value = null
  if (!loggedIn) {
    state.value = restoring ? 'loading' : 'login'
    return
  }
  state.value = 'loading'
  try {
    const loaded = await store.loadPlan(id, controller.signal)
    if (controller.signal.aborted) return
    plan.value = loaded
    purchasedAt.value = loaded.purchasedAt ?? today
    actualTotal.value = loaded.actualTotal
    state.value = 'ready'
  } catch (error) {
    if (controller.signal.aborted) return
    state.value = error.response?.status === 404 ? 'notfound' : 'error'
  }
}, { immediate: true })

function failReceipt(file, error) {
  receipt.value = { ...blankReceipt(), state: 'failed', name: file.name, error }
}

const RECEIPT_ERRORS = {
  413: '사진이 5MB보다 커요. 더 작은 사진을 올리거나 직접 입력해 주세요.',
  415: 'JPG 또는 PNG 사진만 올릴 수 있어요. 아래에 직접 입력해 주세요.',
  422: '영수증에서 총액을 찾지 못했어요. 더 선명한 사진을 올리거나 아래에 직접 입력해 주세요.',
  502: '영수증 분석 서비스에 연결하지 못했어요. 잠시 후 다시 올리거나 아래에 직접 입력해 주세요.',
}

async function upload(file) {
  clearPreview()
  if (!['image/jpeg', 'image/png'].includes(file.type)) return failReceipt(file, RECEIPT_ERRORS[415])
  if (file.size > MAX_BYTES) return failReceipt(file, RECEIPT_ERRORS[413])

  // 너무 작은 사진은 글씨가 뭉개져 숫자를 잘못 읽기 쉬워서 AI에 보내지 않는다.
  const side = await shortSide(file)
  if (side !== null && side < MIN_SHORT_SIDE) {
    return failReceipt(file, '사진 해상도가 너무 낮아서 글씨를 정확히 읽기 어려워요. 영수증을 가까이서 더 크게 찍어 올리거나 직접 입력해 주세요.')
  }

  const planId = plan.value.id
  receipt.value = { ...blankReceipt(), state: 'reading', name: file.name, preview: URL.createObjectURL(file) }
  try {
    const read = await store.readReceipt(planId, file)
    if (plan.value?.id !== planId) return
    receipt.value.storeName = read.storeName
    receipt.value.items = read.items
    receipt.value.dateRead = Boolean(read.purchasedAt)
    receipt.value.state = 'read'
    if (read.purchasedAt) purchasedAt.value = read.purchasedAt // 못 읽었으면 지금 값을 그대로 둔다.
    actualTotal.value = read.total
  } catch (error) {
    if (plan.value?.id !== planId) return
    receipt.value.state = 'failed'
    receipt.value.error = RECEIPT_ERRORS[error.response?.status] ?? '영수증을 읽지 못했어요. 아래에 직접 입력해 주세요.'
  }
}
// AI가 읽은 값이 의심스러운지 입력칸의 현재 값으로 살핀다. 사용자가 고치면 사라진다.
const warnings = computed(() => (
  receipt.value.state === 'read'
    ? receiptWarnings({ date: purchasedAt.value, total: actualTotal.value, dateRead: receipt.value.dateRead }, plan.value)
    : []
))
const totalMismatch = computed(() => receipt.value.state === 'read' && actualTotal.value > 0 && actualTotal.value !== readTotal.value)

const errors = computed(() => ({
  date: !purchasedAt.value ? '구매일을 입력해 주세요.' : purchasedAt.value > today ? '오늘 이후 날짜는 쓸 수 없어요.' : '',
  total: !(actualTotal.value > 0) ? '실제 지출을 입력해 주세요.' : '',
}))
const gap = computed(() => (plan.value && actualTotal.value > 0 ? spendGap(actualTotal.value, plan.value.estimatedTotal) : null))
const doneGap = computed(() => (done.value ? spendGap(plan.value.actualTotal, plan.value.estimatedTotal) : null))

async function save() {
  submitted.value = true
  if (errors.value.date || errors.value.total || saving.value) return
  saving.value = true
  try {
    await store.complete(plan.value.id, { purchasedAt: purchasedAt.value, actualTotal: actualTotal.value })
    plan.value = await store.loadPlan(plan.value.id)
    toast.success('구매 완료로 저장했어요. 구매 관리에 반영됐어요.')
  } catch (error) {
    toast.error(apiErrorMessage(error, '구매 완료로 저장하지 못했어요. 잠시 후 다시 시도해 주세요.'))
  } finally {
    saving.value = false
  }
}

// 삭제는 확인 모달을 거친다. 완료한 계획도 지울 수 있다.
const confirmingDelete = ref(false)
const deleting = ref(false)
async function removePlan() {
  if (deleting.value) return
  deleting.value = true
  try {
    await store.remove(plan.value.id)
    toast.success(done.value ? '구매 완료 기록을 삭제했어요.' : '구매 계획을 삭제했어요.')
    router.replace({ name: 'purchases' })
  } catch (error) {
    toast.error(apiErrorMessage(error, done.value ? '구매 완료 기록을 삭제하지 못했어요. 잠시 후 다시 시도해 주세요.' : '구매 계획을 삭제하지 못했어요. 잠시 후 다시 시도해 주세요.'))
    confirmingDelete.value = false
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <MarketPage calm>
    <PaperNote v-if="state === 'loading'">
      <UiEmptyState title="구매 계획을 불러오는 중이에요" description="잠시만 기다려 주세요." icon="basket" />
    </PaperNote>
    <PaperNote v-else-if="state === 'login'">
      <UiEmptyState title="로그인이 필요해요" description="구매 계획은 내 계정에서만 볼 수 있어요. 로그인해 주세요." icon="basket">
        <StickerButton size="sm" :to="{ name: 'login', query: { redirect: `/purchase-plans/${id}` } }">로그인하기</StickerButton>
      </UiEmptyState>
    </PaperNote>
    <PaperNote v-else-if="state === 'error'">
      <UiEmptyState title="구매 계획을 불러오지 못했어요" description="잠시 후 다시 시도해 주세요." icon="search">
        <StickerButton size="sm" @click="retry++">다시 시도</StickerButton>
      </UiEmptyState>
    </PaperNote>
    <PaperNote v-else-if="state === 'notfound'">
      <UiEmptyState title="구매 계획을 찾을 수 없어요" description="삭제됐거나 내 계획이 아닐 수 있어요." icon="search">
        <StickerButton size="sm" :to="{ name: 'purchases' }">구매 관리로 돌아가기</StickerButton>
      </UiEmptyState>
    </PaperNote>

    <template v-else>
      <UiBreadcrumb :items="[{ label: '구매 관리', to: { name: 'purchases' } }, { label: '계획 상세' }]" />
      <header class="banner">
        <div>
          <h1>{{ plan.marketName }} 구매 계획</h1>
          <p class="lead">{{ dotted(plan.surveyDate) }} {{ plan.channel === 'retail' ? '소매' : '도매' }} · {{ plan.regionName }} · {{ plan.budget ? `예산 ${won(plan.budget)}` : '예산 제한 없음' }}</p>
        </div>
        <div class="banner__side">
          <Stamp :tone="done ? 'leaf' : 'ink'" :dashed="!done">{{ done ? '완료' : '저장' }}</Stamp>
          <StickerButton :to="{ name: 'purchases' }" variant="ghost" size="sm"><UiIcon name="arrow-left" />구매 관리</StickerButton>
        </div>
      </header>

      <div class="layout">
        <section aria-labelledby="detail-title">
          <MarketHeading id="detail-title" title="저장 당시 내역" note="단가는 저장한 날의 값이라 이후 시세가 바뀌어도 그대로예요." />
          <LedgerTable caption="저장 당시 품목별 수량, 단가와 금액">
            <thead>
              <tr>
                <th scope="col">품목</th>
                <th scope="col" class="num">수량</th>
                <th scope="col" class="num">kg당 단가</th>
                <th scope="col" class="num">금액</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in plan.items" :key="row.variantId">
                <th scope="row" class="item-cell">
                  <IngredientLine :name="row.name" :image="row.image" :tone="row.tone" :size="40" :sub="row.variantLabel" />
                </th>
                <td class="num">{{ row.kg }}kg</td>
                <td class="num muted">{{ won(row.pricePerKg) }}</td>
                <td class="num strong">{{ won(row.subtotal) }}</td>
              </tr>
              <tr class="sum">
                <th scope="row" colspan="3">식자재 합계</th>
                <td class="num strong">{{ won(plan.estimatedSubtotal) }}</td>
              </tr>
              <tr class="sum">
                <th scope="row" colspan="3">예상 운송비</th>
                <td class="num strong">{{ won(plan.estimatedTransport) }}</td>
              </tr>
              <tr class="grand-row">
                <th scope="row" colspan="3">예상 총비용</th>
                <td class="num grand">{{ won(plan.estimatedTotal) }}</td>
              </tr>
            </tbody>
          </LedgerTable>
        </section>

        <aside aria-labelledby="record-title">
          <PaperNote class="record">
            <h2 id="record-title">구매 완료 기록</h2>

            <template v-if="done">
              <dl class="record-list">
                <div><dt>구매일</dt><dd>{{ dotted(plan.purchasedAt) }}</dd></div>
                <div><dt>예상 총비용</dt><dd>{{ won(plan.estimatedTotal) }}</dd></div>
                <div class="record-list__diff"><dt>예상 대비</dt><dd :class="{ 'is-over': doneGap.over }">{{ doneGap.text }}</dd></div>
                <div class="record-list__total"><dt>실제 총지출</dt><dd>{{ won(plan.actualTotal) }}</dd></div>
              </dl>
              <p class="note">완료한 계획은 내역을 수정할 수 없어요. 잘못 기록했다면 삭제하고 다시 만들 수 있어요.</p>
              <div class="next">
                <StickerButton :to="{ name: 'recommendations' }" variant="ghost" block>다음 구매 계획 세우기</StickerButton>
              </div>
            </template>

            <form v-else novalidate @submit.prevent="save">
              <ReceiptUploader :receipt="receipt" :read-total="readTotal" :mismatch="totalMismatch" :warnings="warnings" @file="upload" />

              <div class="fields">
                <UiField label="실제 구매일" :error="submitted ? errors.date : ''" v-slot="{ controlAttrs }">
                  <input v-bind="controlAttrs" v-model="purchasedAt" type="date" :max="today">
                </UiField>
                <UiField label="실제 총지출" :error="submitted ? errors.total : ''" v-slot="{ controlAttrs }">
                  <MoneyInput v-model="actualTotal" :control-attrs="controlAttrs" :invalid="submitted && !!errors.total" :placeholder="`예상 ${plan.estimatedTotal.toLocaleString('ko-KR')}`" />
                </UiField>
              </div>

              <p v-if="gap" class="diff" :class="{ 'is-over': gap.over }" aria-live="polite">
                <span>예상 대비</span><strong>{{ gap.text }}</strong>
              </p>

              <StickerButton type="submit" block :disabled="receipt.state === 'reading' || saving">{{ saving ? '저장하는 중…' : '구매 완료로 저장' }}</StickerButton>
              <p class="note">영수증 사진은 서버에 저장하지 않아요. 완료 후에는 내역을 수정할 수 없어요.</p>
              <StickerButton :to="{ name: 'purchases' }" variant="ghost" size="sm" block class="later">나중에 기록할게요</StickerButton>
            </form>

            <div class="delete">
              <button type="button" class="delete__open" @click="confirmingDelete = true"><UiIcon name="trash" />{{ done ? '구매 완료 기록 삭제' : '구매 계획 삭제' }}</button>
            </div>
          </PaperNote>
        </aside>
      </div>
    </template>

    <UiConfirmDialog
      :open="confirmingDelete"
      :title="done ? '구매 완료 기록을 삭제할까요?' : '이 구매 계획을 삭제할까요?'"
      :description="done
        ? `${plan.marketName} 구매 계획과 기록한 실제 지출 ${won(plan.actualTotal)}이 함께 사라지고, 월별 지출 합계에서도 빠져요. 삭제하면 되돌릴 수 없어요.`
        : '저장한 구매 계획이 사라지고, 삭제하면 되돌릴 수 없어요.'"
      confirm-label="삭제하기"
      :busy="deleting"
      @confirm="removePlan"
      @cancel="confirmingDelete = false"
    />
  </MarketPage>
</template>

<style scoped>
.banner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 16px 24px;
  margin: 0 0 clamp(24px, 3vw, 36px);
  padding: clamp(26px, 3.6vw, 44px) clamp(24px, 4vw, 56px);
  border-radius: 28px;
  background: var(--calm-tint);
}
h1 { margin: 0; font-size: clamp(28px, 3.8vw, 44px); font-weight: 800; line-height: 1.2; letter-spacing: -0.04em; }
.lead { margin: 10px 0 0; color: var(--ink-soft); font-size: clamp(14px, 1.3vw, 16px); }
.banner__side { display: flex; align-items: center; gap: 12px; }

.layout { display: grid; grid-template-columns: minmax(0, 1fr) 380px; gap: 24px; align-items: start; }
.layout section :deep(.market-heading) { margin-bottom: 16px; }
.item-cell :deep(small) { font-family: inherit; }
.muted { color: var(--ink-soft); }
.strong { font-weight: 800; }
.sum th { font-weight: 400; color: var(--ink-soft); }
.grand-row th, .grand-row td { padding-block: 18px; border-top: 1px solid rgb(34 30 26 / 0.3); }
.grand { color: var(--calm-button); font-size: 24px; font-weight: 800; letter-spacing: -0.03em; }

.record { position: sticky; top: calc(var(--header-height) + 16px); padding: clamp(20px, 2.4vw, 28px); }
.record h2 { margin: 0 0 18px; font-size: 22px; font-weight: 700; letter-spacing: -0.03em; }
.fields { display: grid; gap: 14px; margin-block: 20px 14px; }
.diff {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  margin: 0 0 16px; padding: 10px 18px; border-radius: 999px; background: #fff; font-size: 14px;
}
.diff span { color: var(--ink-soft); }
.diff strong { color: var(--calm-button); }
.diff.is-over strong { color: var(--marker-ink); }
.record-list { margin: 0; }
.record-list > div { display: flex; align-items: baseline; justify-content: space-between; gap: 16px; padding-block: 12px; border-top: 1px solid rgb(34 30 26 / 0.15); }
.record-list dt { color: var(--ink-soft); font-size: 14px; }
.record-list dd { margin: 0; font-size: 15px; font-weight: 600; }
.record-list__diff dd { color: var(--calm-button); }
.record-list__diff dd.is-over { color: var(--marker-ink); }
/* 맨 아래 한 줄만 크게: 실제로 쓴 금액이 이 상자의 결론이다 */
.record-list__total { padding-block: 16px 14px !important; border-top: 2px solid var(--calm-ink) !important; }
.record-list__total dt { color: var(--calm-ink); font-size: 15px; font-weight: 700; }
.record-list__total dd { font-size: 26px; font-weight: 800; letter-spacing: -0.03em; }
.note { margin: 14px 0 0; color: var(--ink-soft); font-size: 13px; }
.next { display: grid; gap: 12px; margin-top: 20px; }
.later { margin-top: 14px; }
.delete { margin-top: 18px; padding-top: 14px; border-top: 1px solid rgb(34 30 26 / 0.15); text-align: center; }
.delete__open { display: inline-flex; align-items: center; gap: 6px; padding: 6px 4px; border: 0; background: none; color: var(--marker-ink); font: inherit; font-size: 14px; font-weight: 600; cursor: pointer; }
.delete__open:hover { text-decoration: underline; text-underline-offset: 3px; }
.delete__open:focus-visible { outline: 2px solid var(--calm-button); outline-offset: 3px; border-radius: 4px; }

@media (max-width: 960px) {
  .layout { grid-template-columns: minmax(0, 1fr); }
  .record { position: static; }
}
/* 좁은 화면에서도 4열 표가 한 화면에 들어오도록 썸네일과 글자를 줄인다 */
@media (max-width: 640px) {
  .grand { font-size: 20px; }
  .item-cell :deep(.thumb) { width: 30px; height: 30px; font-size: 14px; }
  .item-cell :deep(.line) { gap: 8px; }
  .layout section :deep(.ledger th), .layout section :deep(.ledger td) { padding-inline: 8px; font-size: 14px; }
}
</style>
