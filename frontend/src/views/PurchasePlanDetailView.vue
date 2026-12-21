<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import IngredientLine from '../components/recommendation/IngredientLine.vue'
import MoneyInput from '../components/recommendation/MoneyInput.vue'
import LedgerTable from '../components/market/LedgerTable.vue'
import MarketHeading from '../components/market/MarketHeading.vue'
import MarketPage from '../components/market/MarketPage.vue'
import PaperNote from '../components/market/PaperNote.vue'
import ReceiptSlip from '../components/market/ReceiptSlip.vue'
import Stamp from '../components/market/Stamp.vue'
import StickerButton from '../components/market/StickerButton.vue'
import ReceiptUploader from '../components/purchase/ReceiptUploader.vue'
import UiBreadcrumb from '../components/ui/UiBreadcrumb.vue'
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
</script>

<template>
  <MarketPage>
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
      <MarketHeading
        level="h1"
        :title="`${plan.marketName} 구매 계획`"
        :note="`${dotted(plan.surveyDate)} ${plan.channel === 'retail' ? '소매' : '도매'} · ${plan.regionName} · ${plan.budget ? `예산 ${won(plan.budget)}` : '예산 제한 없음'}`"
      >
        <Stamp :tone="done ? 'leaf' : 'ink'" :dashed="!done">{{ done ? '완료' : '저장' }}</Stamp>
        <StickerButton :to="{ name: 'purchases' }" variant="ghost" size="sm"><UiIcon name="arrow-left" />구매 관리</StickerButton>
      </MarketHeading>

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
          <PaperNote tape class="record">
            <h2 id="record-title">구매 완료 기록</h2>

            <template v-if="done">
              <ReceiptSlip label="실제 총지출" :value="won(plan.actualTotal)" :note="`${dotted(plan.purchasedAt)} 구매`" accent>
                <p class="diff" :class="{ 'is-over': doneGap.over }">
                  <span>예상 대비</span>
                  <strong>{{ doneGap.text }}</strong>
                </p>
              </ReceiptSlip>
              <p class="note">완료한 계획은 내역을 수정할 수 없어요.</p>
              <div class="next">
                <StickerButton :to="{ name: 'purchases' }" block>구매 관리에서 지출 확인</StickerButton>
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
          </PaperNote>
        </aside>
      </div>
    </template>
  </MarketPage>
</template>

<style scoped>
.layout { display: grid; grid-template-columns: minmax(0, 1fr) 380px; gap: 32px; align-items: start; margin-top: 8px; }
.layout section :deep(.market-heading) { margin-bottom: 16px; }
.item-cell :deep(small) { font-family: "Pretendard", "Noto Sans KR", "Malgun Gothic", system-ui, sans-serif; }
.muted { color: var(--ink-soft); }
.strong { font-weight: 800; }
.sum th { font-family: inherit; font-weight: 400; color: var(--ink-soft); }
.grand-row th, .grand-row td { padding-block: 18px; border-top: 2px solid var(--ink); }
/* 간판 글꼴은 쉼표가 점처럼 보여서, 표 안의 금액은 본문 글꼴로 쓴다 */
.grand { color: var(--marker); font-size: 24px; font-weight: 800; letter-spacing: -0.02em; }

.record { position: sticky; top: calc(var(--header-height) + 16px); }
.record h2 { margin: 0 0 18px; font-family: var(--font-display); font-size: 26px; font-weight: 400; }
.fields { display: grid; gap: 14px; margin-block: 20px 14px; }
.diff {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  margin: 0 0 16px; padding: 10px 14px; border: 2px dashed var(--ink-soft); border-radius: 8px; font-size: 14px;
}
.diff span { color: var(--ink-soft); }
.diff strong { color: var(--leaf); }
.diff.is-over strong { color: var(--marker-ink); }
.record :deep(.receipt-slip) { padding-bottom: 36px; }
.record :deep(.receipt-slip .diff) { margin: 16px 0 0; }
.note { margin: 14px 0 0; color: var(--ink-soft); font-size: 13px; }
.next { display: grid; gap: 12px; margin-top: 20px; }
.later { margin-top: 14px; }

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
  .layout section :deep(.ledger thead th) { font-size: 17px; }
}
</style>
