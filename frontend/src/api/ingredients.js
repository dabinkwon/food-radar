import { get } from './client'

export const getIngredients = (q, signal) => get('ingredients/', { params: { q }, signal })
export const getIngredient = (id, signal) => get(`ingredients/${id}/`, { signal })
export const getPriceSummary = (signal) => get('prices/summary/', { signal })
export const getMarkets = (signal) => get('markets/', { signal })

export const getIngredientPrices = (id, params, signal) =>
  get(`ingredients/${id}/prices/`, { params, signal })
export const getIngredientTrends = (id, params, signal) =>
  get(`ingredients/${id}/trends/`, { params, signal })
export const getIngredientHistory = (id, params, signal) =>
  get(`ingredients/${id}/prices/history/`, { params, signal })
