import { get } from './client'

// options.comparable: 시장 추천에서 비교할 수 있는 품목·품종만 받는다.
export const getIngredients = (q, signal, options = {}) =>
  get('ingredients/', { params: { q, comparable: options.comparable || undefined }, signal })
export const getIngredient = (id, signal, options = {}) =>
  get(`ingredients/${id}/`, { params: { comparable: options.comparable || undefined }, signal })
export const getPriceSummary = (signal) => get('prices/summary/', { signal })
export const getMarkets = (signal) => get('markets/', { signal })

export const getIngredientPrices = (id, params, signal) =>
  get(`ingredients/${id}/prices/`, { params, signal })
export const getIngredientTrends = (id, params, signal) =>
  get(`ingredients/${id}/trends/`, { params, signal })
export const getIngredientHistory = (id, params, signal) =>
  get(`ingredients/${id}/prices/history/`, { params, signal })
