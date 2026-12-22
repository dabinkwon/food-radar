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
  <MarketPage calm>
    <PaperNote v-if="!result">
      <UiEmptyState title="비교할 품목이 없어요" description="장볼 품목과 예산을 먼저 입력해 주세요." icon="basket">
        <StickerButton size="sm" :to="{ name: 'recommendations' }">조건 입력하러 가기</StickerButton>
      </UiEmptyState>
    </PaperNote>

    <template v-else>
      <header class="banner">
        <div>
          <h1>어느 시장이 제일 쌀까요?</h1>
          <p class="lead">{{ surveyLabel }} {{ channelLabel }}에 운송비까지 더해서 비교했어요.</p>
          <p class="meta">{{ result.regionName }} · 예산 <strong>{{ budget ? won(budget) : '제한 없음' }}</strong> · 운송비 {{ result.feeCount }}곳 입력</p>
          <p v-if="freshness" class="freshness"><UiIcon name="clock-history" /> {{ freshness }}</p>
        </div>
        <StickerButton variant="ghost" size="sm" :to="{ name: 'recommendations' }"><UiIcon name="pencil" />조건 수정</StickerButton>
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

      <template v-else>
      <!-- 제목을 두 열 위로 올려서, 비교 표와 "어디서 살까요?" 상자가 같은 높이에서 시작하게 한다 -->
      <MarketHeading id="compare-title" title="시장별 비교" :note="insight" />
      <div class="result">
        <section class="compare" aria-labelledby="compare-title">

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
              <tr v-for="(row, i) in rows" :key="row.ingredientId" :style="{ '--row': i + 1 }">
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
              <tr class="subtotal" :style="{ '--row': rows.length + 1 }">
                <th scope="row" class="label">식자재 합계</th>
                <td v-for="entry in ranked" :key="entry.market.id" :class="{ 'is-best': entry.rank === 1 }">{{ won(entry.itemsTotal) }}</td>
              </tr>
              <tr class="subtotal" :style="{ '--row': rows.length + 2 }">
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
              <tr class="grand-row" :style="{ '--row': rows.length + 3 }">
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
              <PaperNote class="mcard" :class="{ 'is-best': entry.rank === 1 }">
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
          <PaperNote>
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
    </template>
  </MarketPage>
</template>

