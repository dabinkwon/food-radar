<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import {
  getIngredient, getIngredientHistory, getIngredientPrices,
  getIngredientTrends, getMarkets, getPriceSummary,
} from '../api/ingredients'
import MarketPriceChart from '../components/ingredients/MarketPriceChart.vue'
import PageHeading from '../components/ui/PageHeading.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import UiBadge from '../components/ui/UiBadge.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiCard from '../components/ui/UiCard.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiField from '../components/ui/UiField.vue'
import UiPriceChange from '../components/ui/UiPriceChange.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import UiTable from '../components/ui/UiTable.vue'
import { dotted, kgPrice } from '../utils/format'

const route = useRoute()
const ingredient = ref(null)
const markets = ref([])
const variantId = ref(null)
const surveyDate = ref('')
const marketId = ref(null)
const historyFrom = ref('')
const historyTo = ref('')
const overviewLoading = ref(true)
const overviewError = ref('')
const marketError = ref(false)
const overviewRetry = ref(0)

const snapshot = ref(null)
const trend = ref(null)
const pricesLoading = ref(false)
const priceError = ref(false)
const trendError = ref(false)
const pricesRetry = ref(0)

const history = ref([])
const historyLoading = ref(false)
const historyError = ref(false)
const historyRetry = ref(0)
const historySection = ref(null)

const breadcrumbs = computed(() => [
  { label: '홈', to: { name: 'home' } },
  { label: '시세 조회', to: { name: 'ingredients' } },
  { label: ingredient.value?.name || '식자재 상세' },
])
const sortedPrices = computed(() => [...(snapshot.value?.prices || [])].sort((a, b) => {
  const priceA = a.price_per_kg == null ? Infinity : Number(a.price_per_kg)
  const priceB = b.price_per_kg == null ? Infinity : Number(b.price_per_kg)
  return priceA - priceB
}))
const lowestPrice = computed(() => sortedPrices.value.find(row => row.price_per_kg != null)?.price_per_kg ?? null)
const selectedMarket = computed(() => markets.value.find(market => market.id === marketId.value))
const invalidHistoryRange = computed(() => historyFrom.value && historyTo.value && historyFrom.value > historyTo.value)
const hasHistoryPrices = computed(() => history.value.some(row => row.price_per_kg != null))

watch([() => route.params.id, overviewRetry], async ([id], _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  overviewLoading.value = true
  overviewError.value = ''
  marketError.value = false
  ingredient.value = null
  markets.value = []
  variantId.value = null
  marketId.value = null
  surveyDate.value = ''
  historyFrom.value = ''
  historyTo.value = ''

  const [detail, marketList, summary] = await Promise.allSettled([
    getIngredient(id, controller.signal),
    getMarkets(controller.signal),
    getPriceSummary(controller.signal),
  ])
  if (controller.signal.aborted) return
  overviewLoading.value = false
  if (detail.status === 'rejected') {
    overviewError.value = detail.reason.response?.status === 404
      ? '존재하지 않는 식자재입니다.' : '식자재 정보를 불러오지 못했어요.'
    return
  }

  ingredient.value = detail.value
  const variants = detail.value.variants
  const preferredId = Number(route.query.variant)
  const representativeId = summary.status === 'fulfilled'
    ? summary.value.find(row => row.ingredient_id === detail.value.id)?.variant_id : null
  variantId.value = (
    variants.find(item => item.id === preferredId) ||
    variants.find(item => item.id === representativeId) || variants[0]
  )?.id ?? null

  if (marketList.status === 'fulfilled') {
    markets.value = marketList.value
    marketId.value = markets.value[0]?.id ?? null
  } else {
    marketError.value = true
  }
}, { immediate: true })

watch([() => ingredient.value?.id, variantId, surveyDate, pricesRetry], async ([id, variant, date], _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  snapshot.value = null
  trend.value = null
  priceError.value = false
  trendError.value = false
  pricesLoading.value = Boolean(id && variant)
  if (!id || !variant) return

  const params = { variant_id: variant, channel: 'retail', ...(date ? { date } : {}) }
  const [prices, trends] = await Promise.allSettled([
    getIngredientPrices(id, params, controller.signal),
    getIngredientTrends(id, params, controller.signal),
  ])
  if (controller.signal.aborted) return
  if (prices.status === 'fulfilled') snapshot.value = prices.value
  else priceError.value = true
  if (trends.status === 'fulfilled') trend.value = trends.value
  else trendError.value = true
  pricesLoading.value = false
}, { immediate: true })

