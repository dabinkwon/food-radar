<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createPost, getPost, updatePost } from '../api/community'
import { getMarkets } from '../api/ingredients'
import PageHeading from '../components/ui/PageHeading.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import UiBreadcrumb from '../components/ui/UiBreadcrumb.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiCard from '../components/ui/UiCard.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiField from '../components/ui/UiField.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import { useAuthStore } from '../stores/auth'
import { useToastStore } from '../stores/toast'
import { apiErrorMessage } from '../utils/errors'
import { marketLabel } from '../utils/format'

const props = defineProps({ id: { type: [String, Number], default: null } })
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()
const editing = computed(() => props.id !== null)
const title = computed(() => editing.value ? '게시글 수정' : '글쓰기')
const listLink = computed(() => ({ name: 'community', query: route.query }))
const cancelLink = computed(() => editing.value
  ? { name: 'post-detail', params: { id: props.id }, query: route.query }
  : listLink.value)

const form = reactive({ title: '', market_id: null, content: '' })
const errors = ref({})
const errorMessage = ref('')
const markets = ref([])
const marketOptions = computed(() => [{ id: null, name: '선택 안 함' }, ...markets.value])
const state = ref('loading')
const saving = ref(false)
const retry = ref(0)

watch([() => props.id, () => auth.account?.id, retry], async ([id, accountId], _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  state.value = 'loading'
  errors.value = {}
  errorMessage.value = ''
  Object.assign(form, { title: '', market_id: null, content: '' })
  if (!accountId) return

  try {
    const [marketList, article] = await Promise.all([
      getMarkets(controller.signal),
      id !== null ? getPost(id, controller.signal) : Promise.resolve(null),
    ])
    if (controller.signal.aborted) return
    if (article && article.author.id !== accountId) {
      state.value = 'forbidden'
      return
    }
    markets.value = marketList
    if (article) Object.assign(form, { title: article.title, market_id: article.market?.id ?? null, content: article.content })
    state.value = 'ready'
  } catch (error) {
    if (controller.signal.aborted) return
    state.value = id !== null && error.response?.status === 404 ? 'notfound' : 'error'
  }
}, { immediate: true })

