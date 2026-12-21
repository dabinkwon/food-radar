import { computed, ref, watch } from 'vue'
import { defineStore } from 'pinia'
import { getIngredient, getIngredients, getMarkets } from '../api/ingredients'
import { postRecommendation } from '../api/recommendations'
import { marketLabel } from '../utils/format'

// 수집한 시장이 서울 소매 5곳뿐이라 지역과 가격 기준은 하나씩이다.
export const SEOUL_REGION_CODE = '1101'
export const REGIONS = [{ id: SEOUL_REGION_CODE, name: '서울' }]
export const CHANNELS = [{ id: 'retail', label: '소매 · 최근 공통 조사일' }]

const variantLabel = (variant) => [variant.variety_name, variant.grade_name].filter(Boolean).join(' · ')

// 서버 응답을 화면이 쓰는 모양으로 바꾼다. rows는 요청을 보낸 시점의 장보기 목록이다.
function buildResult(response, snapshot) {
  const { rows } = snapshot
  const compared = response.candidates.map((candidate) => ({
    market: { id: candidate.market_id, name: marketLabel(candidate.market_name) },
    lines: rows.map((row) => {
      const line = candidate.items.find((item) => item.variant_id === row.variantId)
      return { ...row, kgPrice: Number(line.price_per_kg), subtotal: line.line_total_krw }
    }),
    itemsTotal: candidate.subtotal_krw,
    fee: candidate.transport_cost_krw,
    total: candidate.total_krw,
    rank: candidate.rank,
    gap: 0,
  }))
  const best = compared[0]
  compared.forEach((entry) => { entry.gap = entry.total - best.total })

  const excluded = response.excluded.map((entry) => ({
    market: { id: entry.market_id, name: marketLabel(entry.market_name) },
    reason: entry.reason,
    total: entry.total_krw ?? null,
    missingName: rows
      .filter((row) => entry.missing_variant_ids.includes(row.variantId))
      .map((row) => row.ingredient.name)
      .join(', '),
  }))

  return {
    ...snapshot,
    surveyDate: response.survey_date,
    compared,
    excluded,
    best,
    cheapestLine: rows.map((_, i) => Math.min(...compared.map((entry) => entry.lines[i].kgPrice))),
    maxFee: compared.length ? Math.max(...compared.map((entry) => entry.fee)) : 0,
    cheapestItemsMarket: [...compared].sort((a, b) => a.itemsTotal - b.itemsTotal)[0],
  }
}

// 새로고침해도 입력과 결과가 사라지지 않도록 브라우저에 임시로 보관한다.
// 입력(품목·예산·운송비)은 다음에 다시 와도 쓰도록 localStorage에, 결과는 시세가 바뀔 수 있어 탭을 닫으면 지워지도록 sessionStorage에 둔다.
const INPUT_KEY = 'food-radar.recommendation.input.v1'
const RESULT_KEY = 'food-radar.recommendation.result.v1'

function readSaved(storage, key) {
  try {
    return JSON.parse(storage.getItem(key) || 'null')
  } catch {
    return null
  }
}
function writeSaved(storage, key, value) {
  try {
    storage.setItem(key, JSON.stringify(value))
  } catch {
    // 저장 공간이 없거나 막혀 있어도 화면은 그대로 동작해야 한다.
  }
}
// 저장된 품목이 우리가 기대하는 모양일 때만 되살린다.
const validItem = (item) =>
  item && Number.isInteger(item.ingredientId) && Number.isInteger(item.variantId) && Array.isArray(item.ingredient?.variants)

