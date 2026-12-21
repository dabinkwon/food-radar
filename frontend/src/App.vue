<script setup>
import { onMounted } from 'vue'
import { RouterView } from 'vue-router'
import AppHeader from './components/layout/AppHeader.vue'
import AppFooter from './components/layout/AppFooter.vue'
import AppToaster from './components/layout/AppToaster.vue'
import { useAuthStore } from './stores/auth'
import { useToastStore } from './stores/toast'

const auth = useAuthStore()
const toast = useToastStore()
onMounted(() => auth.restoreSession())

async function logout() {
  try {
    await auth.logout()
    toast.success('로그아웃했습니다.')
  } catch {
    toast.error('로그아웃에 실패했습니다. 다시 시도해 주세요.')
  }
}
</script>

<template>
  <AppHeader :account="auth.account" @logout="logout" />
  <main id="main" class="page-container app-main">
    <RouterView v-slot="{ Component }">
      <Transition name="page" mode="out-in">
        <component :is="Component" />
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