watch(surveyDate, date => { historyTo.value = date })

watch([() => ingredient.value?.id, variantId, marketId, historyFrom, historyTo, historyRetry], async ([id, variant, market, from, to], _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  history.value = []
  historyError.value = false
  historyLoading.value = false
  if (!id || !variant || !market || invalidHistoryRange.value) return

  historyLoading.value = true
  try {
    const result = await getIngredientHistory(id, {
      variant_id: variant, market_id: market, channel: 'retail',
      ...(from ? { from } : {}), ...(to ? { to } : {}),
    }, controller.signal)
    if (!controller.signal.aborted) history.value = result.series
  } catch {
    if (!controller.signal.aborted) historyError.value = true
  } finally {
    if (!controller.signal.aborted) historyLoading.value = false
  }
}, { immediate: true })

function variantLabel(variant) {
  return [variant.variety_name, variant.grade_name].filter(Boolean).join(' · ') || '기본 품종'
}

function resetHistoryRange() {
  historyFrom.value = ''
  historyTo.value = ''
}

function showHistory(id) {
  marketId.value = id
  historySection.value?.scrollIntoView({ block: 'start' })
}
</script>

<template>
  <div>
    <PageHeading :title="ingredient?.name || '식자재 상세'" :breadcrumbs="breadcrumbs" description="품종과 등급별 시장 시세 · kg당 소매 가격" />

    <UiCard v-if="overviewLoading" role="status" aria-label="식자재 조회 중" class="loading-block">
      <UiSkeleton height="46px" />
      <UiSkeleton height="200px" />
    </UiCard>
    <UiCard v-else-if="overviewError">
      <UiEmptyState :title="overviewError" icon="exclamation-circle">
        <UiButton @click="overviewRetry++">다시 시도</UiButton>
        <UiButton :to="{ name: 'ingredients' }" variant="outline">목록으로</UiButton>
      </UiEmptyState>
    </UiCard>
    <template v-else-if="ingredient">
      <UiCard v-if="!ingredient.variants.length">
        <UiEmptyState title="조회할 품종이 없어요" description="등록된 품종·등급 정보가 없습니다." />
      </UiCard>
      <template v-else>
        <UiCard class="criteria">
          <UiField label="품종 / 등급" v-slot="{ controlAttrs }">
            <select v-model="variantId" v-bind="controlAttrs">
              <option v-for="variant in ingredient.variants" :key="variant.id" :value="variant.id">{{ variantLabel(variant) }}</option>
            </select>
          </UiField>
          <UiField label="기준 조사일" hint="선택하지 않으면 실제 최신 시세를 조회합니다." v-slot="{ controlAttrs }">
            <input v-model="surveyDate" v-bind="controlAttrs" type="date">
          </UiField>
          <UiButton variant="outline" :disabled="!surveyDate" @click="surveyDate = ''">최신 조사일</UiButton>
        </UiCard>

        <section class="detail-section" aria-labelledby="market-prices-title">
          <div class="section-heading">
            <div>
              <h2 id="market-prices-title">시장별 가격 비교</h2>
              <p v-if="snapshot?.survey_date">{{ dotted(snapshot.survey_date) }} 조사 · 소매 · 원/kg</p>
              <p v-else-if="surveyDate">{{ dotted(surveyDate) }} 기준 조회</p>
            </div>
            <UiBadge v-if="snapshot?.prices.length">{{ snapshot.prices.length }}곳 비교</UiBadge>
          </div>
          <UiCard v-if="pricesLoading" role="status" aria-label="시세 조회 중" class="loading-block">
            <UiSkeleton v-for="n in 3" :key="n" height="34px" />
          </UiCard>
          <UiCard v-else-if="priceError">
            <UiEmptyState title="시장 가격을 불러오지 못했어요" icon="exclamation-circle">
              <UiButton @click="pricesRetry++">다시 시도</UiButton>
            </UiEmptyState>
          </UiCard>
          <UiCard v-else-if="!sortedPrices.length">
            <UiEmptyState title="수집된 시장 시세가 없어요" description="다른 품종·등급이나 조사일을 선택해 주세요." icon="calendar-x">
              <UiButton v-if="surveyDate" variant="outline" @click="surveyDate = ''">최신 시세 확인</UiButton>
            </UiEmptyState>
          </UiCard>
          <UiTable v-else caption="시장별 kg당 가격과 직전 조사일 대비">
            <thead><tr><th scope="col">시장</th><th scope="col" class="num">kg당 가격</th><th scope="col" class="num">직전 조사 가격</th><th scope="col" class="num">전일 대비</th><th scope="col">가격 추이</th></tr></thead>
            <tbody>
              <tr v-for="row in sortedPrices" :key="row.market_id" :class="{ 'best-row': lowestPrice != null && Number(row.price_per_kg) === Number(lowestPrice) && row.price_per_kg != null }">
                <th scope="row">
                  <div class="market-name">{{ row.market_name }} <UiBadge v-if="row.price_per_kg != null && lowestPrice != null && Number(row.price_per_kg) === Number(lowestPrice)">최저가</UiBadge></div>
                </th>
                <td class="num current-price">{{ kgPrice(row.price_per_kg) }}</td>
                <td class="num">{{ kgPrice(row.prev_price_per_kg) }}</td>
                <td class="num"><UiPriceChange v-if="row.change_1d_pct != null" :percent="Number(row.change_1d_pct)" :digits="2" /><span v-else class="muted">—</span></td>
                <td><UiButton size="small" variant="outline" :disabled="!markets.some(market => market.id === row.market_id)" @click="showHistory(row.market_id)">추이 보기</UiButton></td>
              </tr>
            </tbody>
          </UiTable>
        </section>

        <section class="detail-section" aria-labelledby="trend-title">
          <div class="section-heading">
            <div>
              <h2 id="trend-title">평균 시세 및 등락률</h2>
              <p v-if="trend?.survey_date">{{ dotted(trend.survey_date) }} 조사</p>
            </div>
          </div>
          <UiCard v-if="pricesLoading" role="status" aria-label="평균 시세 조회 중"><UiSkeleton height="92px" /></UiCard>
          <UiCard v-else-if="trendError">
            <UiEmptyState title="평균 시세를 불러오지 못했어요" icon="exclamation-circle"><UiButton @click="pricesRetry++">다시 시도</UiButton></UiEmptyState>
          </UiCard>
          <UiCard v-else-if="!trend?.survey_date"><UiEmptyState title="해당 기준의 평균·등락 자료가 없어요" icon="bar-chart" /></UiCard>
          <div v-else class="trend-grid">
            <UiCard tone="soft" class="trend-stat"><span>kg당 평균가</span><strong>{{ kgPrice(trend.avg_price_per_kg) }}</strong></UiCard>
            <UiCard v-for="item in [{ label: '전일 대비', value: trend.change_1d_pct }, { label: '전주 대비', value: trend.change_1w_pct }, { label: '전월 대비', value: trend.change_1m_pct }]" :key="item.label" class="trend-stat">
              <span>{{ item.label }}</span>
              <strong v-if="item.value != null"><UiPriceChange :percent="Number(item.value)" :digits="2" /></strong>
              <p v-else class="no-rate">비교 자료 없음</p>
            </UiCard>
          </div>
        </section>

        <section ref="historySection" class="detail-section" aria-labelledby="history-title">
          <div class="section-heading"><div><h2 id="history-title">시장별 가격 추이</h2><p>선택한 시장의 실제 조사일별 kg당 가격</p></div></div>
          <UiCard class="history-card">
            <UiAlert v-if="marketError" tone="danger">시장 목록을 불러오지 못했습니다. <button class="retry-link" type="button" @click="overviewRetry++">다시 시도</button></UiAlert>
            <template v-else-if="markets.length">
              <div class="history-filters">
                <UiField label="시장" v-slot="{ controlAttrs }"><select v-model="marketId" v-bind="controlAttrs"><option v-for="market in markets" :key="market.id" :value="market.id">{{ market.name }}</option></select></UiField>
                <UiField label="시작일" v-slot="{ controlAttrs }"><input v-model="historyFrom" v-bind="controlAttrs" type="date"></UiField>
                <UiField label="종료일" :error="invalidHistoryRange ? '시작일 이후로 선택해 주세요.' : undefined" v-slot="{ controlAttrs }"><input v-model="historyTo" v-bind="controlAttrs" type="date"></UiField>
                <UiButton variant="outline" :disabled="!historyFrom && !historyTo" @click="resetHistoryRange">전체 기간</UiButton>
              </div>
              <div v-if="invalidHistoryRange" class="muted status-text">시작일과 종료일을 확인해 주세요.</div>
              <div v-else-if="historyLoading" class="status-text" role="status" aria-label="가격 추이 조회 중"><UiSkeleton height="240px" /></div>
              <UiEmptyState v-else-if="historyError" title="가격 추이를 불러오지 못했어요" icon="exclamation-circle"><UiButton @click="historyRetry++">다시 시도</UiButton></UiEmptyState>
              <UiEmptyState v-else-if="!hasHistoryPrices" title="수집된 추이 자료가 없어요" description="다른 시장이나 조회 기간을 선택해 주세요." icon="graph-up" />
              <template v-else>
                <p class="history-caption">{{ selectedMarket?.name }} <span class="muted">{{ dotted(history[0].survey_date) }} ~ {{ dotted(history[history.length - 1].survey_date) }}</span></p>
                <MarketPriceChart :series="history" :market-name="selectedMarket?.name || ''" />
              </template>
              <details v-if="history.length && !historyLoading" class="history-data">
                <summary>조사일별 가격 데이터 보기</summary>
                <UiTable caption="조사일별 kg당 가격">
                  <thead><tr><th scope="col">조사일</th><th scope="col" class="num">kg당 가격</th></tr></thead>
                  <tbody><tr v-for="row in history" :key="row.survey_date"><td>{{ dotted(row.survey_date) }}</td><td class="num">{{ kgPrice(row.price_per_kg) }}</td></tr></tbody>
                </UiTable>
              </details>
            </template>
            <UiEmptyState v-else title="등록된 시장이 없어요" icon="shop" />
          </UiCard>
        </section>
      </template>
    </template>
  </div>
