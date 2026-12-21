<script setup>
import { ref, watch } from 'vue'
import { RouterView, useRoute, useRouter } from 'vue-router'
import AppHeader from './components/layout/AppHeader.vue'
import AppFooter from './components/layout/AppFooter.vue'
import AppToaster from './components/layout/AppToaster.vue'
import { useAuthStore } from './stores/auth'
import { usePurchaseStore } from './stores/purchases'
import { useToastStore } from './stores/toast'

const auth = useAuthStore()
const toast = useToastStore()
const router = useRouter()
const route = useRoute()
const loggingOut = ref(false)

watch(() => auth.account?.id, (accountId, previousId) => {
  if (previousId && previousId !== accountId) usePurchaseStore().reset()
})

watch(() => auth.isAuthenticated, (authenticated, wasAuthenticated) => {
  if (wasAuthenticated && !authenticated && !loggingOut.value && route.meta.requiresAuth) {
    toast.info('로그인 상태가 만료되었습니다. 다시 로그인해 주세요.')
    router.replace({ name: 'login', query: { redirect: route.fullPath } })
  }
})

async function logout() {
  if (loggingOut.value) return
  loggingOut.value = true
  try {
    await auth.logout()
    await router.replace({ name: 'home' })
    toast.success('로그아웃했습니다.')
  } catch {
    toast.error('로그아웃에 실패했습니다. 다시 시도해 주세요.')
  } finally {
    loggingOut.value = false
  }
}
</script>

<template>
  <AppHeader :account="auth.account" :restoring="auth.restoring" :logging-out="loggingOut" @logout="logout" />
  <main id="main" class="page-container app-main">
    <RouterView v-slot="{ Component }">
      <Transition name="page" mode="out-in">
        <component :is="Component" v-bind="route.name === 'profile' ? { loggingOut, onLogout: logout } : {}" />
      </Transition>
    </RouterView>
  </main>
  <AppFooter />
  <AppToaster />
</template>

<style scoped>
.app-main { padding-block: 32px 64px; }
.page-enter-active { transition: opacity 0.3s, transform 0.4s var(--ease-out); }
.page-leave-active { transition: opacity 0.12s; }
.page-enter-from { opacity: 0; transform: translateY(8px); }
.page-leave-to { opacity: 0; }
</style>
