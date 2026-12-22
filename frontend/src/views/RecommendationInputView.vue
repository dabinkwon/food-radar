<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import IngredientThumb from '../components/recommendation/IngredientThumb.vue'
import MoneyInput from '../components/recommendation/MoneyInput.vue'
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
import { ingredientCutout } from '../utils/ingredientPhotos'

// 배너 오른쪽 장식 사진. 입력과는 상관없다.
const decor = ['감자', '시금치', '파'].map(name => ingredientCutout(name))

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
  <MarketPage calm>
    <section class="banner" aria-labelledby="rec-title">
      <div>
        <h1 id="rec-title">구매 추천</h1>
        <p class="lead">서울 소매 시세로, 살 품목을 넣으면 운송비까지 더해 총비용이 낮은 시장 3곳을 골라 드려요.</p>
      </div>
      <div class="banner__art" aria-hidden="true">
        <img v-for="(src, i) in decor" :key="i" :src="src" alt="" width="256" height="256" :class="`art-${i}`">
      </div>
    </section>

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
            <summary>{{ store.feeCount ? `시장별 운송비 ${store.feeCount}곳 입력함` : '시장별 운송비 (선택)' }}</summary>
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
.banner {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(0, 0.7fr);
  align-items: center;
  gap: 24px;
  margin: clamp(20px, 3vw, 40px) 0 clamp(24px, 3vw, 36px);
  padding: clamp(26px, 3.6vw, 44px) clamp(24px, 4vw, 56px);
  border-radius: 28px;
  background: var(--calm-tint);
  overflow: hidden;
}
h1 { margin: 0; font-size: clamp(32px, 4.2vw, 50px); font-weight: 800; line-height: 1.15; letter-spacing: -0.04em; }
.lead { max-width: 30em; margin: 12px 0 0; color: var(--ink-soft); font-size: clamp(15px, 1.4vw, 17px); line-height: 1.65; }
.banner__art { position: relative; min-height: 150px; }
.banner__art img { position: absolute; height: auto; filter: drop-shadow(0 12px 10px rgb(34 30 26 / 0.22)); }
.art-0 { width: 46%; left: 4%; top: 8%; }
.art-1 { width: 50%; right: 2%; top: 0; }
.art-2 { width: 42%; left: 30%; bottom: -10%; }

.catalog-error { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 16px; }
.layout { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 24px; align-items: start; }
.steps { display: grid; gap: 20px; }
.step { padding: clamp(20px, 2.6vw, 30px); }
h2 { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; margin: 0 0 18px; font-size: 22px; font-weight: 700; letter-spacing: -0.03em; }
h2 small { color: var(--ink-soft); font-size: 14px; font-weight: 400; letter-spacing: 0; }
/* 단계 번호: 1, 2 순서로 진행하는 입력이라 번호를 둔다 */
.step__no {
  display: inline-grid; flex: none; width: 30px; height: 30px; place-items: center;
  border-radius: 50%; background: var(--calm-button); color: #fff; font-size: 15px; font-weight: 700;
}

.items { margin: 0; padding: 0; list-style: none; }
.item {
  display: grid;
  grid-template-columns: 52px minmax(0, 1fr) 230px 128px 40px;
  align-items: center;
  gap: 12px;
  padding-block: 12px;
  border-bottom: 1px solid var(--calm-line);
}
.item:last-child { border-bottom: 0; }
.item__name { font-size: 18px; font-weight: 700; letter-spacing: -0.02em; }
.kg {
  display: flex; align-items: center; min-height: 46px; padding-inline: 22px 26px;
  border: 1px solid rgb(34 30 26 / 0.22); border-radius: 999px; background: #fff;
}
.kg:focus-within { border-color: var(--calm-button); box-shadow: 0 0 0 3px rgb(49 73 42 / 0.2); }
.kg.is-invalid { border-color: var(--marker-ink); }
.kg input {
  flex: 1; min-width: 0; padding: 10px 0; border: 0; background: transparent; color: var(--ink);
  font: inherit; text-align: right; -moz-appearance: textfield; appearance: textfield;
}
.kg input:focus-visible { outline: none; }
.kg input::-webkit-outer-spin-button, .kg input::-webkit-inner-spin-button { appearance: none; margin: 0; }
.kg span { margin-left: 4px; color: var(--ink-soft); }

