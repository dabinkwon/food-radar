<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  getIngredient, getIngredientHistory, getIngredientPrices,
  getIngredientTrends, getMarkets, getPriceSummary,
} from '../api/ingredients'
import MarketPriceChart from '../components/ingredients/MarketPriceChart.vue'
import LedgerTable from '../components/market/LedgerTable.vue'
import MarketHeading from '../components/market/MarketHeading.vue'
import MarketPage from '../components/market/MarketPage.vue'
import PaperNote from '../components/market/PaperNote.vue'
import Stamp from '../components/market/Stamp.vue'
import StickerButton from '../components/market/StickerButton.vue'
import IngredientThumb from '../components/recommendation/IngredientThumb.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import UiBreadcrumb from '../components/ui/UiBreadcrumb.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiField from '../components/ui/UiField.vue'
import UiPriceChange from '../components/ui/UiPriceChange.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import { useRecommendationStore } from '../stores/recommendation'
import { useToastStore } from '../stores/toast'
import { apiErrorMessage } from '../utils/errors'
import { dotted, kgPrice, marketLabel } from '../utils/format'
import { ingredientCutout } from '../utils/ingredientPhotos'

const route = useRoute()
const router = useRouter()
const recommendation = useRecommendationStore()
const toast = useToastStore()
const ingredient = ref(null)
const markets = ref([])
const variantId = ref(null)
const surveyDate = ref('')
const marketId = ref(null)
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
// 값이 전부 같거나 변동이 없으면 정보가 없는 열이라 숨긴다. 시세가 쌓여 값이 달라지면 저절로 나타난다.
const showPrevPrice = computed(() => sortedPrices.value.some(row => row.prev_price_per_kg != null && Number(row.prev_price_per_kg) !== Number(row.price_per_kg)))
const showDayChange = computed(() => sortedPrices.value.some(row => row.change_1d_pct != null && Number(row.change_1d_pct) !== 0))
const trendRates = computed(() => trend.value ? [
  { label: '전일 대비', value: trend.value.change_1d_pct },
  { label: '전주 대비', value: trend.value.change_1w_pct },
  { label: '전월 대비', value: trend.value.change_1m_pct },
] : [])
const lowestPrice = computed(() => sortedPrices.value.find(row => row.price_per_kg != null)?.price_per_kg ?? null)
const cutout = computed(() => (ingredient.value ? ingredientCutout(ingredient.value.name) : undefined))
const selectedMarket = computed(() => markets.value.find(market => market.id === marketId.value))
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

watch([() => ingredient.value?.id, variantId, marketId, historyTo, historyRetry], async ([id, variant, market, to], _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  history.value = []
  historyError.value = false
  historyLoading.value = false
  if (!id || !variant || !market) return

  historyLoading.value = true
  try {
    const result = await getIngredientHistory(id, {
      variant_id: variant, market_id: market, channel: 'retail',
      ...(to ? { to } : {}),
    }, controller.signal)
    if (!controller.signal.aborted) history.value = result.series
  } catch {
    if (!controller.signal.aborted) historyError.value = true
  } finally {
    if (!controller.signal.aborted) historyLoading.value = false
  }
}, { immediate: true })

// 지금 보는 품목과 품종을 구매 추천의 장보기 목록에 담고 추천 화면으로 넘어간다.
const starting = ref(false)
async function startRecommendation() {
  if (!ingredient.value || starting.value) return
  starting.value = true
  try {
    const added = await recommendation.addItem(ingredient.value.id, variantId.value)
    if (added.status === 'unavailable') {
      toast.info('이 품목은 시장 여러 곳이 같은 날 파는 시세가 없어서 구매 추천으로 비교할 수 없어요.')
      return
    }
    if (added.variantFallback) {
      toast.info('보고 있던 품종은 비교할 수 없어서, 비교할 수 있는 품종으로 담았어요. 추천 화면에서 바꿀 수 있어요.')
    }
    router.push({ name: 'recommendations' })
  } catch (error) {
    toast.error(apiErrorMessage(error, '품목을 담지 못했어요. 잠시 후 다시 시도해 주세요.'))
  } finally {
    starting.value = false
  }
}

