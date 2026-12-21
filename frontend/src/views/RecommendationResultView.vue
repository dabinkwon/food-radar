<script setup>
import { computed, ref, watchEffect } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import IngredientLine from '../components/recommendation/IngredientLine.vue'
import IngredientThumb from '../components/recommendation/IngredientThumb.vue'
import LedgerTable from '../components/market/LedgerTable.vue'
import MarketHeading from '../components/market/MarketHeading.vue'
import MarketPage from '../components/market/MarketPage.vue'
import PaperNote from '../components/market/PaperNote.vue'
import Stamp from '../components/market/Stamp.vue'
import StickerButton from '../components/market/StickerButton.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiIcon from '../components/ui/UiIcon.vue'
import { useAuthStore } from '../stores/auth'
import { useRecommendationStore } from '../stores/recommendation'
import { usePurchaseStore } from '../stores/purchases'
import { useToastStore } from '../stores/toast'
import { apiErrorMessage } from '../utils/errors'
import { todayISO, topic, won, withRo } from '../utils/format'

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

const insight = computed(() => {
  if (!best.value) return ''
  const cheapest = result.value?.cheapestItemsMarket
  if (cheapest && cheapest.market.id !== best.value.market.id) {
    return `${topic(cheapest.market.name)} 식자재가 제일 싸지만 운송비 때문에 ${cheapest.rank}위예요.`
  }
  return `${topic(best.value.market.name)} 식자재도 총비용도 가장 낮아요.`
})

// 예산이 모자라 후보가 하나도 없을 때, 가장 싼 시장이 얼마나 모자란지 알려 준다.
const shortfall = computed(() => {
  if (ranked.value.length) return null
  const over = (result.value?.excluded ?? []).filter((e) => e.reason === 'over_budget' && e.total != null)
  if (!over.length) return null
  const cheapest = over.reduce((a, b) => (a.total <= b.total ? a : b))
  return { market: cheapest.market.name, total: cheapest.total, gap: cheapest.total - budget.value }
})

// 조사일이 며칠 전이면 "오늘 시세"로 오해하지 않도록 알려 준다.
const freshness = computed(() => {
  const surveyDate = result.value?.surveyDate
  if (!surveyDate) return ''
  const days = Math.round((Date.parse(`${todayISO()}T00:00:00Z`) - Date.parse(`${surveyDate}T00:00:00Z`)) / 86400000)
  return days >= 3 ? `조사일이 ${days}일 전이에요. 오늘 실제 가격과 다를 수 있어요.` : ''
})

