<script setup>
import { computed, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { registerAccount } from '../api/accounts'
import AccountForm from '../components/accounts/AccountForm.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import StickerButton from '../components/market/StickerButton.vue'
import UiField from '../components/ui/UiField.vue'
import { useToastStore } from '../stores/toast'
import { accountFormErrors } from '../utils/auth'

const router = useRouter()
const route = useRoute()
const toast = useToastStore()
const form = reactive({ username: '', password1: '', password2: '', nickname: '', store_name: '' })
const errors = ref({ fields: {}, message: '' })
const submitting = ref(false)
const loginLink = computed(() => ({ name: 'login', query: { redirect: route.query.redirect } }))

async function submit() {
  if (submitting.value) return
  errors.value = { fields: {}, message: '' }
  if (form.password1 !== form.password2) {
    errors.value.fields.password2 = '비밀번호가 일치하지 않아요.'
    return
  }
  submitting.value = true
  try {
    await registerAccount({ ...form })
    form.password1 = ''
    form.password2 = ''
    toast.success('회원가입이 완료되었습니다. 로그인해 주세요.')
    await router.replace(loginLink.value)
  } catch (error) {
    errors.value = accountFormErrors(error, Object.keys(form), '회원가입 요청을 처리하지 못했습니다. 다시 시도해 주세요.')
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <AccountForm title="FOOD RADAR 시작하기" description="계정을 만들면 구매 계획 저장, 영수증 기록, 커뮤니티 글쓰기를 할 수 있어요." @submit="submit">
    <UiField label="아이디" :error="errors.fields.username" v-slot="{ controlAttrs }">
      <input v-model.trim="form.username" v-bind="controlAttrs" name="username" autocomplete="username" maxlength="150" required :disabled="submitting" placeholder="사용할 아이디">
    </UiField>
    <div class="password-fields">
      <UiField label="비밀번호" :error="errors.fields.password1" v-slot="{ controlAttrs }">
        <input v-model="form.password1" v-bind="controlAttrs" name="password1" type="password" autocomplete="new-password" minlength="8" required :disabled="submitting" placeholder="8자 이상">
      </UiField>
      <UiField label="비밀번호 확인" :error="errors.fields.password2" v-slot="{ controlAttrs }">
        <input v-model="form.password2" v-bind="controlAttrs" name="password2" type="password" autocomplete="new-password" required :disabled="submitting">
      </UiField>
    </div>
    <UiField label="닉네임" :error="errors.fields.nickname" v-slot="{ controlAttrs }">
      <input v-model.trim="form.nickname" v-bind="controlAttrs" name="nickname" autocomplete="nickname" maxlength="30" required :disabled="submitting" placeholder="커뮤니티에 표시돼요">
    </UiField>
    <UiField label="식당명" optional :error="errors.fields.store_name" v-slot="{ controlAttrs }">
      <input v-model.trim="form.store_name" v-bind="controlAttrs" name="store_name" autocomplete="organization" maxlength="100" :disabled="submitting" placeholder="예시) 소담식당">
    </UiField>
    <UiAlert v-if="errors.message" tone="danger">{{ errors.message }}</UiAlert>
    <StickerButton type="submit" block :disabled="submitting">{{ submitting ? '가입하는 중…' : '가입하기' }}</StickerButton>

    <template #footer>이미 계정이 있나요? <RouterLink :to="loginLink">로그인</RouterLink></template>
  </AccountForm>
</template>

<style scoped>
.password-fields { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
@media (max-width: 440px) { .password-fields { grid-template-columns: 1fr; } }
</style>
