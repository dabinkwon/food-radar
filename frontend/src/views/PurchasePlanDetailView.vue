<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import IngredientLine from '../components/recommendation/IngredientLine.vue'
import MoneyInput from '../components/recommendation/MoneyInput.vue'
import PlanStatusBadge from '../components/purchase/PlanStatusBadge.vue'
import ReceiptUploader from '../components/purchase/ReceiptUploader.vue'
import UiBreadcrumb from '../components/ui/UiBreadcrumb.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiCard from '../components/ui/UiCard.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiField from '../components/ui/UiField.vue'
import UiIcon from '../components/ui/UiIcon.vue'
import { mockRecognizeReceipt } from '../data/purchaseMock'
import { usePurchaseStore } from '../stores/purchases'
import { useToastStore } from '../stores/toast'
import { dotted, spendGap, todayISO, won } from '../utils/format'

const props = defineProps({ id: { type: [String, Number], required: true } })

const store = usePurchaseStore()
const toast = useToastStore()

const plan = computed(() => store.byId(props.id))
const done = computed(() => plan.value?.status === 'completed')
const today = todayISO()

// 입력값: 영수증을 읽으면 채워지고, 사용자가 고칠 수 있다.
const purchasedAt = ref(plan.value?.purchasedAt ?? today)
const actualTotal = ref(plan.value?.actualTotal ?? null)
const submitted = ref(false)

// 영수증: state는 idle | reading | read | failed. 사진은 미리보기로만 쓰고 서버에 저장하지 않는다.
const MAX_BYTES = 5 * 1024 * 1024
const blankReceipt = () => ({ state: 'idle', name: '', preview: '', error: '', storeName: '', items: [] })
const receipt = ref(blankReceipt())
const readTotal = computed(() => receipt.value.items.reduce((sum, item) => sum + item.amount, 0))

function clearPreview() {
  if (receipt.value.preview) URL.revokeObjectURL(receipt.value.preview)
}
onBeforeUnmount(clearPreview)

function failReceipt(file, error) {
  receipt.value = { ...blankReceipt(), state: 'failed', name: file.name, error }
}

async function upload(file) {
  clearPreview()
  if (!['image/jpeg', 'image/png'].includes(file.type)) return failReceipt(file, 'JPG 또는 PNG 사진만 올릴 수 있어요. 아래에 직접 입력해 주세요.')
  if (file.size > MAX_BYTES) return failReceipt(file, '사진이 5MB보다 커요. 더 작은 사진을 올리거나 직접 입력해 주세요.')

  receipt.value = { ...blankReceipt(), state: 'reading', name: file.name, preview: URL.createObjectURL(file) }
  try {
    const read = await mockRecognizeReceipt(plan.value) // API 연결 시 영수증 분석 호출로 교체
    receipt.value.storeName = read.storeName
    receipt.value.items = read.items
    receipt.value.state = 'read'
    purchasedAt.value = read.purchasedAt
    actualTotal.value = read.total
  } catch {
    receipt.value.state = 'failed'
    receipt.value.error = '영수증을 읽지 못했어요. 아래에 직접 입력해 주세요.'
  }
}
const totalMismatch = computed(() => receipt.value.state === 'read' && actualTotal.value > 0 && actualTotal.value !== readTotal.value)

const errors = computed(() => ({
  date: !purchasedAt.value ? '구매일을 입력해 주세요.' : purchasedAt.value > today ? '오늘 이후 날짜는 쓸 수 없어요.' : '',
  total: !(actualTotal.value > 0) ? '실제 지출을 입력해 주세요.' : '',
}))
const gap = computed(() => (plan.value && actualTotal.value > 0 ? spendGap(actualTotal.value, plan.value.estimatedTotal) : null))
const doneGap = computed(() => (done.value ? spendGap(plan.value.actualTotal, plan.value.estimatedTotal) : null))

function save() {
  submitted.value = true
  if (errors.value.date || errors.value.total) return
  if (store.complete(plan.value.id, { purchasedAt: purchasedAt.value, actualTotal: actualTotal.value })) {
    toast.success('구매 완료로 저장했어요. 구매 관리에 반영됐어요.')
  }
}
</script>

