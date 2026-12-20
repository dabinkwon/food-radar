import { api, get, tokenHeaders } from './client'

export async function loginAccount(credentials) {
  const response = await api.post('accounts/login/', credentials)
  return response.data
}

export const getAccount = token => get('accounts/user/', { token })

export async function logoutAccount(token) {
  await api.post('accounts/logout/', {}, { headers: tokenHeaders(token) })
}
