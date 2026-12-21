<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getIngredients, getPriceSummary } from '../api/ingredients'
import MarketHeading from '../components/market/MarketHeading.vue'
import MarketPage from '../components/market/MarketPage.vue'
import PaperNote from '../components/market/PaperNote.vue'
import PriceTag from '../components/market/PriceTag.vue'
import StickerButton from '../components/market/StickerButton.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiField from '../components/ui/UiField.vue'
import UiIcon from '../components/ui/UiIcon.vue'
import UiPagination from '../components/ui/UiPagination.vue'
import { dotted, kgPrice, marketLabel, topic } from '../utils/format'

const route = useRoute()
const router = useRouter()
const searchQuery = computed(() => typeof route.query.q === 'string' ? route.query.q : '')
const searchInput = ref('')
const ingredients = ref([])
const summaries = ref([])
const loading = ref(true)
const error = ref(false)
const retry = ref(0)
const page = ref(1)
const pageSize = 12

const summaryById = computed(() => new Map(summaries.value.map(row => [row.ingredient_id, row])))
const priced = computed(() => ingredients.value.filter(item => {
  const summary = summaryById.value.get(item.id)
  return summary?.price_per_kg != null && Number(summary.price_per_kg) > 0
}))
// 시세가 수집되지 않은 품목은 눌러도 빈 화면뿐이라 목록에서 뺀다.
const visibleIngredients = priced
const pageCount = computed(() => Math.ceil(visibleIngredients.value.length / pageSize))
const pageItems = computed(() => visibleIngredients.value.slice((page.value - 1) * pageSize, page.value * pageSize))

watch([searchQuery, retry], async ([q], _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  searchInput.value = q
  loading.value = true
  error.value = false
  page.value = 1
  try {
    const [items, prices] = await Promise.all([
      getIngredients(q, controller.signal),
      getPriceSummary(controller.signal),
    ])
    if (!controller.signal.aborted) {
      ingredients.value = items
      summaries.value = prices
    }
  } catch {
    if (!controller.signal.aborted) error.value = true
  } finally {
    if (!controller.signal.aborted) loading.value = false
  }
}, { immediate: true })

function setSearch(q) {
  router.replace({ name: 'ingredients', query: q.trim() ? { q: q.trim() } : {} })
}

function search() {
  setSearch(searchInput.value)
}

// 검색어와 이름이 맞는 품목은 있지만 시세가 수집된 것은 하나도 없는 경우
const unpricedMatch = computed(() => Boolean(searchQuery.value) && ingredients.value.length > 0 && priced.value.length === 0)

// 가격표에 쓸 가격. 같은 날 여러 시장을 비교할 수 있으면 가장 싼 값을, 아니면 대표 시세를 보여 준다.
// (대표 시세는 한 시장의 값이라, 그대로 쓰면 상세 화면의 최저가와 어긋난다.)
function lowestOf(summary) {
  return summary?.market_count > 1 && summary.lowest_price_per_kg != null
}
function priceOf(item) {
  const summary = summaryById.value.get(item.id)
  if (summary?.price_per_kg == null) return undefined
  return kgPrice(lowestOf(summary) ? summary.lowest_price_per_kg : summary.price_per_kg)
}
function noteOf(item) {
  const summary = summaryById.value.get(item.id)
  return lowestOf(summary) ? `소매 ${summary.market_count}곳 중 최저가` : undefined
}
function whereOf(item) {
  const summary = summaryById.value.get(item.id)
  if (summary?.price_per_kg == null) return '품종 및 등급 확인'
  const market = lowestOf(summary) ? summary.lowest_market_name : summary.market_name
  return `${marketLabel(market)} · ${dotted(summary.survey_date)}`
}

function detailLink(item) {
  const summary = summaryById.value.get(item.id)
  return {
    name: 'ingredient-detail', params: { id: item.id },
    query: summary ? { variant: summary.variant_id } : {},
  }
}
</script>

<template>
  <MarketPage>
    <MarketHeading level="h1" title="식자재 시세" note="식자재를 검색하고 품종별 시장 시세를 확인해 보세요." />

    <PaperNote class="search-card">
      <form class="search-form" @submit.prevent="search">
        <UiField label="식자재 검색" v-slot="{ controlAttrs }">
          <input v-model="searchInput" v-bind="controlAttrs" type="search" placeholder="예: 감자, 양파, 쌀">
        </UiField>
        <StickerButton type="submit"><UiIcon name="search" /> 검색</StickerButton>
      </form>
    </PaperNote>

    <div v-if="loading" class="ingredient-grid" role="status" aria-label="식자재 조회 중">
      <PriceTag v-for="n in 6" :key="n" :tilt="n - 1" :hang="false" loading />
    </div>
    <PaperNote v-else-if="error">
      <UiEmptyState title="시세를 불러오지 못했어요" description="서버 연결을 확인하고 다시 시도해 주세요." icon="exclamation-circle">
        <StickerButton size="sm" @click="retry++">다시 시도</StickerButton>
      </UiEmptyState>
    </PaperNote>
    <PaperNote v-else-if="!pageItems.length">
      <UiEmptyState
        v-if="unpricedMatch"
        :title="`${topic(searchQuery)} 시세가 수집되지 않았어요`"
        description="서울 소매 시장에서 같은 날 시세가 확인된 자료가 없는 품목이에요. 다른 품목을 검색해 보세요."
        icon="calendar-x"
      >
        <StickerButton size="sm" @click="setSearch('')">전체 시세 보기</StickerButton>
      </UiEmptyState>
      <UiEmptyState v-else title="검색 결과가 없어요" description="검색어를 바꿔 다시 찾아보세요." icon="search">
        <StickerButton size="sm" @click="setSearch('')">전체 시세 보기</StickerButton>
      </UiEmptyState>
    </PaperNote>
    <template v-else>
      <div class="ingredient-grid">
        <PriceTag
          v-for="(item, index) in pageItems"
          :key="item.id"
          heading-level="h2"
          :hang="false"
          :tilt="index"
          :name="item.name"
          :variant="noteOf(item)"
          :price="priceOf(item)"
          :show-change="false"
          :where="whereOf(item)"
          :to="detailLink(item)"
        />
      </div>
      <UiPagination v-model:page="page" :page-count="pageCount" />
    </template>
  </MarketPage>
</template>

<style scoped>
.search-form { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: end; gap: 12px; }
.search-form :deep(.sticker-btn) { min-height: 46px; padding-inline: 24px; }
.search-card { margin-bottom: 40px; }
.ingredient-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 30px 26px; padding-inline: 4px; }
@media (max-width: 820px) { .ingredient-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 500px) { .ingredient-grid { grid-template-columns: 1fr; } .search-form :deep(.sticker-btn) { padding-inline: 14px; } }
</style>
