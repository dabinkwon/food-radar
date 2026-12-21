<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createComment, deleteComment, deletePost, getPost } from '../api/community'
import MarketPage from '../components/market/MarketPage.vue'
import PaperNote from '../components/market/PaperNote.vue'
import Stamp from '../components/market/Stamp.vue'
import StickerButton from '../components/market/StickerButton.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import UiAvatar from '../components/ui/UiAvatar.vue'
import UiBreadcrumb from '../components/ui/UiBreadcrumb.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiField from '../components/ui/UiField.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import { useAuthStore } from '../stores/auth'
import { useToastStore } from '../stores/toast'
import { apiErrorMessage } from '../utils/errors'
import { dateTime, marketLabel } from '../utils/format'

const props = defineProps({ id: { type: [String, Number], required: true } })
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()

const article = ref(null)
const state = ref('loading')
const retry = ref(0)
const commentContent = ref('')
const commentError = ref('')
const actionError = ref('')
const mutation = ref('')
const busy = computed(() => Boolean(mutation.value))

const listLink = computed(() => ({ name: 'community', query: route.query }))
const loginLink = computed(() => ({ name: 'login', query: { redirect: route.fullPath } }))
const editLink = computed(() => ({ name: 'post-edit', params: { id: props.id }, query: route.query }))

// 닉네임은 중복될 수 있으므로 작성자 ID로 본인 여부를 판단한다.
function isOwner(authorId) {
  return auth.isAuthenticated && auth.account.id === authorId
}

watch([() => props.id, retry], async ([id], _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  state.value = 'loading'
  article.value = null
  commentContent.value = ''
  commentError.value = ''
  actionError.value = ''
  try {
    const data = await getPost(id, controller.signal)
    if (controller.signal.aborted) return
    article.value = data
    state.value = 'ready'
  } catch (error) {
    if (controller.signal.aborted) return
    state.value = error.response?.status === 404 ? 'notfound' : 'error'
  }
}, { immediate: true })

function isCurrent(postId) {
  return route.name === 'post-detail' && article.value?.id === postId && String(route.params.id) === String(postId)
}

function handleWriteError(error, token, fallback) {
  if (error.response?.status === 401 && auth.token === token) {
    auth.clearSession()
    toast.info('로그인 상태가 만료되었습니다. 다시 로그인해 주세요.')
    router.push(loginLink.value)
    return ''
  }
  return apiErrorMessage(error, fallback)
}

async function submitComment() {
  if (busy.value || !auth.isAuthenticated || !article.value) return
  commentError.value = ''
  actionError.value = ''
  const content = commentContent.value.trim()
  if (!content) {
    commentError.value = '댓글 내용을 입력해 주세요.'
    return
  }

  const postId = article.value.id
  const token = auth.token
  mutation.value = 'comment'
  try {
    const comment = await createComment(postId, content, token)
    if (!isCurrent(postId) || auth.token !== token) return
    if (!article.value.comments.some(item => item.id === comment.id)) article.value.comments.push(comment)
    commentContent.value = ''
    toast.success('댓글을 등록했어요.')
  } catch (error) {
    if (isCurrent(postId) && auth.token === token) {
      commentError.value = handleWriteError(error, token, '댓글을 등록하지 못했어요. 다시 시도해 주세요.')
    }
  } finally {
    mutation.value = ''
  }
}

async function removeComment(comment) {
  if (busy.value || !isOwner(comment.author_id) || !article.value) return
  if (!window.confirm('이 댓글을 삭제할까요?')) return
  const postId = article.value.id
  const token = auth.token
  actionError.value = ''
  mutation.value = `comment-${comment.id}`
  try {
    await deleteComment(postId, comment.id, token)
    if (!isCurrent(postId) || auth.token !== token) return
    article.value.comments = article.value.comments.filter(item => item.id !== comment.id)
    toast.success('댓글을 삭제했어요.')
  } catch (error) {
    if (isCurrent(postId) && auth.token === token) {
      actionError.value = handleWriteError(error, token, '댓글을 삭제하지 못했어요. 다시 시도해 주세요.')
    }
  } finally {
    mutation.value = ''
  }
}

