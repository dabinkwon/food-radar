import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1/',
  timeout: 10000,
})

async function get(path, params, signal) {
  const response = await api.get(path, { params, signal })
  return response.data
}

export const getIngredients = (q, signal) => get('ingredients/', { q }, signal)
export const getIngredient = (id, signal) => get(`ingredients/${id}/`, {}, signal)
export const getPriceSummary = (signal) => get('prices/summary/', {}, signal)
export const getMarkets = (signal) => get('markets/', {}, signal)

export const getIngredientPrices = (id, params, signal) =>
  get(`ingredients/${id}/prices/`, params, signal)
export const getIngredientTrends = (id, params, signal) =>
  get(`ingredients/${id}/trends/`, params, signal)
export const getIngredientHistory = (id, params, signal) =>
  get(`ingredients/${id}/prices/history/`, params, signal)