function variantLabel(variant) {
  return [variant.variety_name, variant.grade_name].filter(Boolean).join(' · ') || '기본 품종'
}

function showHistory(id) {
  marketId.value = id
  historySection.value?.scrollIntoView({ block: 'start' })
}
</script>

<template>
  <MarketPage calm>
    <UiBreadcrumb :items="breadcrumbs" />
    <section class="banner" aria-labelledby="detail-title">
      <div class="banner__copy">
        <h1 id="detail-title">{{ ingredient?.name || '식자재 상세' }}</h1>
        <p class="lead">품종과 등급별 시장 시세 · kg당 소매 가격</p>
        <StickerButton v-if="ingredient?.variants.length" :disabled="starting" @click="startRecommendation">
          {{ starting ? '담는 중…' : '이 품목으로 구매 추천' }}
        </StickerButton>
      </div>
      <img v-if="cutout" class="banner__img" :src="cutout" alt="" width="256" height="256">
      <IngredientThumb v-else-if="ingredient" class="banner__thumb" :name="ingredient.name" :size="120" />
    </section>

    <PaperNote v-if="overviewLoading" role="status" aria-label="식자재 조회 중" class="loading-block">
      <UiSkeleton height="46px" />
      <UiSkeleton height="200px" />
    </PaperNote>
    <PaperNote v-else-if="overviewError">
      <UiEmptyState :title="overviewError" icon="exclamation-circle">
        <StickerButton size="sm" @click="overviewRetry++">다시 시도</StickerButton>
        <StickerButton size="sm" variant="ghost" :to="{ name: 'ingredients' }">목록으로</StickerButton>
      </UiEmptyState>
    </PaperNote>
    <template v-else-if="ingredient">
      <PaperNote v-if="!ingredient.variants.length">
        <UiEmptyState title="조회할 품종이 없어요" description="등록된 품종·등급 정보가 없습니다." />
      </PaperNote>
      <template v-else>
        <PaperNote class="criteria">
          <UiField label="품종 / 등급" v-slot="{ controlAttrs }">
            <select v-model="variantId" v-bind="controlAttrs">
              <option v-for="variant in ingredient.variants" :key="variant.id" :value="variant.id">{{ variantLabel(variant) }}</option>
            </select>
          </UiField>
          <UiField label="기준 조사일" hint="선택하지 않으면 실제 최신 시세를 조회합니다." v-slot="{ controlAttrs }">
            <input v-model="surveyDate" v-bind="controlAttrs" type="date">
          </UiField>
          <StickerButton variant="ghost" size="sm" :disabled="!surveyDate" @click="surveyDate = ''">최신 조사일</StickerButton>
        </PaperNote>

        <section class="detail-section" aria-labelledby="market-prices-title">
          <MarketHeading
            id="market-prices-title"
            title="시장별 가격 비교"
            :note="snapshot?.survey_date ? `${dotted(snapshot.survey_date)} 조사 · 소매 · 원/kg` : surveyDate ? `${dotted(surveyDate)} 기준 조회` : ''"
          />
          <PaperNote v-if="pricesLoading" role="status" aria-label="시세 조회 중" class="loading-block">
            <UiSkeleton v-for="n in 3" :key="n" height="34px" />
          </PaperNote>
          <PaperNote v-else-if="priceError">
            <UiEmptyState title="시장 가격을 불러오지 못했어요" icon="exclamation-circle">
              <StickerButton size="sm" @click="pricesRetry++">다시 시도</StickerButton>
            </UiEmptyState>
          </PaperNote>
          <PaperNote v-else-if="!sortedPrices.length">
            <UiEmptyState title="수집된 시장 시세가 없어요" description="다른 품종·등급이나 조사일을 선택해 주세요." icon="calendar-x">
              <StickerButton v-if="surveyDate" size="sm" variant="ghost" @click="surveyDate = ''">최신 시세 확인</StickerButton>
            </UiEmptyState>
          </PaperNote>
          <LedgerTable v-else caption="시장별 kg당 가격과 직전 조사일 대비">
            <thead><tr><th scope="col">시장</th><th scope="col" class="num">kg당 가격</th><th v-if="showPrevPrice" scope="col" class="num col-prev">직전 조사 가격</th><th v-if="showDayChange" scope="col" class="num col-change">전일 대비</th><th scope="col">가격 추이</th></tr></thead>
            <tbody>
              <tr v-for="row in sortedPrices" :key="row.market_id" :class="{ 'best-row': lowestPrice != null && Number(row.price_per_kg) === Number(lowestPrice) && row.price_per_kg != null }">
                <th scope="row">
                  <div class="market-name">{{ marketLabel(row.market_name) }} <Stamp v-if="row.price_per_kg != null && lowestPrice != null && Number(row.price_per_kg) === Number(lowestPrice)" tone="marker">최저가</Stamp></div>
                </th>
                <td class="num current-price">{{ kgPrice(row.price_per_kg) }}</td>
                <td v-if="showPrevPrice" class="num col-prev">{{ kgPrice(row.prev_price_per_kg) }}</td>
                <td v-if="showDayChange" class="num col-change"><UiPriceChange v-if="row.change_1d_pct != null" :percent="Number(row.change_1d_pct)" :digits="2" /><span v-else class="muted">—</span></td>
                <td><StickerButton size="sm" variant="ghost" :disabled="!markets.some(market => market.id === row.market_id)" @click="showHistory(row.market_id)">추이 보기</StickerButton></td>
              </tr>
            </tbody>
          </LedgerTable>

          <!-- 평균 시세와 등락률은 표와 같은 날의 자료라 표 아래에 한 줄로 붙인다 -->
          <PaperNote v-if="trend?.survey_date" class="trend-strip" :padded="false" role="group" aria-label="평균 시세 및 등락률">
            <p class="trend-strip__avg"><span>kg당 평균가</span><strong>{{ kgPrice(trend.avg_price_per_kg) }}</strong></p>
            <ul class="trend-strip__rates">
              <li v-for="item in trendRates" :key="item.label">
                <span>{{ item.label }}</span>
                <UiPriceChange v-if="item.value != null" :percent="Number(item.value)" :digits="2" />
                <span v-else class="no-rate">자료 없음</span>
              </li>
            </ul>
          </PaperNote>
          <p v-else-if="trendError" class="trend-note">평균 시세를 불러오지 못했어요. <button class="retry-link" type="button" @click="pricesRetry++">다시 시도</button></p>
        </section>

        <section ref="historySection" class="detail-section" aria-labelledby="history-title">
          <MarketHeading id="history-title" title="시장별 가격 추이" note="선택한 시장의 실제 조사일별 kg당 가격" />
          <PaperNote class="history-card">
            <UiAlert v-if="marketError" tone="danger">시장 목록을 불러오지 못했습니다. <button class="retry-link" type="button" @click="overviewRetry++">다시 시도</button></UiAlert>
            <template v-else-if="markets.length">
              <div class="history-filters">
                <UiField label="시장" v-slot="{ controlAttrs }"><select v-model="marketId" v-bind="controlAttrs"><option v-for="market in markets" :key="market.id" :value="market.id">{{ marketLabel(market.name) }}</option></select></UiField>
              </div>
              <div v-if="historyLoading" class="status-text" role="status" aria-label="가격 추이 조회 중"><UiSkeleton height="240px" /></div>
              <UiEmptyState v-else-if="historyError" title="가격 추이를 불러오지 못했어요" icon="exclamation-circle"><StickerButton size="sm" @click="historyRetry++">다시 시도</StickerButton></UiEmptyState>
              <UiEmptyState v-else-if="!hasHistoryPrices" title="수집된 추이 자료가 없어요" description="다른 시장을 선택해 주세요." icon="graph-up" />
              <template v-else>
                <p class="history-caption">{{ marketLabel(selectedMarket?.name) }} <span class="muted">{{ dotted(history[0].survey_date) }} ~ {{ dotted(history[history.length - 1].survey_date) }}</span></p>
                <MarketPriceChart :series="history" :market-name="marketLabel(selectedMarket?.name) || ''" />
              </template>
              <details v-if="history.length && !historyLoading" class="history-data">
                <summary>조사일별 가격 데이터 보기</summary>
                <LedgerTable caption="조사일별 kg당 가격">
                  <thead><tr><th scope="col">조사일</th><th scope="col" class="num">kg당 가격</th></tr></thead>
                  <tbody><tr v-for="row in history" :key="row.survey_date"><td>{{ dotted(row.survey_date) }}</td><td class="num">{{ kgPrice(row.price_per_kg) }}</td></tr></tbody>
                </LedgerTable>
              </details>
            </template>
            <UiEmptyState v-else title="등록된 시장이 없어요" icon="shop" />
          </PaperNote>
        </section>
      </template>
    </template>
  </MarketPage>