</template>

<style scoped>
.criteria { display: grid; grid-template-columns: minmax(180px, 1fr) minmax(190px, 1fr) auto; gap: 16px; align-items: start; }
.criteria > :deep(.ui-button) { margin-top: 27px; min-height: 46px; }
.detail-section { margin-top: 32px; scroll-margin-top: calc(var(--header-height) + 16px); }
.section-heading { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 16px; margin-bottom: 14px; }
.section-heading h2 { margin: 0; font-size: 22px; letter-spacing: -.025em; }
.section-heading p { margin: 4px 0 0; color: var(--color-muted); font-size: 14px; }
.loading-block { display: grid; gap: 12px; }
.market-name { display: flex; align-items: center; gap: 8px; }
.current-price { font-weight: 800; }
.best-row > * { background: var(--color-primary-soft); }
.best-row .current-price { color: var(--color-primary-hover); }
.muted { color: var(--color-muted); }
.trend-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
.trend-stat { display: grid; gap: 12px; align-content: start; min-height: 112px; }
.trend-stat > span { color: var(--color-muted); font-size: 14px; font-weight: 600; }
.trend-stat > strong { font-size: clamp(21px, 3vw, 28px); letter-spacing: -.035em; }
.no-rate { margin: 0; color: var(--color-muted); font-size: 15px; }
.history-filters { display: grid; grid-template-columns: minmax(130px, 1fr) repeat(2, minmax(135px, 1fr)) auto; gap: 12px; align-items: start; }
.history-filters > :deep(.ui-button) { margin-top: 27px; min-height: 46px; }
.history-caption { display: flex; flex-wrap: wrap; align-items: baseline; gap: 10px; margin: 22px 0 12px; font-weight: 700; }
.history-caption .muted { font-size: 13px; font-weight: 400; }
.history-data { margin-top: 18px; }
.history-data summary { cursor: pointer; font-size: 14px; font-weight: 600; color: var(--color-primary-hover); }
.history-data[open] summary { margin-bottom: 12px; }
.status-text { margin-top: 18px; }
.retry-link { border: 0; background: transparent; color: inherit; text-decoration: underline; cursor: pointer; font: inherit; font-weight: 700; }
@media (max-width: 730px) {
  .criteria, .history-filters, .trend-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .criteria > :deep(.ui-button) { margin-top: 0; }
}
@media (max-width: 430px) {
  .criteria, .history-filters { grid-template-columns: 1fr; }
  .history-filters > :deep(.ui-button) { margin-top: 0; }
  .section-heading h2 { font-size: 20px; }
}
</style>