.icon-button {
  display: grid; width: 40px; height: 40px; place-items: center; border: 0; border-radius: 50%;
  background: transparent; color: var(--ink-soft); font-size: 16px; cursor: pointer;
  transition: background 0.12s, color 0.12s;
}
.icon-button:hover { background: rgb(255 255 255 / 0.8); color: var(--marker-ink); }
.icon-button:focus-visible { outline: 2px solid var(--calm-button); outline-offset: 2px; }
.add-button { margin-top: 18px; }
.add-row { max-width: 280px; margin-top: 16px; }
.error { margin: 10px 0 0; color: var(--marker-ink); font-size: 14px; font-weight: 600; }

/* 담은 품목이 없을 때의 안내 */
.starter { padding: 2px 0; }
.starter__lead { margin: 0 0 14px; color: var(--ink-soft); font-size: 16px; }
.starter__chips { display: flex; flex-wrap: wrap; gap: 10px; }
.starter__chips button {
  display: inline-flex; align-items: center; gap: 8px;
  min-height: 46px; padding: 6px 20px 6px 8px; border: 1px solid rgb(34 30 26 / 0.18); border-radius: 999px;
  background: #fff; color: var(--ink); font-size: 16px; font-weight: 600; cursor: pointer;
  transition: border-color 0.15s, background 0.15s;
}
.starter__chips button:hover { border-color: var(--calm-button); background: var(--calm-tint-2); }
.starter__chips button:focus-visible { outline: 2px solid var(--calm-button); outline-offset: 3px; }
.starter__loading { margin: 0; color: var(--ink-soft); }

.budget-field { max-width: 360px; margin-bottom: 20px; }

/* 운송비 접이식 영역 */
.fees-fold > summary {
  display: inline-flex; align-items: center; min-height: 38px; padding: 7px 18px;
  border: 1px solid rgb(34 30 26 / 0.4); border-radius: 999px; background: transparent; color: var(--ink);
  font-size: 14px; font-weight: 600; cursor: pointer; list-style: none;
}
.fees-fold > summary::-webkit-details-marker { display: none; }
.fees-fold > summary::before { content: "+"; margin-right: 8px; font-size: 16px; }
.fees-fold[open] > summary::before { content: "−"; }
.fees-fold > summary:hover { border-color: rgb(34 30 26 / 0.5); background: rgb(34 30 26 / 0.05); }
.fees-fold > summary:focus-visible { outline: 2px solid var(--calm-button); outline-offset: 3px; }
.bulk { display: grid; grid-template-columns: auto minmax(0, 220px) auto; align-items: center; gap: 12px; margin: 18px 0 4px; padding-bottom: 14px; border-bottom: 1px solid var(--calm-line); }
.bulk label { font-size: 15px; font-weight: 600; }
.fees { margin: 0; padding: 0; list-style: none; }
.fees li {
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
  padding-block: 12px; border-bottom: 1px solid var(--calm-line);
}
.fees li:last-child { border-bottom: 0; }
.fees label { font-size: 16px; font-weight: 600; }
.fees__input { width: 240px; }

.summary { position: sticky; top: calc(var(--header-height) + 16px); }
.summary :deep(.sticker-btn) { margin-top: 20px; }
.note { margin: 14px 0 0; color: var(--ink-soft); font-size: 13px; text-align: center; text-wrap: balance; }

@media (max-width: 960px) {
  .layout { grid-template-columns: minmax(0, 1fr); }
  .summary { position: static; order: 2; }
}
@media (max-width: 760px) {
  .banner { grid-template-columns: minmax(0, 1fr); }
  .banner__art { display: none; }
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
