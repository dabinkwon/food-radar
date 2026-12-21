<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import IngredientThumb from '../components/recommendation/IngredientThumb.vue'
import MoneyInput from '../components/recommendation/MoneyInput.vue'
import MarketHeading from '../components/market/MarketHeading.vue'
import MarketPage from '../components/market/MarketPage.vue'
import PaperNote from '../components/market/PaperNote.vue'
import ReceiptSlip from '../components/market/ReceiptSlip.vue'
import StickerButton from '../components/market/StickerButton.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import UiField from '../components/ui/UiField.vue'
import UiIcon from '../components/ui/UiIcon.vue'
import { useRecommendationStore } from '../stores/recommendation'
import { useToastStore } from '../stores/toast'
import { apiErrorMessage } from '../utils/errors'

const router = useRouter()
const store = useRecommendationStore()
const toast = useToastStore()

onMounted(() => store.loadCatalog())

const adding = ref(false)
const addSelect = ref(null)
const submitted = ref(false)

// 운송비 영역은 평소에는 접어 두고, 이미 입력한 값이 있으면 펼쳐 보여 준다.
const feesOpen = ref(Object.values(store.fees).some((fee) => fee != null))
const bulkFee = ref(null)
function applyBulkFee() {
  for (const market of store.candidateMarkets) store.fees[market.id] = bulkFee.value
}

async function startAdding() {
  adding.value = true
  await nextTick()
  addSelect.value?.focus()
}
async function addById(id) {
  try {
    await store.addItem(id)
  } catch (error) {
    toast.error(apiErrorMessage(error, '품목 정보를 불러오지 못했어요. 다시 시도해 주세요.'))
  }
}
function onAdd(event) {
  const id = Number(event.target.value)
  adding.value = false
  if (id) addById(id)
}

// 처음 화면에서 눌러 담을 수 있는 자주 사는 품목. 비교할 수 있는 품목 목록 안에서만 고른다.
const QUICK_NAMES = ['감자', '양파', '파', '당근', '시금치', '토마토', '부추', '쌀']
const quickPicks = computed(() =>
  QUICK_NAMES.flatMap((name) => store.availableIngredients.find((ingredient) => ingredient.name === name) ?? []).slice(0, 6),
)

function onKg(item, event) {
  const value = Number(event.target.value)
  item.kg = Number.isFinite(value) ? value : 0
}

async function submit() {
  submitted.value = true
  if (!store.isValid) return
  try {
    await store.submit()
    router.push({ name: 'recommendation-result' })
  } catch (error) {
    toast.error(apiErrorMessage(error, '추천을 받지 못했어요. 입력을 확인하고 다시 시도해 주세요.'))
  }
}
</script>