<template>
  <UiEmptyState v-if="!plan" title="구매 계획을 찾을 수 없어요" description="삭제됐거나 내 계획이 아닐 수 있어요." icon="search">
    <UiButton :to="{ name: 'purchases' }">구매 관리로 돌아가기</UiButton>
  </UiEmptyState>

  <div v-else>
    <UiBreadcrumb :items="[{ label: '구매 관리', to: { name: 'purchases' } }, { label: '계획 상세' }]" />
    <header class="title">
      <h1>{{ plan.marketName }} 구매 계획</h1>
      <PlanStatusBadge :status="plan.status" />
      <UiButton :to="{ name: 'purchases' }" variant="outline" size="small" class="title__back"><UiIcon name="arrow-left" />구매 관리</UiButton>
    </header>

    <div class="layout">
      <section aria-labelledby="detail-title">
        <header class="head">
          <h2 id="detail-title">저장 당시 내역</h2>
          <p>{{ dotted(plan.surveyDate) }} {{ plan.channel === 'retail' ? '소매' : '도매' }} · {{ plan.regionName }} · 예산 {{ won(plan.budget) }}</p>
        </header>

        <UiCard :padded="false" class="table-wrap">
          <table>
            <caption class="sr-only">저장 당시 품목별 수량, 단가와 금액</caption>
            <thead>
              <tr>
                <th scope="col">품목</th>
                <th scope="col" class="num">수량</th>
                <th scope="col" class="num">당시 kg당 단가</th>
                <th scope="col" class="num">금액</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in plan.items" :key="row.name">
                <th scope="row">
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
            </tbody>
            <tfoot>
              <tr>
                <th scope="row" colspan="3">예상 총비용</th>
                <td class="num grand">{{ won(plan.estimatedTotal) }}</td>
              </tr>
            </tfoot>
          </table>
        </UiCard>
      </section>

      <aside aria-labelledby="record-title">
        <UiCard class="record">
          <h2 id="record-title">구매 완료 기록</h2>

          <template v-if="done">
            <dl class="done">
              <div><dt>실제 구매일</dt><dd>{{ dotted(plan.purchasedAt) }}</dd></div>
              <div><dt>실제 총지출</dt><dd>{{ won(plan.actualTotal) }}</dd></div>
            </dl>
            <p class="diff" :class="{ 'is-over': doneGap.over }">
              <span>예상 대비</span>
              <strong>{{ doneGap.text }}</strong>
            </p>
            <p class="note">완료한 계획은 내역을 수정할 수 없어요.</p>
            <div class="next">
              <UiButton :to="{ name: 'purchases' }" block>구매 관리에서 지출 확인</UiButton>
              <UiButton :to="{ name: 'recommendations' }" variant="outline" block>다음 구매 계획 세우기</UiButton>
            </div>
          </template>

          <form v-else novalidate @submit.prevent="save">
            <ReceiptUploader :receipt="receipt" :read-total="readTotal" :mismatch="totalMismatch" @file="upload" />

            <div class="fields">
              <UiField label="실제 구매일" :error="submitted ? errors.date : ''" v-slot="{ controlAttrs }">
                <input v-bind="controlAttrs" v-model="purchasedAt" type="date" :max="today">
              </UiField>
              <UiField label="실제 총지출" :error="submitted ? errors.total : ''" v-slot="{ controlAttrs }">
                <MoneyInput v-model="actualTotal" :control-attrs="controlAttrs" :invalid="submitted && !!errors.total" />
              </UiField>
            </div>

            <p v-if="gap" class="diff" :class="{ 'is-over': gap.over }" aria-live="polite">
              <span>예상 대비</span><strong>{{ gap.text }}</strong>
            </p>

            <UiButton type="submit" block :disabled="receipt.state === 'reading'">구매 완료로 저장</UiButton>
            <p class="note">영수증 사진은 서버에 저장하지 않아요. 완료 후에는 내역을 수정할 수 없어요.</p>
            <UiButton :to="{ name: 'purchases' }" variant="ghost" block class="later">나중에 기록할게요</UiButton>
          </form>
        </UiCard>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.title { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; margin-bottom: 24px; }
h1 { margin: 0; font-size: clamp(28px, 4vw, 40px); font-weight: 800; letter-spacing: -0.04em; line-height: 1.2; }
.layout { display: grid; grid-template-columns: minmax(0, 1fr) 360px; gap: 24px; align-items: start; }
.head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 6px 20px; margin-bottom: 14px; }
h2 { margin: 0; font-size: 22px; letter-spacing: -0.03em; }
.head p { margin: 0; color: var(--color-muted); font-size: 14px; }

.table-wrap { overflow-x: auto; }
table { width: 100%; min-width: 520px; border-collapse: collapse; font-size: 14px; }
th, td { padding: 14px 20px; text-align: left; font-weight: 400; }
thead th { border-bottom: 1px solid var(--color-border); color: var(--color-muted); font-size: 13px; font-weight: 600; }
.num { text-align: right; }
tbody tr + tr > * { border-top: 1px solid var(--color-border); }
.muted { color: var(--color-muted); }
.strong { font-weight: 800; font-size: 15px; }
.sum th { font-weight: 400; }
tfoot th { padding-block: 20px; background: var(--color-primary-soft); font-size: 15px; font-weight: 800; }
tfoot td { padding-block: 20px; background: var(--color-primary-soft); }
.grand { font-size: 26px; font-weight: 800; letter-spacing: -0.03em; }

.record { position: sticky; top: calc(var(--header-height) + 16px); }
.record h2 { margin-bottom: 16px; font-size: 20px; }
.title__back { margin-left: auto; }
.next { display: grid; gap: 8px; margin-top: 18px; }
.later { margin-top: 6px; }
.fields { display: grid; gap: 14px; margin-block: 18px 14px; }
.diff { display: flex; align-items: center; justify-content: space-between; margin: 0 0 16px; padding: 12px 14px; border-radius: var(--radius-control); background: var(--color-neutral-soft); font-size: 14px; }
.diff span { color: var(--color-muted); }
.diff strong { color: var(--color-primary-hover); }
.diff.is-over strong { color: var(--color-warning); }
.note { margin: 12px 0 0; color: var(--color-muted); font-size: 12px; }
.done { display: grid; gap: 12px; margin: 0 0 16px; }
.done div { display: flex; justify-content: space-between; gap: 12px; }
.done dt { color: var(--color-muted); }
.done dd { margin: 0; font-weight: 800; }

@media (max-width: 640px) {
  table { min-width: 0; }
  th, td { padding: 12px 8px; }
  th:first-child, td:first-child { padding-left: 14px; }
  th:last-child, td:last-child { padding-right: 14px; }
  .grand { font-size: 20px; }
}
@media (max-width: 960px) {
  .layout { grid-template-columns: minmax(0, 1fr); }
  .record { position: static; }
}
</style>
