import { computed, ref } from 'vue'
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

export const useRecommendationStore = defineStore('recommendation', () => {
  // 입력 상태
  const items = ref([])
  const regionId = ref(SEOUL_REGION_CODE)
  const budget = ref(40000)
  const channel = ref('retail')
  const fees = ref({}) // { [marketId]: 원 | null }

  // 서버에서 받아 둘 선택지
  const ingredients = ref([])
  const markets = ref([])
  const catalogState = ref('idle') // idle | loading | ready | error

  // 추천 결과
  const result = ref(null)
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
    budget: !(budget.value > 0) ? '예산을 입력해 주세요.' : '',
  }))
  const isValid = computed(() => !errors.value.items && !errors.value.kg && !errors.value.budget)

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
  async function addItem(ingredientId) {
    if (items.value.some((item) => item.ingredientId === ingredientId)) return
    const detail = await getIngredient(ingredientId, undefined, { comparable: true })
    if (items.value.some((item) => item.ingredientId === ingredientId) || !detail.variants.length) return
    items.value.push({
      ingredientId: detail.id,
      variantId: detail.variants[0].id,
      kg: 1,
      ingredient: {
        id: detail.id, name: detail.name, image: null, tone: 'neutral',
        variants: detail.variants.map((v) => ({ id: v.id, label: variantLabel(v) })),
      },
    })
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
        budget: budget.value,
        channel: channel.value,
        regionCode: regionId.value,
        regionName: region.value.name,
        feeCount: feeCount.value,
      }
      const response = await postRecommendation({
        channel: channel.value,
        region_code: regionId.value,
        budget_krw: budget.value,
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
