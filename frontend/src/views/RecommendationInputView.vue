<script setup>
import { nextTick, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import IngredientThumb from '../components/recommendation/IngredientThumb.vue'
import MoneyInput from '../components/recommendation/MoneyInput.vue'
import PageHeading from '../components/ui/PageHeading.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiCard from '../components/ui/UiCard.vue'
import UiField from '../components/ui/UiField.vue'
import UiIcon from '../components/ui/UiIcon.vue'
import { CHANNELS, REGIONS, useRecommendationStore } from '../stores/recommendation'
import { useToastStore } from '../stores/toast'
import { apiErrorMessage } from '../utils/errors'

const router = useRouter()
const store = useRecommendationStore()
const toast = useToastStore()

onMounted(() => store.loadCatalog())

const adding = ref(false)
const addSelect = ref(null)
const submitted = ref(false)

async function startAdding() {
  adding.value = true
  await nextTick()
  addSelect.value?.focus()
}
async function onAdd(event) {
  const id = Number(event.target.value)
  adding.value = false
  if (!id) return
  try {
    await store.addItem(id)
  } catch (error) {
    toast.error(apiErrorMessage(error, '품목 정보를 불러오지 못했어요. 다시 시도해 주세요.'))
  }
}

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
  <div>
    <PageHeading
      title="구매 추천"
      description="살 품목과 지역, 예산, 시장별 운송비를 넣으면 총비용이 낮은 시장 3곳을 골라 드려요."
    />

    <UiAlert v-if="store.catalogState === 'error'" tone="danger" class="catalog-error">
      품목과 시장 목록을 불러오지 못했어요.
      <UiButton size="small" variant="outline" @click="store.loadCatalog()">다시 불러오기</UiButton>
    </UiAlert>

    <form class="layout" novalidate @submit.prevent="submit">
      <div class="steps">
        <UiCard as="section" aria-labelledby="step-items" class="step">
          <h2 id="step-items">
            <span class="step__no" aria-hidden="true">1</span>장보기 목록
            <small>시장 여러 곳이 같은 날 파는 품목만 고를 수 있어요</small>
          </h2>
          <ul class="items">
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
              <button
                type="button"
                class="icon-button"
                :aria-label="`${item.ingredient.name} 삭제`"
                @click="store.removeItem(item.ingredientId)"
              >
                <UiIcon name="x-lg" />
              </button>
            </li>
          </ul>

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
          <UiButton
            v-else-if="store.availableIngredients.length"
            variant="outline"
            size="small"
            class="add-button"
            @click="startAdding"
          >
            <UiIcon name="plus-lg" />품목 추가
          </UiButton>
        </UiCard>

        <UiCard as="section" aria-labelledby="step-area" class="step">
          <h2 id="step-area"><span class="step__no" aria-hidden="true">2</span>배송 지역과 예산</h2>
          <div class="fields">
            <UiField label="배송 지역" v-slot="{ controlAttrs }">
              <select v-bind="controlAttrs" :value="store.regionId" disabled>
                <option v-for="region in REGIONS" :key="region.id" :value="region.id">{{ region.name }}</option>
              </select>
            </UiField>
            <UiField label="총 예산" :error="submitted ? store.errors.budget : ''" v-slot="{ controlAttrs }">
              <MoneyInput v-model="store.budget" :control-attrs="controlAttrs" :invalid="submitted && !!store.errors.budget" />
            </UiField>
            <UiField label="가격 기준" v-slot="{ controlAttrs }">
              <select v-bind="controlAttrs" v-model="store.channel">
                <option v-for="channel in CHANNELS" :key="channel.id" :value="channel.id">{{ channel.label }}</option>
              </select>
            </UiField>
          </div>
        </UiCard>

        <UiCard as="section" aria-labelledby="step-fees" class="step">
          <h2 id="step-fees">
            <span class="step__no" aria-hidden="true">3</span>후보 시장 운송비
            <small>{{ store.region.name }} 기준 후보 {{ store.candidateMarkets.length }}곳 · 비워 두면 0원</small>
          </h2>
          <ul class="fees">
            <li v-for="market in store.candidateMarkets" :key="market.id">
              <label :for="`fee-${market.id}`">{{ market.name }}</label>
              <MoneyInput
                :id="`fee-${market.id}`"
                v-model="store.fees[market.id]"
                placeholder="0"
                class="fees__input"
              />
            </li>
          </ul>
        </UiCard>
      </div>

      <aside class="summary" aria-labelledby="summary-title">
        <UiCard>
          <h2 id="summary-title">입력 요약</h2>
          <ul class="chips" aria-label="장보기 품목">
            <li v-for="item in store.rows" :key="item.ingredientId">{{ item.ingredient.name }} {{ item.kg || 0 }}kg</li>
            <li v-if="!store.rows.length" class="chips__empty">아직 품목이 없어요</li>
          </ul>
          <dl>
            <div><dt>총 수량</dt><dd>{{ store.totalKg }}kg</dd></div>
            <div><dt>지역</dt><dd>{{ store.region.name }}</dd></div>
            <div><dt>예산</dt><dd>{{ store.budget ? `${store.budget.toLocaleString('ko-KR')}원` : '-' }}</dd></div>
            <div><dt>운송비 입력</dt><dd>{{ store.candidateMarkets.length }}곳 중 {{ store.feeCount }}곳</dd></div>
          </dl>
          <UiButton type="submit" block :disabled="store.submitting || store.catalogState !== 'ready'">
            {{ store.submitting ? '비교하는 중…' : '시장 비교하기' }}
          </UiButton>
          <p class="note">추천은 로그인 없이 볼 수 있고, 저장할 때만 로그인이 필요해요.</p>
        </UiCard>
      </aside>
    </form>
  </div>
</template>

<style scoped>
.catalog-error { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 16px; }
.layout { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: 24px; align-items: start; }
.steps { display: grid; gap: 20px; }
.step { padding: clamp(18px, 2.4vw, 26px); }
h2 { display: flex; flex-wrap: wrap; align-items: baseline; gap: 10px; margin: 0 0 12px; font-size: 20px; letter-spacing: -0.03em; }
h2 small { color: var(--color-muted); font-size: 13px; font-weight: 400; letter-spacing: 0; }
.step__no {
  display: inline-grid; width: 28px; height: 28px; place-items: center; align-self: center;
  border-radius: 50%; background: var(--color-primary); color: #fff; font-size: 14px; font-weight: 800;
}

.items { margin: 0; padding: 0; list-style: none; }
.item {
  display: grid;
  grid-template-columns: 52px minmax(0, 1fr) 160px 128px 40px;
  align-items: center;
  gap: 12px;
  padding-block: 12px;
  border-bottom: 1px solid var(--color-border);
}
.item__name { font-size: 16px; }
.kg {
  display: flex; align-items: center; min-height: 46px; padding-inline: 14px;
  border: 1px solid var(--color-control-border); border-radius: var(--radius-control); background: var(--color-surface);
}
.kg:focus-within { border-color: var(--color-primary); box-shadow: 0 0 0 3px rgb(42 130 100 / 0.2); }
.kg.is-invalid { border-color: var(--color-danger); }
.kg input {
  flex: 1; min-width: 0; padding: 10px 0; border: 0; background: transparent; color: var(--color-text);
  font: inherit; text-align: right; -moz-appearance: textfield; appearance: textfield;
}
.kg input:focus-visible { outline: none; }
.kg input::-webkit-outer-spin-button, .kg input::-webkit-inner-spin-button { appearance: none; margin: 0; }
.kg span { margin-left: 4px; color: var(--color-muted); }

.icon-button {
  display: grid; width: 40px; height: 40px; place-items: center; border: 0; border-radius: 8px;
  background: transparent; color: var(--color-muted); font-size: 16px; cursor: pointer;
  transition: background 0.12s, color 0.12s;
}
.icon-button:hover { background: var(--color-danger-soft); color: var(--color-danger); }
.add-button { margin-top: 16px; }
.add-row { max-width: 280px; margin-top: 16px; }
.error { margin: 10px 0 0; color: var(--color-danger); font-size: 13px; }

.fields { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }

.fees { margin: 0; padding: 0; list-style: none; }
.fees li {
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
  padding-block: 12px; border-bottom: 1px solid var(--color-border);
}
.fees li:last-child { border-bottom: 0; }
.fees label { font-weight: 700; }
.fees__input { width: 240px; }

.summary { position: sticky; top: calc(var(--header-height) + 16px); }
.summary h2 { margin-bottom: 14px; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 16px; padding: 0; list-style: none; }
.chips li { padding: 4px 10px; border-radius: 999px; background: var(--color-primary-soft); color: var(--color-primary-hover); font-size: 13px; font-weight: 700; }
.chips .chips__empty { background: var(--color-neutral-soft); color: var(--color-muted); font-weight: 400; }
dl { display: grid; gap: 10px; margin: 0 0 18px; }
dl div { display: flex; justify-content: space-between; gap: 12px; font-size: 14px; }
dt { color: var(--color-muted); }
dd { margin: 0; font-weight: 700; text-align: right; }
.note { margin: 12px 0 0; color: var(--color-muted); font-size: 12px; text-align: center; text-wrap: balance; }

@media (max-width: 960px) {
  .layout { grid-template-columns: minmax(0, 1fr); }
  .summary { position: static; order: 2; }
  .fields { grid-template-columns: 1fr; }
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
}
</style>
