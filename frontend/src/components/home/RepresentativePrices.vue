<script setup>
import { ref, watch } from 'vue'
import { getIngredient, getIngredientPrices, getPriceSummary } from '../../api/ingredients'
import MarketHeading from '../market/MarketHeading.vue'
import PaperNote from '../market/PaperNote.vue'
import PriceTag from '../market/PriceTag.vue'
import StickerButton from '../market/StickerButton.vue'
import TagRope from '../market/TagRope.vue'
import UiAlert from '../ui/UiAlert.vue'
import UiEmptyState from '../ui/UiEmptyState.vue'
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
    <MarketHeading id="prices-title" title="오늘의 가격표" note="최근 조사 기준, kg당 소매 가격">
      <StickerButton :to="{ name: 'ingredients' }" variant="ghost" size="sm">전체 시세 보기 <span aria-hidden="true">→</span></StickerButton>
    </MarketHeading>

    <TagRope v-if="loading" role="status" aria-label="대표 시세 조회 중">
      <PriceTag v-for="n in 3" :key="n" :tilt="n - 1" loading />
    </TagRope>
    <PaperNote v-else-if="error" :tilt="-0.5">
      <UiEmptyState title="대표 시세를 불러오지 못했어요" icon="exclamation-circle">
        <StickerButton size="sm" @click="retry++">다시 시도</StickerButton>
      </UiEmptyState>
    </PaperNote>
    <PaperNote v-else-if="!prices.length" :tilt="-0.5"><UiEmptyState title="수집된 대표 시세가 없어요" icon="basket" /></PaperNote>
    <template v-else>
      <UiAlert v-if="detailsError" tone="warning" class="details-error">
        일부 품종 또는 등락 정보를 불러오지 못했습니다. <button type="button" class="retry-link" @click="retry++">다시 시도</button>
      </UiAlert>
      <TagRope>
        <PriceTag
          v-for="(item, index) in prices"
          :key="item.ingredient_id"
          :tilt="index"
          :name="item.ingredient_name"
          :variant="item.variantLabel"
          :price="kgPrice(item.price_per_kg)"
          :change="item.change != null ? Number(item.change) : undefined"
          :where="`${item.market_name} · ${dotted(item.survey_date)}`"
          :to="{ name: 'ingredient-detail', params: { id: item.ingredient_id }, query: { variant: item.variant_id } }"
        />
      </TagRope>
    </template>
  </section>
</template>

<style scoped>
.prices { margin-top: clamp(28px, 4vw, 48px); }
.details-error { margin-bottom: 18px; }
.retry-link { color: inherit; font: inherit; font-weight: 700; text-decoration: underline; background: none; border: 0; cursor: pointer; }
</style>
