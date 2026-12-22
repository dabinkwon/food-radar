import axios from 'axios'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1/',
  timeout: 10000,
})

export function tokenHeaders(token) {
  return { Authorization: `Token ${token}` }
}

export async function get(path, { params, signal, token } = {}) {
  const response = await api.get(path, {
    params, signal,
    headers: token ? tokenHeaders(token) : undefined,
  })
  return response.data
}

export async function patch(path, body, { signal, token } = {}) {
  const response = await api.patch(path, body, {
    signal,
    headers: token ? tokenHeaders(token) : undefined,
  })
  return response.data
}

export async function post(path, body, { signal, token, timeout } = {}) {
  const response = await api.post(path, body, {
    signal, timeout,
    headers: token ? tokenHeaders(token) : undefined,
  })
  return response.data
}

export async function del(path, { signal, token } = {}) {
  const response = await api.delete(path, {
    signal,
    headers: token ? tokenHeaders(token) : undefined,
  })
  return response.data
}
