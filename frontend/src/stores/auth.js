import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { getAccount, loginAccount, logoutAccount } from '../api/accounts'

const tokenKey = 'food-radar.token'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem(tokenKey) || '')
  const account = ref(null)
  const restoring = ref(Boolean(token.value))
  const sessionError = ref(false)
  const isAuthenticated = computed(() => Boolean(token.value && account.value))

  function clearSession() {
    token.value = ''
    account.value = null
    restoring.value = false
    sessionError.value = false
    localStorage.removeItem(tokenKey)
  }

  // 새로고침할 때 저장된 토큰으로 실제 로그인 상태를 확인한다.
  async function restoreSession() {
    const savedToken = token.value
    if (!savedToken) return
    restoring.value = true
    sessionError.value = false
    try {
      const profile = await getAccount(savedToken)
      if (token.value === savedToken) account.value = profile
    } catch (error) {
      if (token.value !== savedToken) return
      if ([401, 403].includes(error.response?.status)) clearSession()
      else sessionError.value = true
    } finally {
      if (token.value === savedToken) restoring.value = false
    }
  }

  async function login(credentials) {
    const { key } = await loginAccount(credentials)
    const profile = await getAccount(key)
    localStorage.setItem(tokenKey, key)
    token.value = key
    account.value = profile
    restoring.value = false
    sessionError.value = false
    return profile
  }

  async function logout() {
    const activeToken = token.value
    if (!activeToken) return
    try {
      await logoutAccount(activeToken)
    } catch (error) {
      // 서버에서 이미 만료된 토큰도 로컬 로그인 상태를 종료한다.
      if (![401, 403].includes(error.response?.status)) throw error
    }
    if (token.value === activeToken) clearSession()
  }

  return { token, account, restoring, sessionError, isAuthenticated, restoreSession, login, logout, clearSession }
})