<template>
  <MarketPage>
    <MarketHeading
      level="h1"
      title="구매 추천"
      note="서울 소매 시세로, 살 품목을 넣으면 운송비까지 더해 총비용이 낮은 시장 3곳을 골라 드려요."
    />

    <UiAlert v-if="store.catalogState === 'error'" tone="danger" class="catalog-error">
      품목과 시장 목록을 불러오지 못했어요.
      <StickerButton size="sm" variant="ghost" @click="store.loadCatalog()">다시 불러오기</StickerButton>
    </UiAlert>

    <form class="layout" novalidate @submit.prevent="submit">
      <div class="steps">
        <PaperNote as="section" aria-labelledby="step-items" class="step">
          <h2 id="step-items">
            <span class="step__no" aria-hidden="true">1</span>장보기 목록
            <small>시장 여러 곳이 같은 날 파는 품목만 고를 수 있어요</small>
          </h2>

          <ul v-if="store.rows.length" class="items">
            <li v-for="item in store.rows" :key="item.ingredientId" class="item">
              <IngredientThumb :name="item.ingredient.name" :image="item.ingredient.image" :tone="item.ingredient.tone" />
              <strong class="item__name">{{ item.ingredient.name }}</strong>
              <select
                v-model="item.variantId"
                class="ui-control item__variant"
                :aria-label="`${item.ingredient.name} 품종과 등급`"
              >
                <option v-for="v in item.ingredient.variants" :key="v.id" :value="v.id">{{ v.label }}</option>
              </select>
              <div class="kg" :class="{ 'is-invalid': submitted && !(item.kg > 0) }">
                <input
                  :value="item.kg"
                  type="number"
                  inputmode="decimal"
                  min="0.1"
                  step="0.5"
                  :aria-label="`${item.ingredient.name} 수량`"
                  :aria-invalid="submitted && !(item.kg > 0) ? 'true' : undefined"
                  @input="onKg(item, $event)"
                >
                <span aria-hidden="true">kg</span>
              </div>
              <button type="button" class="icon-button" :aria-label="`${item.ingredient.name} 삭제`" @click="store.removeItem(item.ingredientId)">
                <UiIcon name="x-lg" />
              </button>
            </li>
          </ul>

          <!-- 아무것도 담지 않았을 때: 첫 행동을 안내한다 -->
          <div v-else class="starter">
            <p class="starter__lead">무엇을 사시나요? 자주 사는 품목을 눌러 담아 보세요.</p>
            <div v-if="quickPicks.length" class="starter__chips">
              <button v-for="pick in quickPicks" :key="pick.id" type="button" @click="addById(pick.id)">
                <IngredientThumb :name="pick.name" :size="34" />
                + {{ pick.name }}
              </button>
            </div>
            <p v-else-if="store.catalogState === 'loading'" class="starter__loading" role="status">품목을 불러오는 중이에요…</p>
          </div>

          <p v-if="submitted && store.errors.items" class="error" role="alert">{{ store.errors.items }}</p>
          <p v-if="submitted && store.errors.kg" class="error" role="alert">{{ store.errors.kg }}</p>

          <div v-if="adding" class="add-row">
            <select ref="addSelect" class="ui-control" aria-label="추가할 품목" @change="onAdd" @blur="adding = false">
              <option value="">품목을 골라 주세요</option>
              <option v-for="ingredient in store.availableIngredients" :key="ingredient.id" :value="ingredient.id">
                {{ ingredient.name }}
              </option>
            </select>
          </div>
          <StickerButton v-else-if="store.availableIngredients.length" variant="ghost" size="sm" class="add-button" @click="startAdding">
            <UiIcon name="plus-lg" />{{ store.rows.length ? '품목 추가' : '다른 품목 고르기' }}
          </StickerButton>
        </PaperNote>

        <PaperNote as="section" aria-labelledby="step-extra" class="step">
          <h2 id="step-extra">
            <span class="step__no" aria-hidden="true">2</span>예산과 운송비
            <small>둘 다 선택이에요 · 비워 두면 제한 없이, 0원으로 계산해요</small>
          </h2>
          <UiField label="총 예산" optional v-slot="{ controlAttrs }" class="budget-field">
            <MoneyInput v-model="store.budget" :control-attrs="controlAttrs" placeholder="예: 50,000" />
          </UiField>

          <details class="fees-fold" :open="feesOpen" @toggle="feesOpen = $event.target.open">
            <summary>{{ store.feeCount ? `시장별 운송비 ${store.feeCount}곳 입력함 · 고치기` : '시장별 운송비를 알고 있다면 입력하기' }}</summary>
            <div class="bulk">
              <label for="bulk-fee">모든 시장에 같은 금액</label>
              <MoneyInput id="bulk-fee" v-model="bulkFee" placeholder="예: 3,000" />
              <StickerButton size="sm" variant="ghost" @click="applyBulkFee">전체 적용</StickerButton>
            </div>
            <ul class="fees">
              <li v-for="market in store.candidateMarkets" :key="market.id">
                <label :for="`fee-${market.id}`">{{ market.name }}</label>
                <MoneyInput :id="`fee-${market.id}`" v-model="store.fees[market.id]" placeholder="0" class="fees__input" />
              </li>
            </ul>
          </details>
        </PaperNote>
      </div>

      <ReceiptSlip class="summary" label="장보기 합계" :value="`${store.totalKg}kg`" :note="`품목 ${store.rows.length}가지`" accent>
        <StickerButton type="submit" block :disabled="store.submitting || store.catalogState !== 'ready'">
          {{ store.submitting ? '비교하는 중…' : '시장 비교하기' }}
        </StickerButton>
        <p class="note">추천은 로그인 없이 볼 수 있고, 저장할 때만 로그인이 필요해요.</p>
      </ReceiptSlip>
    </form>
  </MarketPage>
</template>

<style scoped>
.catalog-error { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 16px; }
.layout { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: 28px; align-items: start; }
.steps { display: grid; gap: 26px; }
h2 { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; margin: 0 0 16px; font-family: var(--font-display); font-size: 26px; font-weight: 400; letter-spacing: -0.01em; }
h2 small { color: var(--ink-soft); font-family: var(--font-note); font-size: 20px; font-weight: 700; letter-spacing: -0.03em; }
/* 단계 번호: 빨간 매직으로 동그라미 */
.step__no {
  display: inline-grid; flex: none; width: 34px; height: 34px; place-items: center;
  border: 2.5px solid var(--ink); border-radius: 50%; background: var(--marker); color: #fff;
  font-family: var(--font-display); font-size: 18px; transform: rotate(-6deg);
}

