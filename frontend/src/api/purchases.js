import { del, get, patch, post } from './client'

export const getPurchasePlans = (token, signal) => get('purchase-plans/', { token, signal })

export const getPurchasePlan = (token, id, signal) => get(`purchase-plans/${id}/`, { token, signal })

export const getPurchaseSummary = (token, month, signal) =>
  get('purchase-plans/summary/', { token, signal, params: { month } })

export const createPurchasePlan = (token, body) => post('purchase-plans/', body, { token })

export const completePurchasePlan = (token, id, body) =>
  patch(`purchase-plans/${id}/`, { status: 'completed', ...body }, { token })

export const deletePurchasePlan = (token, id) => del(`purchase-plans/${id}/`, { token })

// 영수증 사진을 서버가 AI로 읽는다. 비전 모델 호출이 느릴 수 있어 시간 제한을 늘린다.
export function analyzeReceipt(token, id, file) {
  const form = new FormData()
  form.append('image', file)
  return post(`purchase-plans/${id}/receipt/`, form, { token, timeout: 60000 })
}