<style scoped>
.banner {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px 24px;
  margin: clamp(20px, 3vw, 40px) 0 clamp(24px, 3vw, 36px);
  padding: clamp(26px, 3.6vw, 44px) clamp(24px, 4vw, 56px);
  border-radius: 28px;
  background: var(--calm-tint);
}
h1 { margin: 0; font-size: clamp(30px, 4vw, 48px); font-weight: 800; line-height: 1.15; letter-spacing: -0.04em; }
.lead { margin: 12px 0 0; color: var(--ink-soft); font-size: clamp(15px, 1.4vw, 17px); line-height: 1.6; }
.meta { margin: 14px 0 0; color: var(--ink-soft); font-size: 15px; }
.meta strong { color: var(--ink); }
.freshness { display: inline-flex; align-items: center; gap: 6px; margin: 12px 0 0; padding: 6px 14px; border-radius: 999px; background: #f5ead0; color: #7a4a0c; font-size: 14px; font-weight: 600; }
.empty-result { max-width: 640px; }

.result { display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 24px; align-items: start; }

/* ───────── 넓은 화면: 비교 표 ───────── */
.label { width: 22%; }
.label :deep(small) { font-family: inherit; }
/* 추천 1위 열: 흰 판이 양옆으로 살짝 삐져나와 한 칸 떠 있는 것처럼 보인다.
   처음 열릴 때 위 칸부터 차례로 툭 튀어나온다. */
th.is-best, td.is-best { position: relative; isolation: isolate; background: transparent; }
th.is-best::before, td.is-best::before {
  content: "";
  position: absolute;
  inset: 0 -9px;
  z-index: -1;
  background: #fff;
  animation: col-pop 0.6s cubic-bezier(0.34, 1.56, 0.64, 1) both;
  animation-delay: calc(0.25s + var(--row, 0) * 0.07s);
}
tbody tr + tr > td.is-best { border-top-color: transparent; }
thead th.is-best { padding-top: 20px; }
@keyframes col-pop { from { transform: scaleX(0.82); opacity: 0; } to { transform: none; opacity: 1; } }
@media (prefers-reduced-motion: reduce) { th.is-best::before, td.is-best::before { animation: none; } }
th.is-best :deep(.stamp) { padding: 4px 14px; font-size: 14px; }
th.is-best .market { font-size: 20px; }
td.is-best > strong { font-weight: 800; }
.rank { display: block; color: var(--ink-soft); font-size: 15px; font-weight: 600; }
.market { display: block; margin-top: 2px; color: var(--ink); font-size: 18px; font-weight: 700; letter-spacing: -0.02em; }
td strong, td small { display: block; }
td small { color: var(--ink-soft); font-size: 12px; }
.lowest { display: inline-block; margin-right: 6px; padding: 1px 8px; border-radius: 999px; background: var(--calm-button); color: #fff; font-size: 11px; font-weight: 700; vertical-align: 2px; }
.is-lowest { color: var(--calm-button); }
.subtotal td { color: var(--ink-soft); }
.is-priciest { color: var(--marker-ink); }
.priciest { color: var(--marker-ink); font-weight: 700; }
.grand-row th, .grand-row td { padding-block: 18px; border-top: 1px solid rgb(34 30 26 / 0.3); }
.grand { font-size: 24px; font-weight: 800; letter-spacing: -0.03em; }
td.is-best .grand { color: var(--calm-button); font-size: 30px; }
.gap { margin-top: 2px; }

/* ───────── 좁은 화면: 시장별 카드 ───────── */
.compare-cards { display: none; margin: 0; padding: 0; list-style: none; gap: 16px; }
.mcard.is-best { background: #fff; box-shadow: 0 14px 28px -14px rgb(49 73 42 / 0.4); }
.mcard__head { display: flex; align-items: center; gap: 12px; }
.mcard__market { font-size: 20px; font-weight: 700; letter-spacing: -0.02em; }
.mcard__total { margin: 10px 0 0; color: var(--calm-ink); font-size: 36px; font-weight: 800; line-height: 1.1; letter-spacing: -0.03em; }
.mcard.is-best .mcard__total { color: var(--calm-button); }
.mcard__gap { margin: 2px 0 0; color: var(--ink-soft); font-size: 14px; }
.mcard__lines { margin: 14px 0 0; padding: 0; list-style: none; }
.mcard__lines li { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding-block: 8px; border-top: 1px solid var(--calm-line); font-size: 15px; }
.mcard__item { display: flex; align-items: center; gap: 8px; min-width: 0; }
.mcard__lines small { display: block; color: var(--ink-soft); font-size: 12px; }
.mcard__sum { display: grid; gap: 6px; margin: 8px 0 0; padding-top: 10px; border-top: 1px solid rgb(34 30 26 / 0.3); font-size: 14px; }
.mcard__sum div { display: flex; justify-content: space-between; }
.mcard__sum dt { color: var(--ink-soft); }
.mcard__sum dd { margin: 0; font-weight: 700; }

.excluded { display: flex; gap: 8px; margin: 16px 0 0; color: var(--ink-soft); font-size: 14px; }
.excluded .bi { margin-top: 3px; }
.footnote { margin: 14px 0 0; color: var(--ink-soft); font-size: 14px; }

/* ───────── 오른쪽: 시장 고르기 ───────── */
.pick { position: sticky; top: calc(var(--header-height) + 16px); }
.pick :deep(.paper-note.paper-note) { padding: clamp(20px, 2.4vw, 28px); background: #e1ebd1; }
.pick h2 { margin: 0; font-size: 22px; font-weight: 700; letter-spacing: -0.03em; }
.pick__hint { margin: 4px 0 16px; color: var(--ink-soft); font-size: 14px; }
.options { display: grid; gap: 10px; }
.option {
  position: relative; display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 12px;
  padding: 12px 16px; border: 1px solid transparent; border-radius: 16px; background: rgb(255 255 255 / 0.6); cursor: pointer;
  transition: background 0.15s, border-color 0.15s;
}
.option:hover { background: #fff; }
.option.is-selected { border-color: var(--calm-button); background: #fff; }
.option input { position: absolute; opacity: 0; inset: 0; cursor: pointer; }
.option:has(input:focus-visible) { outline: 2px solid var(--calm-button); outline-offset: 3px; }
.option__radio { width: 20px; height: 20px; border: 1.5px solid rgb(34 30 26 / 0.4); border-radius: 50%; background: #fff; }
.option.is-selected .option__radio { border-color: var(--calm-button); background: radial-gradient(var(--calm-button) 0 45%, #fff 50%); }
.option__text strong { display: block; font-size: 16px; font-weight: 700; }
.option__text small { color: var(--ink-soft); font-size: 12px; }
.option__price { font-size: 16px; font-weight: 700; }
.breakdown { display: grid; gap: 8px; margin: 18px 0 0; padding-top: 14px; border-top: 1px solid rgb(34 30 26 / 0.18); font-size: 14px; }
.breakdown div { display: flex; justify-content: space-between; gap: 12px; }
.breakdown dt { color: var(--ink-soft); }
.breakdown dd { margin: 0; font-weight: 700; }
.breakdown__total { align-items: baseline; margin-top: 4px; }
.breakdown__total dt { color: var(--ink); font-weight: 700; }
.breakdown__total dd { color: var(--calm-ink); font-size: 30px; font-weight: 800; letter-spacing: -0.03em; }
.budget { margin: 14px 0 18px; }
.budget__bar { height: 10px; overflow: hidden; border-radius: 999px; background: rgb(255 255 255 / 0.85); }
.budget__bar span { display: block; height: 100%; border-radius: 999px; background: var(--calm-button); }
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
