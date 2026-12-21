import { get } from './client'

export const getPurchasePlans = (token, signal) => get('purchase-plans/', { token, signal })

export const getPurchaseSummary = (token, month, signal) =>
  get('purchase-plans/summary/', { token, signal, params: { month } })
