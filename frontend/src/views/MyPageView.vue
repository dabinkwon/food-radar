<script setup>
import { computed, reactive, ref, watch } from 'vue'
import PurchaseOverview from '../components/home/PurchaseOverview.vue'
import PageHeading from '../components/ui/PageHeading.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import UiAvatar from '../components/ui/UiAvatar.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiCard from '../components/ui/UiCard.vue'
import UiField from '../components/ui/UiField.vue'
import { useAuthStore } from '../stores/auth'
import { useToastStore } from '../stores/toast'
import { accountFormErrors } from '../utils/auth'
import { dotted } from '../utils/format'

const props = defineProps({ loggingOut: Boolean })
defineEmits(['logout'])

const auth = useAuthStore()
const toast = useToastStore()
const form = reactive({ nickname: '', store_name: '' })
const errors = ref({ fields: {}, message: '' })
const saving = ref(false)
const busy = computed(() => saving.value || props.loggingOut)
const changed = computed(() => Boolean(auth.account) && (
  form.nickname !== auth.account.nickname || form.store_name !== auth.account.store_name
))

watch(() => auth.account, (account) => {
  form.nickname = account?.nickname ?? ''
  form.store_name = account?.store_name ?? ''
}, { immediate: true })

async function saveProfile() {
  if (busy.value || !changed.value || !auth.isAuthenticated) return
  errors.value = { fields: {}, message: '' }
  saving.value = true
  const token = auth.token
  try {
    await auth.updateProfile({ ...form })
    if (auth.token === token) toast.success('프로필을 저장했습니다.')
  } catch (error) {
    if (auth.token === token) {
      errors.value = accountFormErrors(error, Object.keys(form), '프로필을 저장하지 못했습니다. 다시 시도해 주세요.')
    }
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div v-if="auth.account">
    <PageHeading title="마이페이지" />
    <div class="profile-layout">
      <UiCard as="section" aria-label="내 프로필" class="profile-card">
        <div class="profile-card__identity">
          <UiAvatar :name="auth.account.nickname || auth.account.username" size="large" />
          <div>
            <h2>{{ auth.account.nickname || auth.account.username }}</h2>
            <p>{{ dotted(auth.account.date_joined.slice(0, 10)) }} 가입</p>
          </div>
        </div>

        <form class="profile-form" @submit.prevent="saveProfile">
          <UiField label="아이디" v-slot="{ controlAttrs }">
            <input :value="auth.account.username" v-bind="controlAttrs" name="username" readonly>
          </UiField>
          <UiField label="닉네임" :error="errors.fields.nickname" v-slot="{ controlAttrs }">
            <input v-model.trim="form.nickname" v-bind="controlAttrs" name="nickname" autocomplete="nickname" maxlength="30" required :disabled="busy">
          </UiField>
          <UiField label="식당명" optional :error="errors.fields.store_name" v-slot="{ controlAttrs }">
            <input v-model.trim="form.store_name" v-bind="controlAttrs" name="store_name" autocomplete="organization" maxlength="100" :disabled="busy">
          </UiField>
          <UiAlert v-if="errors.message" tone="danger">{{ errors.message }}</UiAlert>
          <div class="profile-actions">
            <UiButton type="submit" :loading="saving" :disabled="busy || !changed">프로필 저장</UiButton>
            <UiButton variant="outline" :loading="loggingOut" :disabled="busy" @click="$emit('logout')">로그아웃</UiButton>
          </div>
        </form>
      </UiCard>

      <PurchaseOverview profile />
    </div>
  </div>
</template>

<style scoped>
.profile-layout { display: grid; grid-template-columns: minmax(280px, 0.95fr) minmax(0, 2.1fr); gap: 24px; align-items: start; }
.profile-card { padding: clamp(20px, 2.5vw, 28px); }
.profile-card__identity { display: flex; align-items: center; gap: 16px; margin-bottom: 22px; }
.profile-card__identity h2 { margin: 0; font-size: 22px; overflow-wrap: anywhere; }
.profile-card__identity p { margin: 4px 0 0; color: var(--color-muted); font-size: 14px; }
.profile-form { display: grid; gap: 16px; }
.profile-actions { display: grid; grid-template-columns: 1fr auto; gap: 10px; }
.profile-actions :deep(.ui-button) { min-height: 46px; }
@media (max-width: 920px) { .profile-layout { grid-template-columns: 1fr; } }
</style>