// 익명 소매점이 결과에 있으면 이름이 가려진 이유를 한 줄 알려 준다.
const hasAnonymous = computed(() => ranked.value.some((e) => e.market.name.startsWith('소매점')))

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
      budget_krw: result.value.budget || null,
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
  <MarketPage>
    <PaperNote v-if="!result">
      <UiEmptyState title="비교할 품목이 없어요" description="장볼 품목과 예산을 먼저 입력해 주세요." icon="basket">
        <StickerButton size="sm" :to="{ name: 'recommendations' }">조건 입력하러 가기</StickerButton>
      </UiEmptyState>
    </PaperNote>

    <template v-else>
      <header class="summary-head">
        <MarketHeading level="h1" title="어느 시장이 제일 쌀까요?" :note="`${surveyLabel} ${channelLabel}에 운송비까지 더해서 비교했어요.`">
          <StickerButton variant="ghost" size="sm" :to="{ name: 'recommendations' }"><UiIcon name="pencil" />조건 수정</StickerButton>
        </MarketHeading>
        <p class="meta">{{ result.regionName }} · 예산 <strong>{{ budget ? won(budget) : '제한 없음' }}</strong> · 운송비 {{ result.feeCount }}곳 입력</p>
        <p v-if="freshness" class="freshness"><UiIcon name="clock-history" /> {{ freshness }}</p>
      </header>

      <PaperNote v-if="!ranked.length" class="empty-result">
        <UiEmptyState
          v-if="shortfall"
          title="예산이 부족해요"
          :description="`가장 저렴한 ${shortfall.market}도 ${won(shortfall.total)}이에요. 예산보다 ${won(shortfall.gap)} 더 들어요. 예산을 늘리거나 품목을 줄여 보세요.`"
          icon="wallet2"
        >
          <StickerButton size="sm" :to="{ name: 'recommendations' }">조건 수정</StickerButton>
        </UiEmptyState>
        <UiEmptyState
          v-else
          title="비교할 수 있는 시장이 없어요"
          description="선택한 품목의 가격이 모두 조사된 시장이 없어요. 품목을 바꿔 보세요."
          icon="shop"
        >
          <StickerButton size="sm" :to="{ name: 'recommendations' }">조건 수정</StickerButton>
        </UiEmptyState>
      </PaperNote>

      <div v-else class="result">
        <section class="compare" aria-labelledby="compare-title">
          <MarketHeading id="compare-title" title="시장별 비교" :note="insight" />

          <!-- 넓은 화면: 품목 × 시장 표 -->
          <LedgerTable class="compare-table" caption="시장별 품목 가격, 운송비와 예상 총비용 비교">
            <thead>
              <tr>
                <th scope="col" class="label">품목</th>
                <th v-for="entry in ranked" :key="entry.market.id" scope="col" :class="{ 'is-best': entry.rank === 1 }">
                  <Stamp v-if="entry.rank === 1" tone="marker">추천 1위</Stamp>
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
              <tr class="grand-row">
                <th scope="row" class="label">예상 총비용</th>
                <td v-for="entry in ranked" :key="entry.market.id" :class="{ 'is-best': entry.rank === 1 }">
                  <strong class="grand">{{ won(entry.total) }}</strong>
                  <small v-if="entry.rank > 1" class="gap">1위보다 +{{ won(entry.gap) }}</small>
                </td>
              </tr>
            </tbody>
          </LedgerTable>

          <!-- 좁은 화면: 시장마다 카드 한 장. 표를 옆으로 밀지 않아도 세 곳이 모두 보인다 -->
          <ol class="compare-cards" aria-label="시장별 비교">
            <li v-for="entry in ranked" :key="entry.market.id">
              <PaperNote :tape="entry.rank === 1" class="mcard" :class="{ 'is-best': entry.rank === 1 }">
                <div class="mcard__head">
                  <Stamp v-if="entry.rank === 1" tone="marker">추천 1위</Stamp>
                  <Stamp v-else tone="ink" dashed>{{ entry.rank }}위</Stamp>
                  <strong class="mcard__market">{{ entry.market.name }}</strong>
                </div>
                <p class="mcard__total">{{ won(entry.total) }}</p>
                <p v-if="entry.rank > 1" class="mcard__gap">1위보다 +{{ won(entry.gap) }}</p>
                <ul class="mcard__lines">
                  <li v-for="(line, i) in entry.lines" :key="line.ingredientId">
                    <span class="mcard__item">
                      <IngredientThumb :name="line.ingredient.name" :image="line.ingredient.image" :tone="line.ingredient.tone" :size="38" />
                      <span>{{ line.ingredient.name }} {{ line.kg }}kg <small>kg당 {{ won(line.kgPrice) }}</small></span>
                    </span>
                    <strong>
                      <span v-if="line.kgPrice === result.cheapestLine[i]" class="lowest">최저</span>{{ won(line.subtotal) }}
                    </strong>
                  </li>
                </ul>
                <dl class="mcard__sum">
                  <div><dt>식자재 합계</dt><dd>{{ won(entry.itemsTotal) }}</dd></div>
                  <div><dt>운송비</dt><dd :class="{ 'is-priciest': entry.fee === result.maxFee && result.maxFee > minFee }">{{ won(entry.fee) }}</dd></div>
                </dl>
              </PaperNote>
            </li>
          </ol>

          <p v-for="item in result.excluded" :key="item.market.id" class="excluded">
            <UiIcon name="info-circle" />
            <template v-if="item.reason === 'over_budget'">{{ topic(item.market.name) }} 총비용 {{ won(item.total) }}이 예산을 넘어서 비교에서 뺐어요.</template>
            <template v-else>{{ topic(item.market.name) }} 같은 날 {{ item.missingName }} 가격이 없어서 비교에서 뺐어요.</template>
          </p>
          <p v-if="hasAnonymous" class="footnote">"소매점 B·C·E·I"는 공공데이터에서 업체명이 공개되지 않은 소매점이에요. 이름만 가려져 있고, 서로 다른 시장입니다.</p>
        </section>

        <aside class="pick" aria-labelledby="pick-title">
          <PaperNote tape>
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
            <StickerButton block :disabled="!selected || auth.restoring || saving" @click="save">{{ selected ? withRo(selected.market.name) : '' }} 구매 계획 저장</StickerButton>
            <p class="pick__note">저장하면 이 조사일의 단가가 그대로 기록돼요.</p>
          </PaperNote>
        </aside>
      </div>
    </template>
  </MarketPage>
