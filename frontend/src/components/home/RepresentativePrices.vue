<script setup>
import { ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { getIngredient, getIngredientPrices, getPriceSummary } from '../../api/ingredients'
import UiAlert from '../ui/UiAlert.vue'
import UiButton from '../ui/UiButton.vue'
import UiCard from '../ui/UiCard.vue'
import UiEmptyState from '../ui/UiEmptyState.vue'
import UiIcon from '../ui/UiIcon.vue'
import UiPriceChange from '../ui/UiPriceChange.vue'
import UiSkeleton from '../ui/UiSkeleton.vue'
import { dotted, kgPrice } from '../../utils/format'

const prices = ref([])
const loading = ref(true)
const error = ref(false)
const detailsError = ref(false)
const retry = ref(0)

// 홈에서 자주 찾는 식자재 세 가지를 우선 표시한다.
const preferredNames = ['양파', '파', '감자']

function selectPrices(rows) {
  const available = rows.filter(row => Number(row.price_per_kg) > 0)
  const preferred = preferredNames.flatMap(name => {
    const row = available.find(item => item.ingredient_name === name)
    return row ? [row] : []
  })
  return [...preferred, ...available.filter(row => !preferred.includes(row))].slice(0, 3)
}

async function loadPriceDetails(row, signal) {
  const id = row.ingredient_id
  const [ingredient, prices] = await Promise.allSettled([
    getIngredient(id, signal),
    getIngredientPrices(id, { variant_id: row.variant_id, date: row.survey_date, channel: 'retail' }, signal),
  ])
  const variant = ingredient.status === 'fulfilled'
    ? ingredient.value.variants.find(item => item.id === row.variant_id) : null
  // 대표 시세와 동일한 시장·조사일·품종 가격의 등락률만 표시한다.
  const marketPrice = prices.status === 'fulfilled' && prices.value.survey_date === row.survey_date
    ? prices.value.prices.find(item => item.market_name === row.market_name && Number(item.price_per_kg) === Number(row.price_per_kg))
    : null
  return {
    ...row,
    variantLabel: variant ? [variant.variety_name, variant.grade_name].filter(Boolean).join(' · ') : '',
    change: marketPrice?.change_1d_pct ?? null,
    hasError: ingredient.status === 'rejected' || prices.status === 'rejected',
  }
}

watch(retry, async (_value, _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  loading.value = true
  error.value = false
  detailsError.value = false
  try {
    const summary = await getPriceSummary(controller.signal)
    const rows = await Promise.all(selectPrices(summary).map(row => loadPriceDetails(row, controller.signal)))
    if (controller.signal.aborted) return
    prices.value = rows
    detailsError.value = rows.some(row => row.hasError)
  } catch {
    if (!controller.signal.aborted) error.value = true
  } finally {
    if (!controller.signal.aborted) loading.value = false
  }
}, { immediate: true })
</script>

<template>
  <section class="prices" aria-labelledby="prices-title">
    <header class="section-heading">
      <div><h2 id="prices-title">대표 시세</h2><p>최근 조사 기준, kg당 소매 가격</p></div>
      <UiButton :to="{ name: 'ingredients' }" variant="outline" size="small">전체 시세 보기 <UiIcon name="chevron-right" /></UiButton>
    </header>

    <div v-if="loading" class="price-grid" role="status" aria-label="대표 시세 조회 중">
      <UiCard v-for="n in 3" :key="n" class="loading-card">
        <UiSkeleton width="50%" height="24px" /><UiSkeleton height="32px" /><UiSkeleton width="70%" />
      </UiCard>
    </div>
    <UiCard v-else-if="error">
      <UiEmptyState title="대표 시세를 불러오지 못했어요" icon="exclamation-circle">
        <UiButton @click="retry++">다시 시도</UiButton>
      </UiEmptyState>
    </UiCard>
    <UiCard v-else-if="!prices.length"><UiEmptyState title="수집된 대표 시세가 없어요" icon="basket" /></UiCard>
    <template v-else>
      <UiAlert v-if="detailsError" tone="warning" class="details-error">
        일부 품종 또는 등락 정보를 불러오지 못했습니다. <button type="button" class="retry-link" @click="retry++">다시 시도</button>
      </UiAlert>
      <div class="price-grid">
        <RouterLink v-for="item in prices" :key="item.ingredient_id" class="price-link" :to="{ name: 'ingredient-detail', params: { id: item.ingredient_id }, query: { variant: item.variant_id } }">
          <UiCard as="article" class="price-card">
            <div class="price-card__head"><h3>{{ item.ingredient_name }}</h3><UiIcon name="chevron-right" /></div>
            <p v-if="item.variantLabel" class="price-meta">{{ item.variantLabel }}</p>
            <div class="price-row">
              <strong>{{ kgPrice(item.price_per_kg) }}<small> /kg</small></strong>
              <div class="daily-change"><span>전일 대비</span><UiPriceChange v-if="item.change != null" :percent="Number(item.change)" :digits="2" /><span v-else>자료 없음</span></div>
            </div>
            <p class="price-meta price-date">{{ item.market_name }} · {{ dotted(item.survey_date) }}</p>
          </UiCard>
        </RouterLink>
      </div>
    </template>
  </section>
</template>

<style scoped>
.prices { margin-top: 36px; }
.section-heading { display: flex; align-items: end; justify-content: space-between; flex-wrap: wrap; gap: 10px; margin-bottom: 14px; }
.section-heading h2 { margin: 0; font-size: 22px; letter-spacing: -.025em; }
.section-heading p { margin: 4px 0 0; font-size: 14px; color: var(--color-muted); }
.price-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
.price-link { display: block; color: inherit; text-decoration: none; border-radius: var(--radius-card); }
.price-card { display: flex; flex-direction: column; min-height: 174px; height: 100%; gap: 8px; transition: border-color .15s; }
.price-link:hover .price-card { border-color: var(--color-primary); }
.price-card__head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.price-card__head h3 { margin: 0; font-size: 20px; }
.price-card__head :deep(.bi) { color: var(--color-primary); }
.price-meta { margin: 0; font-size: 13px; color: var(--color-muted); }
.price-row { display: flex; align-items: end; justify-content: space-between; flex-wrap: wrap; gap: 8px 14px; margin-top: auto; }
.price-row > strong { font-size: 27px; letter-spacing: -.04em; }
.price-row small { font-weight: 500; font-size: 14px; color: var(--color-muted); }
.daily-change { display: grid; gap: 2px; justify-items: end; }
.daily-change > span:first-child, .daily-change > span:last-child:not(.price-change) { color: var(--color-muted); font-size: 12px; }
.price-date { padding-top: 10px; border-top: 1px solid var(--color-border); }
.loading-card { display: grid; gap: 18px; }
.details-error { margin-bottom: 14px; }
.retry-link { color: inherit; font: inherit; font-weight: 700; text-decoration: underline; background: none; border: 0; cursor: pointer; }
@media (max-width: 740px) { .price-grid { grid-template-columns: 1fr; } }
</style>
