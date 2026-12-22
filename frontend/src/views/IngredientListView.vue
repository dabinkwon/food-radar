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
import UiIcon from '../components/ui/UiIcon.vue'
import UiPagination from '../components/ui/UiPagination.vue'
import { dotted, kgPrice, marketLabel, topic } from '../utils/format'
import { ingredientCutout } from '../utils/ingredientPhotos'

// 배너 오른쪽에 놓는 장식 사진. 검색 결과와는 상관없다.
const decor = ['당근', '토마토', '양파'].map(name => ingredientCutout(name))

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
  <MarketPage calm>
    <section class="banner" aria-labelledby="list-title">
      <div class="banner__copy">
        <h1 id="list-title">식자재 시세</h1>
        <p class="lead">식자재를 검색하고 품종별 시장 시세를 확인해 보세요.</p>
        <form class="search-form" role="search" @submit.prevent="search">
          <label class="sr-only" for="ingredient-search">식자재 검색</label>
          <input id="ingredient-search" v-model="searchInput" class="ui-control" type="search" placeholder="예: 감자, 양파, 쌀">
          <StickerButton type="submit"><UiIcon name="search" /> 검색</StickerButton>
        </form>
      </div>
      <div class="banner__art" aria-hidden="true">
        <img v-for="(src, i) in decor" :key="i" :src="src" alt="" width="256" height="256" :class="`art-${i}`">
      </div>
    </section>

    <p v-if="!loading && !error && visibleIngredients.length" class="count">
      {{ searchQuery ? `‘${searchQuery}’ 검색 결과` : '시세가 있는 품목' }} {{ visibleIngredients.length }}개
    </p>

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
.banner {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(0, 0.8fr);
  align-items: center;
  gap: 24px;
  margin: clamp(20px, 3vw, 40px) 0 clamp(28px, 4vw, 44px);
  padding: clamp(28px, 4vw, 52px) clamp(24px, 4vw, 56px);
  border-radius: 28px;
  background: var(--calm-tint);
  overflow: hidden;
}
h1 { margin: 0; font-size: clamp(34px, 4.6vw, 56px); font-weight: 800; line-height: 1.15; letter-spacing: -0.04em; }
.lead { margin: 14px 0 0; color: var(--ink-soft); font-size: clamp(15px, 1.4vw, 17px); line-height: 1.65; }
.search-form { display: flex; gap: 10px; max-width: 520px; margin-top: 28px; }
.search-form .ui-control { flex: 1; min-height: 48px; }
.search-form :deep(.sticker-btn) { flex: none; }

/* 오른쪽 장식: 겹쳐 놓은 재료 사진 */
.banner__art { position: relative; min-height: 220px; }
.banner__art img { position: absolute; height: auto; filter: drop-shadow(0 14px 12px rgb(34 30 26 / 0.22)); }
.art-0 { width: 52%; left: 2%; top: 4%; }
.art-1 { width: 56%; right: 0; top: 22%; }
.art-2 { width: 46%; left: 22%; bottom: -6%; }

.count { margin: 0 0 16px; color: var(--ink-soft); font-size: 15px; }
.ingredient-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px; }
@media (max-width: 820px) {
  .banner { grid-template-columns: minmax(0, 1fr); }
  .banner__art { display: none; }
  .ingredient-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 500px) {
  .ingredient-grid { grid-template-columns: 1fr; }
  .search-form { flex-direction: column; }
  .search-form :deep(.sticker-btn) { width: 100%; }
}
</style>
