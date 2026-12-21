<script setup>
import { computed, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import AccountForm from '../components/accounts/AccountForm.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import StickerButton from '../components/market/StickerButton.vue'
import UiField from '../components/ui/UiField.vue'
import { useAuthStore } from '../stores/auth'
import { useToastStore } from '../stores/toast'
import { accountFormErrors, loginDestination } from '../utils/auth'

const auth = useAuthStore()
const toast = useToastStore()
const router = useRouter()
const route = useRoute()
const credentials = reactive({ username: '', password: '' })
const errors = ref({ fields: {}, message: '' })
const submitting = ref(false)
const busy = computed(() => submitting.value || auth.restoring)
const signupLink = computed(() => ({ name: 'signup', query: { redirect: route.query.redirect } }))

async function finishLogin() {
  toast.success('로그인했습니다.')
  await router.replace(loginDestination(router, route.query.redirect))
}

async function submit() {
  if (busy.value) return
  errors.value = { fields: {}, message: '' }
  submitting.value = true
  try {
    await auth.login({ username: credentials.username, password: credentials.password })
    credentials.password = ''
    await finishLogin()
  } catch (error) {
    errors.value = accountFormErrors(error, ['username', 'password'], '로그인 요청을 처리하지 못했습니다. 다시 시도해 주세요.')
    if (error.response?.status === 400 && !Object.keys(errors.value.fields).length) {
      errors.value.message = '아이디 또는 비밀번호가 맞지 않아요.'
    }
  } finally {
    submitting.value = false
  }
}

async function retrySession() {
  await auth.restoreSession()
  if (auth.isAuthenticated) await finishLogin()
}
</script>

<template>
  <AccountForm title="다시 오셨네요" description="로그인하고 구매 계획과 지출을 이어서 관리하세요." @submit="submit">
    <UiAlert v-if="auth.sessionError || auth.restoring" tone="warning">
      {{ auth.restoring ? '저장된 로그인 상태를 확인 중입니다.' : '저장된 로그인 상태를 확인하지 못했습니다.' }}
      <StickerButton variant="ghost" size="sm" :disabled="busy" @click="retrySession">{{ auth.restoring ? '확인 중…' : '다시 시도' }}</StickerButton>
    </UiAlert>
    <UiAlert v-else-if="route.query.redirect" tone="info">계속 이용하려면 로그인해 주세요.</UiAlert>

    <UiField label="아이디" :error="errors.fields.username" v-slot="{ controlAttrs }">
      <input v-model.trim="credentials.username" v-bind="controlAttrs" name="username" autocomplete="username" maxlength="150" required :disabled="busy">
    </UiField>
    <UiField label="비밀번호" :error="errors.fields.password" v-slot="{ controlAttrs }">
      <input v-model="credentials.password" v-bind="controlAttrs" name="password" type="password" autocomplete="current-password" required :disabled="busy">
    </UiField>
    <UiAlert v-if="errors.message" tone="danger">{{ errors.message }}</UiAlert>
    <StickerButton type="submit" block :disabled="busy">{{ submitting ? '로그인하는 중…' : '로그인' }}</StickerButton>

    <template #footer>아직 계정이 없나요? <RouterLink :to="signupLink">회원가입</RouterLink></template>
  </AccountForm>
</template>