export const useRecommendationStore = defineStore('recommendation', () => {
  const savedInput = readSaved(localStorage, INPUT_KEY)
  const savedResult = readSaved(sessionStorage, RESULT_KEY)

  // 입력 상태
  const items = ref(Array.isArray(savedInput?.items) ? savedInput.items.filter(validItem) : [])
  const regionId = ref(SEOUL_REGION_CODE)
  // 예산은 선택이다. 비워 두면 제한 없이 비교한다.
  const budget = ref(savedInput?.budget > 0 ? savedInput.budget : null)
  const channel = ref('retail')
  const fees = ref(savedInput?.fees && typeof savedInput.fees === 'object' ? savedInput.fees : {}) // { [marketId]: 원 | null }

  // 서버에서 받아 둘 선택지
  const ingredients = ref([])
  const markets = ref([])
  const catalogState = ref('idle') // idle | loading | ready | error

  // 추천 결과
  const result = ref(savedResult?.compared ? savedResult : null)
  const submitting = ref(false)

  const region = computed(() => REGIONS.find((r) => r.id === regionId.value))
  const candidateMarkets = computed(() => markets.value.map((m) => ({ id: m.id, name: marketLabel(m.name) })))
  const feeCount = computed(() => candidateMarkets.value.filter((m) => fees.value[m.id] != null).length)
  const totalKg = computed(() => items.value.reduce((sum, item) => sum + (item.kg || 0), 0))
  const rows = computed(() => items.value)
  const availableIngredients = computed(() =>
    ingredients.value.filter((ingredient) => !items.value.some((item) => item.ingredientId === ingredient.id)),
  )

  const errors = computed(() => ({
    items: items.value.length === 0 ? '장볼 품목을 한 가지 이상 추가해 주세요.' : '',
    kg: items.value.some((item) => !(item.kg > 0)) ? '수량은 0보다 커야 해요.' : '',
  }))
  const isValid = computed(() => !errors.value.items && !errors.value.kg)

  watch([items, budget, fees, channel], () => {
    writeSaved(localStorage, INPUT_KEY, { items: items.value, budget: budget.value, fees: fees.value })
  }, { deep: true })
  watch(result, (value) => writeSaved(sessionStorage, RESULT_KEY, value), { deep: true })

  // 품목과 시장 목록을 한 번만 받아 온다. 실패하면 다시 호출할 수 있다.
  async function loadCatalog() {
    if (catalogState.value === 'loading' || catalogState.value === 'ready') return
    catalogState.value = 'loading'
    try {
      const [ingredientList, marketList] = await Promise.all([
        getIngredients('', undefined, { comparable: true }), getMarkets(),
      ])
      ingredients.value = ingredientList
      markets.value = marketList.filter((m) => m.region_code === regionId.value)
      catalogState.value = 'ready'
    } catch {
      catalogState.value = 'error'
    }
  }

  // 품종·등급은 식자재 상세에 있어서 품목을 추가할 때 받아 온다. 실패하면 예외를 던진다.
  // preferredVariantId: 시세 조회에서 보던 품종을 그대로 담고 싶을 때 준다. 비교할 수 없는 품종이면 다른 품종으로 담는다.
  // 반환: status는 added(담음) | exists(이미 있어 품종만 맞춤) | unavailable(비교할 수 있는 품종이 없음),
  //      variantFallback은 원하는 품종 대신 다른 품종으로 담았다는 뜻
  async function addItem(ingredientId, preferredVariantId) {
    const detail = await getIngredient(ingredientId, undefined, { comparable: true })
    if (!detail.variants.length) return { status: 'unavailable', variantFallback: false }

    const variants = detail.variants.map((v) => ({ id: v.id, label: variantLabel(v) }))
    const preferred = variants.find((v) => v.id === preferredVariantId)
    const variantFallback = preferredVariantId != null && !preferred

    const existing = items.value.find((item) => item.ingredientId === ingredientId)
    if (existing) {
      if (preferred) existing.variantId = preferred.id
      return { status: 'exists', variantFallback }
    }
    items.value.push({
      ingredientId: detail.id,
      variantId: (preferred ?? variants[0]).id,
      kg: 1,
      ingredient: { id: detail.id, name: detail.name, image: null, tone: 'neutral', variants },
    })
    return { status: 'added', variantFallback }
  }
  function removeItem(ingredientId) {
    items.value = items.value.filter((item) => item.ingredientId !== ingredientId)
  }

  // 입력을 서버에 보내 추천을 받는다. 성공하면 true. 실패하면 예외를 던진다.
  async function submit() {
    if (!isValid.value || submitting.value) return false
    submitting.value = true
    try {
      const snapshot = {
        rows: items.value.map((item) => ({ ...item, ingredient: { ...item.ingredient } })),
        budget: budget.value ?? 0,
        channel: channel.value,
        regionCode: regionId.value,
        regionName: region.value.name,
        feeCount: feeCount.value,
      }
      const response = await postRecommendation({
        channel: channel.value,
        region_code: regionId.value,
        ...(budget.value > 0 ? { budget_krw: budget.value } : {}),
        items: items.value.map((item) => ({ variant_id: item.variantId, quantity_kg: item.kg })),
        transport_costs: candidateMarkets.value
          .filter((m) => fees.value[m.id] != null)
          .map((m) => ({ market_id: m.id, cost_krw: fees.value[m.id] })),
      })
      result.value = buildResult(response, snapshot)
      return true
    } finally {
      submitting.value = false
    }
  }

  return {
    items, regionId, budget, channel, fees,
    ingredients, markets, catalogState, result, submitting,
    region, candidateMarkets, feeCount, totalKg, availableIngredients, rows,
    errors, isValid,
    loadCatalog, addItem, removeItem, submit,
  }
})
