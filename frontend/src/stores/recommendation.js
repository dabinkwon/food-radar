import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import {
  CHANNELS,
  INGREDIENTS,
  KG_PRICES,
  MARKETS,
  REGIONS,
  RETAIL_FACTOR,
} from '../data/recommendationMock'

const ingredientById = Object.fromEntries(INGREDIENTS.map((item) => [item.id, item]))
const marketById = Object.fromEntries(MARKETS.map((market) => [market.id, market]))

const unitPrice = (ingredientId, variantId, marketId, channel) => {
  const base = KG_PRICES[ingredientId]?.[marketId]
  if (base == null) return null
  const factor = ingredientById[ingredientId].variants.find((v) => v.id === variantId)?.factor ?? 1
  return Math.round((base * factor * (channel === 'retail' ? RETAIL_FACTOR : 1)) / 50) * 50
}

export const useRecommendationStore = defineStore('recommendation', () => {
  const items = ref([
    { ingredientId: 'onion', variantId: 'normal-high', kg: 5 },
    { ingredientId: 'green-onion', variantId: 'normal-high', kg: 2 },
    { ingredientId: 'potato', variantId: 'sumi-high', kg: 4 },
  ])
  const regionId = ref('seongdong')
  const budget = ref(40000)
  const channel = ref('wholesale')
  const fees = ref({ ...REGIONS[0].fees })

  const region = computed(() => REGIONS.find((r) => r.id === regionId.value))
  const candidateMarkets = computed(() => MARKETS)
  const feeCount = computed(() => candidateMarkets.value.filter((m) => fees.value[m.id] != null).length)
  const totalKg = computed(() => items.value.reduce((sum, item) => sum + (item.kg || 0), 0))
  const availableIngredients = computed(() =>
    INGREDIENTS.filter((ingredient) => !items.value.some((item) => item.ingredientId === ingredient.id)),
  )

  const rows = computed(() =>
    items.value.map((item) => ({ ...item, ingredient: ingredientById[item.ingredientId] })),
  )

  const errors = computed(() => ({
    items: items.value.length === 0 ? '장볼 품목을 한 가지 이상 추가해 주세요.' : '',
    kg: items.value.some((item) => !(item.kg > 0)) ? '수량은 0보다 커야 해요.' : '',
    budget: !(budget.value > 0) ? '예산을 입력해 주세요.' : '',
  }))
  const isValid = computed(() => !errors.value.items && !errors.value.kg && !errors.value.budget)

  function addItem(ingredientId) {
    const ingredient = ingredientById[ingredientId]
    if (!ingredient) return
    items.value.push({ ingredientId, variantId: ingredient.variants[0].id, kg: 1 })
  }
  function removeItem(ingredientId) {
    items.value = items.value.filter((item) => item.ingredientId !== ingredientId)
  }
  function setRegion(id) {
    const next = REGIONS.find((r) => r.id === id)
    if (!next) return
    regionId.value = id
    fees.value = { ...next.fees }
  }

  // 모든 품목 가격이 있는 시장만 비교하고, 총비용이 낮은 순으로 순위를 매긴다.
  const result = computed(() => {
    const compared = []
    const excluded = []
    for (const market of candidateMarkets.value) {
      const lines = rows.value.map((row) => {
        const kgPrice = unitPrice(row.ingredientId, row.variantId, market.id, channel.value)
        return { ...row, kgPrice, subtotal: kgPrice == null ? null : kgPrice * row.kg }
      })
      const missing = lines.find((line) => line.kgPrice == null)
      if (missing) {
        excluded.push({ market, missingName: missing.ingredient.name })
        continue
      }
      const itemsTotal = lines.reduce((sum, line) => sum + line.subtotal, 0)
      const fee = fees.value[market.id] ?? 0
      compared.push({ market, lines, itemsTotal, fee, total: itemsTotal + fee })
    }
    compared.sort((a, b) => a.total - b.total)
    const best = compared[0]
    compared.forEach((entry, index) => {
      entry.rank = index + 1
      entry.gap = best ? entry.total - best.total : 0
    })

    // 항목별 최저 kg당 가격, 운송비 최고 시장
    const cheapestLine = rows.value.map((_, i) => Math.min(...compared.map((e) => e.lines[i].kgPrice)))
    const maxFee = compared.length ? Math.max(...compared.map((e) => e.fee)) : 0
    const cheapestItemsMarket = [...compared].sort((a, b) => a.itemsTotal - b.itemsTotal)[0]
    return { compared, excluded, cheapestLine, maxFee, best, cheapestItemsMarket }
  })

  return {
    items, regionId, budget, channel, fees,
    region, candidateMarkets, feeCount, totalKg, availableIngredients, rows,
    errors, isValid, result,
    addItem, removeItem, setRegion,
  }
})

export { CHANNELS, INGREDIENTS, MARKETS, REGIONS, marketById }