async function submit() {
  if (state.value !== 'ready' || saving.value || !auth.isAuthenticated) return
  errors.value = {}
  errorMessage.value = ''
  const body = { title: form.title.trim(), content: form.content.trim(), market_id: form.market_id }
  if (!body.title) errors.value.title = '제목을 입력해 주세요.'
  else if (body.title.length > 200) errors.value.title = '제목은 200자 이하로 입력해 주세요.'
  if (!body.content) errors.value.content = '내용을 입력해 주세요.'
  if (Object.keys(errors.value).length) return

  const token = auth.token
  const currentPath = route.fullPath
  const postId = props.id
  saving.value = true
  try {
    const saved = postId !== null
      ? await updatePost(postId, body, token)
      : await createPost(body, token)
    if (route.fullPath !== currentPath || auth.token !== token) return
    toast.success(postId !== null ? '게시글을 수정했어요.' : '게시글을 등록했어요.')
    await router.replace({ name: 'post-detail', params: { id: saved.id }, query: route.query })
  } catch (error) {
    if (route.fullPath !== currentPath || auth.token !== token) return
    if (error.response?.status === 401) {
      // 보호 경로의 로그인 이동은 App의 인증 상태 감시가 맡는다.
      auth.clearSession()
    } else {
      errorMessage.value = apiErrorMessage(error, '게시글을 저장하지 못했어요. 다시 시도해 주세요.')
    }
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div>
    <UiBreadcrumb :items="[{ label: '커뮤니티', to: listLink }, { label: title }]" />
    <div class="form-layout">
      <UiCard v-if="state === 'loading'" role="status" aria-label="글쓰기 화면 준비 중" class="form-loading">
        <UiSkeleton width="35%" height="36px" /><UiSkeleton height="46px" /><UiSkeleton height="200px" />
      </UiCard>
      <UiCard v-else-if="state === 'forbidden' || state === 'notfound'">
        <UiEmptyState :title="state === 'forbidden' ? '게시글을 수정할 권한이 없어요' : '게시글을 찾을 수 없어요'" :description="state === 'forbidden' ? '작성자만 게시글을 수정할 수 있습니다.' : '삭제되었거나 존재하지 않는 게시글입니다.'" icon="exclamation-circle">
          <UiButton :to="state === 'forbidden' ? cancelLink : listLink">{{ state === 'forbidden' ? '게시글로 돌아가기' : '목록으로 이동' }}</UiButton>
        </UiEmptyState>
      </UiCard>
      <UiCard v-else-if="state === 'error'">
        <UiEmptyState title="글쓰기 화면을 불러오지 못했어요" description="잠시 후 다시 시도해 주세요." icon="exclamation-circle">
          <UiButton @click="retry++">다시 시도</UiButton>
        </UiEmptyState>
      </UiCard>

      <UiCard v-else class="post-form-card">
        <PageHeading :title="title" />
        <form class="post-form" @submit.prevent="submit">
          <UiField label="제목" :error="errors.title" v-slot="{ controlAttrs }">
            <input v-model="form.title" v-bind="controlAttrs" name="title" maxlength="200" placeholder="제목을 입력하세요" required :disabled="saving">
          </UiField>

          <fieldset class="market-field" :disabled="saving">
            <legend>시장 태그 <span>(선택)</span></legend>
            <div class="market-options">
              <label v-for="market in marketOptions" :key="market.id ?? 'none'" class="market-option" :class="{ 'is-selected': form.market_id === market.id }">
                <input v-model="form.market_id" name="market_id" type="radio" :value="market.id">
                {{ marketLabel(market.name) }}
              </label>
            </div>
          </fieldset>

          <UiField label="내용" :error="errors.content" v-slot="{ controlAttrs }">
            <textarea v-model="form.content" v-bind="controlAttrs" name="content" rows="12" placeholder="시장 소식이나 구매 경험을 나눠 주세요" required :disabled="saving" />
          </UiField>
          <UiAlert v-if="errorMessage" tone="danger">{{ errorMessage }}</UiAlert>
          <div class="form-actions">
            <UiButton variant="outline" :disabled="saving" @click="router.push(cancelLink)">취소</UiButton>
            <UiButton type="submit" :loading="saving">{{ editing ? '수정하기' : '등록하기' }}</UiButton>
          </div>
        </form>
      </UiCard>
    </div>
  </div>
</template>

<style scoped>
.form-layout { max-width: 860px; margin: 24px auto 0; }
.form-loading { display: grid; gap: 18px; }
.post-form-card { padding: clamp(20px, 3vw, 36px); }
.post-form-card :deep(.page-heading) { margin-bottom: 22px; }
.post-form-card :deep(h1) { font-size: clamp(28px, 3.5vw, 36px); }
.post-form { display: grid; gap: 22px; }
.market-field { border: 0; padding: 0; margin: 0; min-width: 0; }
.market-field legend { padding: 0; font-size: 14px; font-weight: 700; margin-bottom: 8px; }
.market-field legend span { color: var(--color-muted); font-weight: 400; }
.market-options { display: flex; flex-wrap: wrap; gap: 8px; }
.market-option { display: inline-flex; align-items: center; gap: 6px; border: 1px solid var(--color-control-border); border-radius: 999px; padding: 10px 14px; font-size: 14px; font-weight: 600; cursor: pointer; }
.market-option.is-selected { border-color: var(--color-primary); background: var(--color-primary-soft); color: var(--color-primary-hover); }
.market-option input { margin: 0; accent-color: var(--color-primary); }
.market-field:disabled .market-option { opacity: .6; cursor: not-allowed; }
.post-form textarea { min-height: 260px; }
.form-actions { display: flex; flex-wrap: wrap; gap: 10px; justify-content: flex-end; }
.form-actions :deep(.ui-button) { min-height: 46px; }
</style>