</template>

<style scoped>
.banner {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 24px;
  margin: 0 0 clamp(24px, 3vw, 36px);
  padding: clamp(26px, 3.6vw, 44px) clamp(24px, 4vw, 56px);
  border-radius: 28px;
  background: var(--calm-tint);
}
h1 { margin: 0; font-size: clamp(32px, 4.4vw, 52px); font-weight: 800; line-height: 1.15; letter-spacing: -0.04em; }
.lead { margin: 12px 0 24px; color: var(--ink-soft); font-size: clamp(15px, 1.4vw, 17px); }
.banner__img { width: clamp(130px, 18vw, 220px); height: auto; filter: drop-shadow(0 14px 12px rgb(34 30 26 / 0.22)); }
.banner__thumb { margin-right: 12px; }
.criteria { display: grid; grid-template-columns: minmax(180px, 1fr) minmax(190px, 1fr) auto; gap: 16px; align-items: start; }
.criteria > :deep(.sticker-btn) { margin-top: 31px; }
.detail-section { margin-top: 40px; scroll-margin-top: calc(var(--header-height) + 16px); }
.loading-block { display: grid; gap: 12px; }
.market-name { display: flex; align-items: center; gap: 10px; }
.current-price { font-size: 18px; font-weight: 800; }
.best-row > * { background: #fff; }
.best-row .current-price { color: var(--calm-button); }
.muted { color: var(--ink-soft); }
.trend-strip { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 36px; margin-top: 22px; padding: 16px 26px; }
.trend-strip__avg { display: flex; align-items: baseline; gap: 12px; margin: 0; }
.trend-strip__avg span { color: var(--ink-soft); font-size: 15px; }
.trend-strip__avg strong { color: var(--calm-ink); font-size: 26px; font-weight: 800; letter-spacing: -0.03em; }
.trend-strip__rates { display: flex; flex-wrap: wrap; gap: 8px 28px; margin: 0; padding: 0; list-style: none; }
.trend-strip__rates li { display: flex; align-items: baseline; gap: 8px; font-size: 15px; }
.trend-strip__rates li > span:first-child { color: var(--ink-soft); font-size: 14px; }
.no-rate { color: var(--ink-soft); font-size: 14px; }
.trend-note { margin: 16px 0 0; color: var(--ink-soft); font-size: 14px; }
.history-filters { max-width: 320px; }
.history-caption { display: flex; flex-wrap: wrap; align-items: baseline; gap: 10px; margin: 24px 0 12px; font-size: 18px; font-weight: 700; }
.history-caption .muted { font-size: 14px; font-weight: 400; }
.history-data { margin-top: 20px; }
.history-data summary { cursor: pointer; color: var(--calm-button); font-size: 15px; font-weight: 700; }
.history-data[open] summary { margin-bottom: 12px; }
.status-text { margin-top: 18px; }
.retry-link { border: 0; background: transparent; color: inherit; text-decoration: underline; cursor: pointer; font: inherit; font-weight: 700; }
@media (max-width: 730px) {
  .criteria { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .criteria > :deep(.sticker-btn) { margin-top: 0; }
}
@media (max-width: 560px) {
  .banner { grid-template-columns: minmax(0, 1fr); }
  .banner__img, .banner__thumb { display: none; }
}
@media (max-width: 430px) {
  .criteria { grid-template-columns: 1fr; }
}
/* 좁은 화면에서는 "직전 조사 가격"과 "전일 대비" 열을 숨긴다(아래 평균 시세 영역에 같은 정보가 있다) */
@media (max-width: 640px) {
  .col-prev, .col-change { display: none; }
}
</style>