</template>

<style scoped>
.summary-head { margin-bottom: 30px; }
.summary-head :deep(.market-heading) { margin-bottom: 16px; }
.meta { margin: 0; color: var(--ink-soft); font-size: 15px; }
.meta strong { color: var(--ink); }
.freshness { display: inline-flex; align-items: center; gap: 6px; margin: 10px 0 0; padding: 3px 12px; border: 2px dashed var(--marker-ink); border-radius: 8px; color: var(--marker-ink); font-size: 14px; font-weight: 700; }
.empty-result { max-width: 640px; }

.result { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 30px; align-items: start; }

/* ───────── 넓은 화면: 비교 표 ───────── */
.label { width: 22%; }
/* 품목 칸의 보조 설명은 간판 글꼴이 아니라 본문 글꼴로 */
.label :deep(small) { font-family: "Pretendard", "Noto Sans KR", "Malgun Gothic", system-ui, sans-serif; }
th.is-best, td.is-best { background: #fff4d6; }
thead th.is-best { border-bottom-color: var(--marker); }
.rank { display: block; color: var(--ink-soft); font-family: var(--font-display); font-size: 16px; font-weight: 400; }
.market { display: block; margin-top: 2px; color: var(--ink); font-family: var(--font-display); font-size: 20px; font-weight: 400; }
td strong, td small { display: block; }
td small { color: var(--ink-soft); font-size: 12px; }
.lowest { display: inline-block; margin-right: 6px; padding: 0 6px; border: 1.5px solid var(--marker-ink); border-radius: 4px; color: var(--marker-ink); font-size: 11px; font-weight: 700; vertical-align: 2px; }
.is-lowest { color: var(--marker-ink); }
.subtotal td { color: var(--ink-soft); }
.is-priciest { color: var(--marker-ink); }
.priciest { color: var(--marker-ink); font-weight: 700; }
.grand-row th, .grand-row td { padding-block: 18px; border-top: 2px solid var(--ink); }
.grand { font-family: var(--font-display); font-size: 26px; font-weight: 400; letter-spacing: -0.02em; }
td.is-best .grand { color: var(--marker); }
.gap { margin-top: 2px; }

/* ───────── 좁은 화면: 시장별 카드 ───────── */
.compare-cards { display: none; margin: 0; padding: 0; list-style: none; gap: 26px; }
.mcard.is-best { background: #fffaea; }
.mcard__head { display: flex; align-items: center; gap: 12px; }
.mcard__market { font-family: var(--font-display); font-size: 24px; font-weight: 400; }
.mcard__total { margin: 10px 0 0; color: var(--marker); font-family: var(--font-display); font-size: 40px; line-height: 1.1; letter-spacing: -0.02em; }
.mcard__gap { margin: 2px 0 0; color: var(--ink-soft); font-size: 14px; }
.mcard__lines { margin: 14px 0 0; padding: 0; list-style: none; }
.mcard__lines li { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding-block: 8px; border-top: 2px dotted rgb(42 31 23 / 0.28); font-size: 15px; }
.mcard__item { display: flex; align-items: center; gap: 8px; min-width: 0; }
.mcard__lines small { display: block; color: var(--ink-soft); font-size: 12px; }
.mcard__sum { display: grid; gap: 6px; margin: 8px 0 0; padding-top: 10px; border-top: 2px solid var(--ink); font-size: 14px; }
.mcard__sum div { display: flex; justify-content: space-between; }
.mcard__sum dt { color: var(--ink-soft); }
.mcard__sum dd { margin: 0; font-weight: 700; }

.excluded { display: flex; gap: 8px; margin: 16px 0 0; color: var(--ink-soft); font-size: 14px; }
.excluded .bi { margin-top: 3px; }
.footnote { margin: 14px 0 0; color: var(--ink-soft); font-family: var(--font-note); font-size: 19px; font-weight: 700; letter-spacing: -0.03em; }

/* ───────── 오른쪽: 시장 고르기 ───────── */
.pick { position: sticky; top: calc(var(--header-height) + 16px); }
.pick h2 { margin: 0; font-family: var(--font-display); font-size: 28px; font-weight: 400; }
.pick__hint { margin: 4px 0 16px; color: var(--ink-soft); font-family: var(--font-note); font-size: 20px; font-weight: 700; letter-spacing: -0.03em; }
.options { display: grid; gap: 10px; }
.option {
  position: relative; display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 12px;
  padding: 12px 14px; border: 2px dashed var(--ink-soft); border-radius: 10px; background: var(--tag); cursor: pointer;
  transition: background 0.12s;
}
.option:hover { background: #fff4d6; }
.option.is-selected { border: 2px solid var(--ink); background: #fff4d6; box-shadow: 3px 3px 0 var(--ink); }
.option input { position: absolute; opacity: 0; inset: 0; cursor: pointer; }
.option:has(input:focus-visible) { outline: 3px solid var(--leaf); outline-offset: 3px; }
.option__radio { width: 20px; height: 20px; border: 2px solid var(--ink); border-radius: 50%; background: var(--tag); }
.option.is-selected .option__radio { background: radial-gradient(var(--marker) 0 45%, var(--tag) 50%); }
.option__text strong { display: block; font-family: var(--font-display); font-size: 19px; font-weight: 400; }
.option__text small { color: var(--ink-soft); font-size: 12px; }
.option__price { font-family: var(--font-display); font-size: 19px; font-weight: 400; }
.breakdown { display: grid; gap: 8px; margin: 18px 0 0; padding-top: 14px; border-top: 2px dotted rgb(42 31 23 / 0.28); font-size: 14px; }
.breakdown div { display: flex; justify-content: space-between; gap: 12px; }
.breakdown dt { color: var(--ink-soft); }
.breakdown dd { margin: 0; font-weight: 700; }
.breakdown__total { align-items: baseline; margin-top: 4px; }
.breakdown__total dt { color: var(--ink); font-weight: 700; }
.breakdown__total dd { color: var(--marker); font-family: var(--font-display); font-size: 32px; font-weight: 400; letter-spacing: -0.02em; }
.budget { margin: 14px 0 18px; }
.budget__bar { height: 14px; overflow: hidden; border: 2px solid var(--ink); border-radius: 999px; background: var(--tag); }
.budget__bar span { display: block; height: 100%; background: var(--leaf); }
.budget__bar.is-over span { background: var(--marker); }
.budget p { display: flex; justify-content: space-between; gap: 8px; margin: 8px 0 0; color: var(--ink-soft); font-size: 13px; }
.budget .is-over { color: var(--marker-ink); font-weight: 700; }
.pick__note { margin: 12px 0 0; color: var(--ink-soft); font-size: 13px; text-align: center; }

@media (max-width: 960px) {
  .result { grid-template-columns: minmax(0, 1fr); }
  .pick { position: static; }
}
/* 표는 옆으로 밀어야 보이므로, 좁은 화면에서는 카드로 바꾼다 */
@media (max-width: 720px) {
  .compare-table { display: none; }
  .compare-cards { display: grid; }
}
</style>