async function removePost() {
  if (busy.value || !article.value || !isOwner(article.value.author.id)) return
  if (!window.confirm('게시글을 삭제할까요? 작성된 댓글도 함께 삭제됩니다.')) return
  const postId = article.value.id
  const token = auth.token
  actionError.value = ''
  mutation.value = 'post'
  try {
    await deletePost(postId, token)
    if (!isCurrent(postId) || auth.token !== token) return
    toast.success('게시글을 삭제했어요.')
    await router.replace(listLink.value)
  } catch (error) {
    if (isCurrent(postId) && auth.token === token) {
      actionError.value = handleWriteError(error, token, '게시글을 삭제하지 못했어요. 다시 시도해 주세요.')
    }
  } finally {
    mutation.value = ''
  }
}
</script>

<template>
  <MarketPage>
    <UiBreadcrumb :items="[{ label: '커뮤니티', to: listLink }, { label: '게시글' }]" />

    <div class="detail-layout">
      <PaperNote v-if="state === 'loading'" class="detail-loading" role="status" aria-label="게시글 조회 중">
        <UiSkeleton width="15%" />
        <UiSkeleton width="65%" height="36px" />
        <UiSkeleton height="100px" />
      </PaperNote>
      <PaperNote v-else-if="state === 'notfound'">
        <UiEmptyState title="게시글을 찾을 수 없어요" description="삭제되었거나 존재하지 않는 게시글입니다." icon="search">
          <StickerButton size="sm" :to="listLink">목록으로 이동</StickerButton>
        </UiEmptyState>
      </PaperNote>
      <PaperNote v-else-if="state === 'error'">
        <UiEmptyState title="게시글을 불러오지 못했어요" description="잠시 후 다시 시도해 주세요." icon="exclamation-circle">
          <StickerButton size="sm" @click="retry++">다시 시도</StickerButton>
        </UiEmptyState>
      </PaperNote>

      <template v-else-if="article">
        <PaperNote as="article" tape class="post-detail">
          <Stamp :tone="article.market ? 'marker' : 'ink'" :dashed="!article.market">{{ marketLabel(article.market?.name) || '시장 무관' }}</Stamp>
          <h1>{{ article.title }}</h1>
          <div class="post-meta">
            <p class="post-meta__author">
              <strong>{{ article.author.nickname || '사용자' }}</strong>
              <time :datetime="article.created_at">{{ dateTime(article.created_at) }}</time>
            </p>
            <div v-if="isOwner(article.author.id)" class="post-actions">
              <StickerButton variant="ghost" size="sm" :disabled="busy" @click="router.push(editLink)">수정</StickerButton>
              <StickerButton variant="danger" size="sm" :disabled="busy" @click="removePost">{{ mutation === 'post' ? '삭제하는 중…' : '삭제' }}</StickerButton>
            </div>
          </div>
          <p class="post-content">{{ article.content }}</p>
        </PaperNote>

        <UiAlert v-if="actionError" tone="danger">{{ actionError }}</UiAlert>

        <PaperNote as="section" aria-labelledby="comments-title" class="comment-card">
          <h2 id="comments-title">댓글 {{ article.comments.length }}</h2>
          <p v-if="!article.comments.length" class="no-comments">아직 댓글이 없어요. 첫 댓글을 남겨 보세요.</p>
          <ul v-else class="comment-list">
            <li v-for="comment in article.comments" :key="comment.id" class="comment">
              <UiAvatar :name="comment.author_nickname || '사용자'" />
              <div class="comment__body">
                <div class="comment__meta">
                  <div class="comment__author">
                    <strong>{{ comment.author_nickname || '사용자' }}</strong>
                    <time :datetime="comment.created_at">{{ dateTime(comment.created_at) }}</time>
                  </div>
                  <StickerButton v-if="isOwner(comment.author_id)" variant="danger" size="sm" :disabled="busy" @click="removeComment(comment)">
                    {{ mutation === `comment-${comment.id}` ? '삭제하는 중…' : '삭제' }}
                  </StickerButton>
                </div>
                <p class="comment__content">{{ comment.content }}</p>
              </div>
            </li>
          </ul>

          <div v-if="auth.restoring" class="comment-form" role="status" aria-label="로그인 상태 확인 중"><UiSkeleton height="46px" /></div>
          <form v-else-if="auth.isAuthenticated" class="comment-form" @submit.prevent="submitComment">
            <UiField label="댓글 쓰기" :error="commentError" v-slot="{ controlAttrs }">
              <textarea v-model="commentContent" v-bind="controlAttrs" name="comment" rows="3" placeholder="댓글을 입력하세요" required :disabled="busy" />
            </UiField>
            <div class="comment-form__actions">
              <StickerButton type="submit" :disabled="busy">{{ mutation === 'comment' ? '등록하는 중…' : '등록' }}</StickerButton>
            </div>
          </form>
          <div v-else class="comment-guest">
            <p>댓글을 작성하려면 로그인해 주세요.</p>
            <StickerButton :to="loginLink" variant="ghost" size="sm">로그인</StickerButton>
          </div>
        </PaperNote>
        <div class="detail-footer"><StickerButton :to="listLink" variant="ghost">목록으로</StickerButton></div>
      </template>
    </div>
  </MarketPage>