.items { margin: 0; padding: 0; list-style: none; }
.item {
  display: grid;
  grid-template-columns: 52px minmax(0, 1fr) 230px 128px 40px;
  align-items: center;
  gap: 12px;
  padding-block: 12px;
  border-bottom: 2px dotted rgb(42 31 23 / 0.28);
}
.item__name { font-family: var(--font-display); font-size: 21px; font-weight: 400; }
.kg {
  display: flex; align-items: center; min-height: 46px; padding-inline: 14px;
  border: 2px solid var(--ink); border-radius: 10px; background: var(--tag);
}
.kg:focus-within { box-shadow: 0 0 0 3px var(--leaf); }
.kg.is-invalid { border-color: var(--marker-ink); }
.kg input {
  flex: 1; min-width: 0; padding: 10px 0; border: 0; background: transparent; color: var(--ink);
  font: inherit; text-align: right; -moz-appearance: textfield; appearance: textfield;
}
.kg input:focus-visible { outline: none; }
.kg input::-webkit-outer-spin-button, .kg input::-webkit-inner-spin-button { appearance: none; margin: 0; }
.kg span { margin-left: 4px; color: var(--ink-soft); }

.icon-button {
  display: grid; width: 40px; height: 40px; place-items: center; border: 0; border-radius: 8px;
  background: transparent; color: var(--ink-soft); font-size: 16px; cursor: pointer;
  transition: background 0.12s, color 0.12s;
}
.icon-button:hover { background: #fdebe7; color: var(--marker-ink); }
.icon-button:focus-visible { outline: 3px solid var(--leaf); outline-offset: 2px; }
.add-button { margin-top: 18px; }
.add-row { max-width: 280px; margin-top: 16px; }
.error { margin: 10px 0 0; color: var(--marker-ink); font-size: 14px; font-weight: 700; }

/* 담은 품목이 없을 때의 안내 */
.starter { padding: 6px 0 4px; }
.starter__lead { margin: 0 0 14px; color: var(--ink-soft); font-family: var(--font-note); font-size: 22px; font-weight: 700; letter-spacing: -0.03em; }
.starter__chips { display: flex; flex-wrap: wrap; gap: 10px; }
.starter__chips button {
  display: inline-flex; align-items: center; gap: 8px;
  min-height: 44px; padding: 6px 18px; border: 2px dashed var(--ink-soft); border-radius: 999px;
  background: transparent; color: var(--ink); font-family: var(--font-display); font-size: 18px; cursor: pointer;
  transition: background 0.12s, border-color 0.12s;
}
.starter__chips button:hover { border: 2px solid var(--ink); background: #fff4d6; }
.starter__chips button:focus-visible { outline: 3px solid var(--leaf); outline-offset: 3px; }
.starter__loading { margin: 0; color: var(--ink-soft); }

.budget-field { max-width: 360px; margin-bottom: 20px; }

/* 운송비 접이식 영역 */
.fees-fold > summary {
  display: inline-flex; align-items: center; min-height: 44px; padding: 6px 18px;
  border: 2px dashed var(--ink-soft); border-radius: 999px; color: var(--ink);
  font-family: var(--font-display); font-size: 17px; cursor: pointer; list-style: none;
}
.fees-fold > summary::-webkit-details-marker { display: none; }
.fees-fold > summary::before { content: "+"; margin-right: 8px; font-size: 20px; }
.fees-fold[open] > summary::before { content: "−"; }
.fees-fold > summary:hover { border: 2px solid var(--ink); background: #fff4d6; }
.fees-fold > summary:focus-visible { outline: 3px solid var(--leaf); outline-offset: 3px; }
.bulk { display: grid; grid-template-columns: auto minmax(0, 220px) auto; align-items: center; gap: 12px; margin: 18px 0 4px; padding-bottom: 14px; border-bottom: 2px solid var(--ink); }
.bulk label { font-family: var(--font-note); font-size: 20px; font-weight: 700; letter-spacing: -0.03em; }
.fees { margin: 0; padding: 0; list-style: none; }
.fees li {
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
  padding-block: 12px; border-bottom: 2px dotted rgb(42 31 23 / 0.28);
}
.fees li:last-child { border-bottom: 0; }
.fees label { font-family: var(--font-display); font-size: 20px; }
.fees__input { width: 240px; }

.summary { position: sticky; top: calc(var(--header-height) + 16px); }
.note { margin: 14px 0 0; color: var(--ink-soft); font-size: 13px; text-align: center; text-wrap: balance; }

@media (max-width: 960px) {
  .layout { grid-template-columns: minmax(0, 1fr); }
  .summary { position: static; order: 2; }
}
@media (max-width: 640px) {
  .item { grid-template-columns: 44px minmax(0, 1fr) 40px; grid-template-areas: 'thumb name remove' 'variant variant variant' 'kg kg kg'; row-gap: 8px; }
  .item > :nth-child(1) { grid-area: thumb; }
  .item > :nth-child(2) { grid-area: name; }
  .item > :nth-child(3) { grid-area: variant; }
  .item > :nth-child(4) { grid-area: kg; }
  .item > :nth-child(5) { grid-area: remove; }
  .fees li { flex-direction: column; align-items: stretch; gap: 8px; }
  .fees__input { width: 100%; }
  .bulk { grid-template-columns: minmax(0, 1fr); }
}
</style>
