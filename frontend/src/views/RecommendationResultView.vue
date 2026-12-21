<script setup>
import { computed, ref, watchEffect } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import IngredientLine from '../components/recommendation/IngredientLine.vue'
import IngredientThumb from '../components/recommendation/IngredientThumb.vue'
import UiBadge from '../components/ui/UiBadge.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiCard from '../components/ui/UiCard.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiIcon from '../components/ui/UiIcon.vue'
import { useAuthStore } from '../stores/auth'
import { useRecommendationStore } from '../stores/recommendation'
import { usePurchaseStore } from '../stores/purchases'
import { useToastStore } from '../stores/toast'
import { apiErrorMessage } from '../utils/errors'
import { won } from '../utils/format'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const store = useRecommendationStore()
const toast = useToastStore()
const purchases = usePurchaseStore()

const result = computed(() => store.result)
const rows = computed(() => result.value?.rows ?? [])
const ranked = computed(() => result.value?.compared ?? [])
const best = computed(() => result.value?.best)
const saving = ref(false)

const selectedId = ref(null)
watchEffect(() => {
  if (!ranked.value.some((e) => e.market.id === selectedId.value)) selectedId.value = best.value?.market.id ?? null
})
const selected = computed(() => ranked.value.find((e) => e.market.id === selectedId.value))

const surveyLabel = computed(() => {
  if (!result.value?.surveyDate) return '같은 날 조사된'
  const [y, m, d] = result.value.surveyDate.split('-').map(Number)
  return `${y}년 ${m}월 ${d}일`
})
const channelLabel = computed(() => (result.value?.channel === 'retail' ? '소매가' : '도매가'))

// 받침 여부에 따라 은/는을 고른다.
const topic = (word) => {
  const code = word.charCodeAt(word.length - 1) - 0xac00
  return word + (code >= 0 && code <= 11171 && code % 28 !== 0 ? '은' : '는')
}

const insight = computed(() => {
  if (!best.value) return ''
  const cheapest = result.value?.cheapestItemsMarket
  if (cheapest && cheapest.market.id !== best.value.market.id) {
    return `${topic(cheapest.market.name)} 식자재가 제일 싸지만 운송비 때문에 ${cheapest.rank}위예요.`
  }
  return `${topic(best.value.market.name)} 식자재도 총비용도 가장 낮아요.`
})

const minFee = computed(() => (ranked.value.length ? Math.min(...ranked.value.map((e) => e.fee)) : 0))

const budget = computed(() => result.value?.budget ?? 0)
const usedPercent = computed(() => (selected.value && budget.value ? Math.round((selected.value.total / budget.value) * 100) : 0))
const remaining = computed(() => (selected.value ? budget.value - selected.value.total : 0))