</template>

<style scoped>
.detail-layout { max-width: 860px; margin: 24px auto 0; display: grid; gap: 28px; }
.detail-loading { display: grid; gap: 18px; }
.post-detail, .comment-card { padding: clamp(22px, 3.2vw, 38px); }
.post-detail h1 { margin: 14px 0 16px; font-family: var(--font-display); font-size: clamp(28px, 4vw, 40px); font-weight: 400; line-height: 1.25; letter-spacing: -0.01em; overflow-wrap: anywhere; }
.post-meta { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; padding-bottom: 20px; border-bottom: 2px dotted rgb(42 31 23 / 0.28); }
.post-meta__author { display: flex; align-items: center; flex-wrap: wrap; gap: 10px; margin: 0; font-size: 14px; }
.post-meta time, .comment__meta time { color: var(--ink-soft); font-size: 13px; }
.post-actions { display: flex; gap: 10px; }
.post-content { margin: 24px 0 0; white-space: pre-wrap; line-height: 1.85; overflow-wrap: anywhere; }
.comment-card h2 { margin: 0 0 12px; font-family: var(--font-display); font-size: 26px; font-weight: 400; }
.no-comments { color: var(--ink-soft); font-size: 15px; padding-block: 12px; }
.comment-list { list-style: none; margin: 0; padding: 0; }
.comment { display: flex; align-items: flex-start; gap: 12px; padding-block: 16px; border-top: 2px dotted rgb(42 31 23 / 0.28); }
.comment__body { min-width: 0; flex: 1; }
.comment__meta { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.comment__author { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 14px; }
.comment__content { white-space: pre-wrap; overflow-wrap: anywhere; margin: 6px 0 0; }
.comment-form { display: grid; gap: 12px; margin-top: 22px; padding-top: 20px; border-top: 2px solid var(--ink); }
.comment-form__actions { display: flex; justify-content: flex-end; }
.comment-guest { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-top: 22px; padding: 14px 18px; border: 2px dashed var(--ink-soft); border-radius: 8px; }
.comment-guest p { color: var(--ink-soft); font-size: 14px; margin: 0; }
.detail-footer { display: flex; justify-content: flex-end; }
@media (max-width: 520px) { .post-actions { width: 100%; } }
</style>
