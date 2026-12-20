<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { getIngredients, getPriceSummary } from '../api/ingredients'
import PageHeading from '../components/ui/PageHeading.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiCard from '../components/ui/UiCard.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiField from '../components/ui/UiField.vue'
import UiIcon from '../components/ui/UiIcon.vue'
import UiPagination from '../components/ui/UiPagination.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import { dotted, kgPrice } from '../utils/format'

const route = useRoute()
const router = useRouter()
const searchQuery = computed(() => typeof route.query.q === 'string' ? route.query.q : '')
const showAll = computed(() => route.query.all === '1')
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
const visibleIngredients = computed(() => showAll.value ? ingredients.value : priced.value)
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

watch(showAll, () => { page.value = 1 })

function setFilters(q, all) {
  router.replace({ name: 'ingredients', query: {
    ...(q.trim() ? { q: q.trim() } : {}),
    ...(all ? { all: '1' } : {}),
  } })
}

function search() {
  setFilters(searchInput.value, showAll.value)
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
  <div>
    <PageHeading title="식자재 시세" description="식자재를 검색하고 품종별 시장 시세를 확인해 보세요." />

    <UiCard class="search-card">
      <form class="search-form" @submit.prevent="search">
        <UiField label="식자재 검색" v-slot="{ controlAttrs }">
          <input v-model="searchInput" v-bind="controlAttrs" type="search" placeholder="예: 감자, 양파, 쌀">
        </UiField>
        <UiButton type="submit"><UiIcon name="search" /> 검색</UiButton>
      </form>
    </UiCard>

    <div class="list-toolbar">
      <div class="filters" aria-label="시세 보유 여부">
        <button type="button" :aria-pressed="!showAll" @click="setFilters(searchQuery, false)">
          시세 있음 <span v-if="!loading && !error">{{ priced.length }}</span>
        </button>
        <button type="button" :aria-pressed="showAll" @click="setFilters(searchQuery, true)">
          전체 품목 <span v-if="!loading && !error">{{ ingredients.length }}</span>
        </button>
      </div>
      <p v-if="!loading && !error" class="list-count" aria-live="polite">{{ visibleIngredients.length }}개 품목</p>
    </div>

    <div v-if="loading" class="ingredient-grid" role="status" aria-label="식자재 조회 중">
      <UiCard v-for="n in 6" :key="n" class="ingredient-card">
        <UiSkeleton width="45%" height="24px" />
        <UiSkeleton width="65%" height="32px" />
        <UiSkeleton width="85%" />
      </UiCard>
    </div>
    <UiCard v-else-if="error">
      <UiEmptyState title="시세를 불러오지 못했어요" description="서버 연결을 확인하고 다시 시도해 주세요." icon="exclamation-circle">
        <UiButton @click="retry++">다시 시도</UiButton>
      </UiEmptyState>
    </UiCard>
    <UiCard v-else-if="!pageItems.length">
      <UiEmptyState title="검색 결과가 없어요" description="검색어를 바꾸거나 전체 품목을 확인해 주세요." icon="search">
        <UiButton @click="setFilters('', true)">전체 품목 보기</UiButton>
      </UiEmptyState>
    </UiCard>
    <template v-else>
      <div class="ingredient-grid">
        <RouterLink v-for="item in pageItems" :key="item.id" :to="detailLink(item)" class="ingredient-link">
          <UiCard as="article" class="ingredient-card">
            <div class="ingredient-card__head">
              <h2>{{ item.name }}</h2>
              <UiIcon name="chevron-right" />
            </div>
            <template v-if="summaryById.get(item.id)?.price_per_kg != null">
              <div>
                <span class="muted">대표 시세</span>
                <p class="ingredient-price">{{ kgPrice(summaryById.get(item.id).price_per_kg) }} <small>/kg</small></p>
              </div>
              <p class="card-meta">{{ summaryById.get(item.id).market_name }}<span aria-hidden="true">·</span>{{ dotted(summaryById.get(item.id).survey_date) }}</p>
            </template>
            <template v-else>
              <p class="unavailable">수집된 시장 시세가 없어요</p>
              <p class="card-meta">품종 및 등급 확인</p>
            </template>
          </UiCard>
        </RouterLink>
      </div>
      <UiPagination v-model:page="page" :page-count="pageCount" />
    </template>
  </div>
</template>

<style scoped>
.search-form { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: end; gap: 12px; }
.search-form :deep(.ui-button) { min-height: 46px; padding-inline: 24px; }
.list-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin: 24px 0 16px; }
.filters { display: flex; gap: 4px; padding: 4px; border: 1px solid var(--color-border); border-radius: 12px; background: var(--color-neutral-soft); }
.filters button { min-height: 36px; padding: 6px 13px; border: 0; border-radius: 8px; background: transparent; color: var(--color-muted); font: inherit; font-size: 14px; font-weight: 700; cursor: pointer; }
.filters button[aria-pressed='true'] { background: var(--color-surface); color: var(--color-primary-hover); box-shadow: 0 1px 3px #191c1b14; }
.filters span { margin-inline-start: 4px; }
.list-count, .muted, .card-meta { color: var(--color-muted); font-size: 13px; }
.list-count { margin: 0; }
.ingredient-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
.ingredient-link { display: block; color: inherit; text-decoration: none; min-width: 0; border-radius: var(--radius-card); }
.ingredient-card { display: grid; gap: 16px; height: 100%; min-height: 160px; grid-template-rows: auto 1fr auto; transition: border-color .15s; }
.ingredient-link:hover .ingredient-card { border-color: var(--color-primary); }
.ingredient-card__head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.ingredient-card__head h2 { margin: 0; font-size: 20px; letter-spacing: -.025em; }
.ingredient-card__head :deep(.bi) { color: var(--color-primary); }
.ingredient-price { margin: 2px 0 0; font-size: 27px; font-weight: 800; letter-spacing: -.04em; }
.ingredient-price small { font-size: 14px; font-weight: 500; color: var(--color-muted); }
.card-meta { display: flex; flex-wrap: wrap; gap: 7px; margin: 0; padding-top: 12px; border-top: 1px solid var(--color-border); }
.unavailable { margin: 0; align-self: center; color: var(--color-muted); font-size: 15px; }
@media (max-width: 820px) { .ingredient-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 500px) { .ingredient-grid { grid-template-columns: 1fr; } .search-form :deep(.ui-button) { padding-inline: 12px; } }
</style>