async function save() {
  if (!selected.value) return
  if (auth.restoring) await auth.restoreSession()
  if (!auth.isAuthenticated) {
    toast.info('구매 계획을 저장하려면 로그인해 주세요.')
    router.push({ name: 'login', query: { redirect: route.fullPath } })
    return
  }
  const entry = selected.value
  saving.value = true
  try {
    const id = await purchases.create({
      market_id: entry.market.id,
      survey_date: result.value.surveyDate,
      channel: result.value.channel,
      region_code: result.value.regionCode,
      budget_krw: result.value.budget,
      items: entry.lines.map((line) => ({ variant_id: line.variantId, quantity_kg: line.kg })),
      transport_cost_krw: entry.fee,
      estimated_total_krw: entry.total,
    })
    toast.success(`${entry.market.name} 구매 계획을 저장했어요.`)
    router.push({ name: 'purchase-plan-detail', params: { id } })
  } catch (error) {
    toast.error(
      error.response?.status === 409
        ? '그사이 시세가 바뀌었어요. 추천을 다시 받아 주세요.'
        : apiErrorMessage(error, '구매 계획을 저장하지 못했어요. 잠시 후 다시 시도해 주세요.'),
    )
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <UiEmptyState
    v-if="!result"
    title="비교할 품목이 없어요"
    description="장볼 품목과 예산을 먼저 입력해 주세요."
    icon="basket"
  >
    <UiButton :to="{ name: 'recommendations' }">조건 입력하러 가기</UiButton>
  </UiEmptyState>

  <div v-else>
    <UiCard tone="soft" :padded="false" class="hero">
      <div class="hero__body">
        <h1>어느 시장에서 사야 제일 쌀까요?</h1>
        <p class="hero__desc">{{ surveyLabel }} {{ channelLabel }}에 운송비까지 더해서 비교했어요.</p>
        <ul class="hero__chips" aria-label="비교한 품목">
          <li v-for="row in rows" :key="row.ingredientId">
            <IngredientThumb :name="row.ingredient.name" :image="row.ingredient.image" :tone="row.ingredient.tone" :size="30" />
            {{ row.ingredient.name }} <strong>{{ row.kg }}kg</strong>
          </li>
        </ul>
        <div class="hero__meta">
          <p>
            {{ result.regionName }} · 예산 <strong>{{ won(budget) }}</strong> · 운송비 {{ result.feeCount }}곳 입력
          </p>
          <UiButton variant="outline" size="small" :to="{ name: 'recommendations' }">
            <UiIcon name="pencil" />조건 수정
          </UiButton>
        </div>
      </div>
      <div class="hero__visual" aria-hidden="true">
        <IngredientThumb
          v-for="row in rows.slice(0, 3)"
          :key="row.ingredientId"
          :name="row.ingredient.name"
          :image="row.ingredient.image"
          :tone="row.ingredient.tone"
          :size="112"
        />
      </div>
    </UiCard>

    <UiEmptyState
      v-if="!ranked.length"
      title="비교할 수 있는 시장이 없어요"
      description="선택한 품목의 가격이 모두 조사된 시장이 없거나, 모든 시장이 예산을 넘어요. 품목이나 예산을 바꿔 보세요."
      icon="shop"
    >
      <UiButton variant="outline" :to="{ name: 'recommendations' }">조건 수정</UiButton>
    </UiEmptyState>

    <div v-else class="result">
      <section class="compare" aria-labelledby="compare-title">
        <header class="compare__head">
          <h2 id="compare-title">시장별 비교</h2>
          <p>{{ insight }}</p>
        </header>

        <UiCard :padded="false" class="table-wrap">
          <table>
            <caption class="sr-only">시장별 품목 가격, 운송비와 예상 총비용 비교</caption>
            <thead>
              <tr>
                <th scope="col" class="label">품목</th>
                <th v-for="entry in ranked" :key="entry.market.id" scope="col" :class="{ 'is-best': entry.rank === 1 }">
                  <UiBadge v-if="entry.rank === 1" tone="solid">추천 1위</UiBadge>
                  <span v-else class="rank">{{ entry.rank }}위</span>
                  <span class="market">{{ entry.market.name }}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(row, i) in rows" :key="row.ingredientId">
                <th scope="row" class="label">
                  <IngredientLine :name="row.ingredient.name" :image="row.ingredient.image" :tone="row.ingredient.tone" :sub="`${row.kg}kg · ${row.ingredient.variants.find((v) => v.id === row.variantId)?.label}`" />
                </th>
                <td v-for="entry in ranked" :key="entry.market.id" :class="{ 'is-best': entry.rank === 1 }">
                  <strong :class="{ 'is-lowest': entry.lines[i].kgPrice === result.cheapestLine[i] }">
                    <span v-if="entry.lines[i].kgPrice === result.cheapestLine[i]" class="lowest">최저</span>{{ won(entry.lines[i].subtotal) }}
                  </strong>
                  <small>kg당 {{ won(entry.lines[i].kgPrice) }}</small>
                </td>
              </tr>
              <tr class="subtotal">
                <th scope="row" class="label">식자재 합계</th>
                <td v-for="entry in ranked" :key="entry.market.id" :class="{ 'is-best': entry.rank === 1 }">{{ won(entry.itemsTotal) }}</td>
              </tr>
              <tr class="subtotal">
                <th scope="row" class="label">운송비</th>
                <td
                  v-for="entry in ranked"
                  :key="entry.market.id"
                  :class="{ 'is-best': entry.rank === 1, 'is-priciest': entry.fee === result.maxFee && result.maxFee > minFee }"
                >
                  {{ won(entry.fee) }}
                  <small v-if="entry.fee === result.maxFee && result.maxFee > minFee" class="priciest">가장 비싸요</small>
                </td>
              </tr>
            </tbody>
            <tfoot>
              <tr>
                <th scope="row" class="label">예상 총비용</th>
                <td v-for="entry in ranked" :key="entry.market.id" :class="{ 'is-best': entry.rank === 1 }">
                  <strong class="grand">{{ won(entry.total) }}</strong>
                  <small v-if="entry.rank > 1" class="gap">1위보다 +{{ won(entry.gap) }}</small>
                </td>
              </tr>
            </tfoot>
          </table>
        </UiCard>

        <p v-for="item in result.excluded" :key="item.market.id" class="excluded">
          <UiIcon name="info-circle" />
          <template v-if="item.reason === 'over_budget'">{{ topic(item.market.name) }} 총비용 {{ won(item.total) }}이 예산을 넘어서 비교에서 뺐어요.</template>
          <template v-else>{{ topic(item.market.name) }} 같은 날 {{ item.missingName }} 가격이 없어서 비교에서 뺐어요.</template>
        </p>
      </section>

      <aside class="pick" aria-labelledby="pick-title">
        <UiCard>
          <h2 id="pick-title">어디서 살까요?</h2>
          <p class="pick__hint" id="pick-hint">구매할 시장을 골라 주세요</p>
          <div class="options" role="radiogroup" aria-labelledby="pick-title" aria-describedby="pick-hint">
            <label v-for="entry in ranked" :key="entry.market.id" class="option" :class="{ 'is-selected': entry.market.id === selectedId }">
              <input v-model="selectedId" type="radio" name="market" :value="entry.market.id">
              <span class="option__radio" aria-hidden="true" />
              <span class="option__text">
                <strong>{{ entry.market.name }}</strong>
                <small>{{ entry.rank === 1 ? '추천 · 총비용 최저' : `1위보다 +${won(entry.gap)}` }}</small>
              </span>
              <strong class="option__price">{{ won(entry.total) }}</strong>
            </label>
          </div>

          <dl v-if="selected" class="breakdown">
            <div><dt>식자재</dt><dd>{{ won(selected.itemsTotal) }}</dd></div>
            <div><dt>운송비</dt><dd>{{ won(selected.fee) }}</dd></div>
            <div class="breakdown__total"><dt>예상 총비용</dt><dd>{{ won(selected.total) }}</dd></div>
          </dl>

          <div v-if="selected && budget" class="budget">
            <div
              class="budget__bar"
              :class="{ 'is-over': remaining < 0 }"
              role="progressbar"
              aria-label="예산 사용률"
              aria-valuemin="0"
              aria-valuemax="100"
              :aria-valuenow="Math.min(usedPercent, 100)"
            >
              <span :style="{ width: `${Math.min(usedPercent, 100)}%` }" />
            </div>
            <p>
              <span>예산 {{ won(budget) }} 중 {{ usedPercent }}% 사용</span>
              <span :class="{ 'is-over': remaining < 0 }">{{ remaining < 0 ? `${won(-remaining)} 초과` : `${won(remaining)} 남아요` }}</span>
            </p>
          </div>

          <UiButton block :disabled="!selected || auth.restoring || saving" @click="save">{{ selected?.market.name }}으로 구매 계획 저장</UiButton>
          <p class="pick__note">저장하면 이 조사일의 단가가 그대로 기록돼요.</p>
        </UiCard>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.hero { display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr); overflow: hidden; border: 1px solid var(--color-border); }
.hero__body { padding: clamp(24px, 4vw, 48px); }
h1 { margin: 0; font-size: clamp(28px, 4vw, 44px); font-weight: 800; line-height: 1.2; letter-spacing: -0.04em; }
.hero__desc { margin: 12px 0 0; color: var(--color-muted); font-size: 17px; }
.hero__chips { display: flex; flex-wrap: wrap; gap: 8px; margin: 20px 0 0; padding: 0; list-style: none; }
.hero__chips li {
  display: inline-flex; align-items: center; gap: 8px; padding: 4px 14px 4px 4px;
  border: 1px solid var(--color-border); border-radius: 999px; background: var(--color-surface); font-size: 14px;
}
.hero__meta { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; margin-top: 18px; }
.hero__meta p { margin: 0; color: var(--color-muted); font-size: 14px; }
.hero__meta strong { color: var(--color-text); }
.hero__visual { display: flex; align-items: center; justify-content: center; gap: 12px; padding: 24px; background: #dfeae5; }
.hero__visual :deep(.thumb) { box-shadow: 0 1px 2px rgb(25 28 27 / 0.08), 0 12px 24px -12px rgb(25 28 27 / 0.25); }

.result { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: 28px; align-items: start; margin-top: 36px; }
.compare__head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 8px 24px; margin-bottom: 16px; }
h2 { margin: 0; font-size: 24px; letter-spacing: -0.03em; }
.compare__head p { margin: 0; color: var(--color-muted); font-size: 14px; }

.table-wrap { overflow-x: auto; }
table { width: 100%; min-width: 600px; border-collapse: collapse; font-size: 14px; }
th, td { padding: 14px 18px; text-align: right; vertical-align: middle; }
.label { width: 28%; text-align: left; font-weight: 600; }
thead th { vertical-align: bottom; border-bottom: 1px solid var(--color-border); font-weight: 400; }
thead .label { color: var(--color-muted); font-size: 13px; }
thead th .market { display: block; margin-top: 6px; font-size: 18px; font-weight: 800; letter-spacing: -0.02em; color: var(--color-text); }
.rank { color: var(--color-muted); font-size: 12px; font-weight: 700; }
thead th:not(.label) { display: table-cell; }
.is-best { background: var(--color-primary-soft); }
thead th.is-best { box-shadow: inset 0 -2px 0 var(--color-primary); }
tbody tr + tr > *, tfoot > tr > * { border-top: 1px solid var(--color-border); }
tbody td strong, tbody td small { display: block; }
tbody td small { color: var(--color-muted); font-size: 12px; font-weight: 400; }
tbody td strong { font-size: 15px; }
.lowest { margin-right: 6px; font-size: 11px; font-weight: 800; }
.is-lowest { color: var(--color-primary-hover); }
.subtotal th, .subtotal td { font-weight: 600; background-clip: padding-box; }
.subtotal td { font-weight: 700; }
td.is-priciest { background: var(--color-warning-soft); color: var(--color-warning); }
.priciest { display: block; color: var(--color-warning); font-size: 12px; font-weight: 400; }
tfoot th { padding-block: 20px; font-size: 15px; font-weight: 800; }
tfoot td { padding-block: 20px; }
.grand { display: block; font-size: 22px; letter-spacing: -0.03em; }
tfoot td.is-best .grand { color: var(--color-primary-hover); font-size: 26px; }
.gap { display: block; color: var(--color-warning); font-size: 12px; font-weight: 700; }
.excluded { display: flex; gap: 8px; margin: 14px 0 0; color: var(--color-muted); font-size: 14px; }
.excluded .bi { margin-top: 3px; }

.pick { position: sticky; top: calc(var(--header-height) + 16px); }
.pick h2 { font-size: 20px; }
.pick__hint { margin: 6px 0 16px; color: var(--color-muted); font-size: 14px; }
.options { display: grid; gap: 8px; }
.option {
  position: relative; display: grid; grid-template-columns: 20px minmax(0, 1fr) auto; align-items: center; gap: 12px;
  padding: 14px; border: 1px solid var(--color-border); border-radius: var(--radius-control); background: var(--color-surface);
  cursor: pointer; transition: border-color 0.15s, background 0.15s;
}
.option:hover { border-color: #c4cac4; }
.option.is-selected { border-color: var(--color-primary); background: var(--color-primary-soft); box-shadow: 0 0 0 1px var(--color-primary); }
.option input { position: absolute; opacity: 0; inset: 0; margin: 0; cursor: pointer; }
.option:has(input:focus-visible) { outline: 2px solid var(--color-primary); outline-offset: 3px; }
.option__radio { width: 20px; height: 20px; border: 2px solid #aab0aa; border-radius: 50%; background: var(--color-surface); transition: border-color 0.15s, box-shadow 0.15s; }
.is-selected .option__radio { border-color: var(--color-primary); box-shadow: inset 0 0 0 4px var(--color-surface), inset 0 0 0 10px var(--color-primary); }
.option__text strong, .option__text small { display: block; }
.option__text small { color: var(--color-muted); font-size: 12px; }
.option__price { font-size: 16px; }

.breakdown { display: grid; gap: 8px; margin: 20px 0 0; padding-top: 18px; border-top: 1px solid var(--color-border); }
.breakdown div { display: flex; justify-content: space-between; font-size: 14px; }
.breakdown dt { color: var(--color-muted); }
.breakdown dd { margin: 0; }
.breakdown__total { align-items: baseline; margin-top: 6px; }
.breakdown__total dt { color: var(--color-text); font-weight: 700; }
.breakdown__total dd { font-size: 28px; font-weight: 800; letter-spacing: -0.03em; }

.budget { margin: 14px 0 20px; }
.budget__bar { height: 8px; overflow: hidden; border-radius: 999px; background: var(--color-neutral-soft); }
.budget__bar span { display: block; height: 100%; border-radius: inherit; background: var(--color-primary); transition: width 0.5s var(--ease-out); }
.budget__bar.is-over span { background: var(--color-danger); }
.budget p { display: flex; justify-content: space-between; gap: 8px; margin: 8px 0 0; color: var(--color-muted); font-size: 12px; }
.budget .is-over { color: var(--color-danger); font-weight: 700; }
.pick__note { margin: 12px 0 0; color: var(--color-muted); font-size: 12px; text-align: center; }

@media (max-width: 960px) {
  .hero { grid-template-columns: 1fr; }
  .hero__visual { display: none; }
  .result { grid-template-columns: minmax(0, 1fr); }
  .pick { position: static; }
}
</style>
