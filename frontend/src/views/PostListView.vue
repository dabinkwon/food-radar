<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { getPosts } from '../api/community'
import { getMarkets } from '../api/ingredients'
import PageHeading from '../components/ui/PageHeading.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import UiBadge from '../components/ui/UiBadge.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiCard from '../components/ui/UiCard.vue'
import UiChip from '../components/ui/UiChip.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiIcon from '../components/ui/UiIcon.vue'
import UiPagination from '../components/ui/UiPagination.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import { dateTime, marketLabel } from '../utils/format'

const route = useRoute()
const router = useRouter()
const PAGE_SIZE = 10 // DRF PostPagination.page_size

function positiveInteger(value, fallback) {
  const number = Number(value)
  return typeof value === 'string' && /^\d+$/.test(value) && Number.isSafeInteger(number) && number > 0 ? number : fallback
}

// URL에 필터와 페이지를 저장해 상세 화면에서 돌아와도 목록 위치를 유지한다.
const marketId = computed(() => positiveInteger(route.query.market_id, null))
const page = computed(() => positiveInteger(route.query.page, 1))
const listQuery = computed(() => ({
  ...(marketId.value !== null ? { market_id: marketId.value } : {}),
  ...(page.value > 1 ? { page: page.value } : {}),
}))
const posts = ref([])
const total = ref(0)
const pageCount = computed(() => Math.ceil(total.value / PAGE_SIZE))
const loading = ref(true)
const error = ref(false)
const retry = ref(0)
const markets = ref([])
const marketLoading = ref(true)
const marketError = ref(false)
const marketRetry = ref(0)

function changeList(market, nextPage = 1) {
  router.push({ name: 'community', query: {
    ...(market !== null ? { market_id: market } : {}),
    ...(nextPage > 1 ? { page: nextPage } : {}),
  } })
}

watch([marketId, page, retry], async ([market, currentPage], _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  loading.value = true
  error.value = false
  try {
    const data = await getPosts({ page: currentPage, market_id: market ?? undefined }, controller.signal)
    if (controller.signal.aborted) return
    posts.value = data.results
    total.value = data.count
  } catch (err) {
    if (controller.signal.aborted) return
    // 글 삭제 등으로 현재 페이지가 사라지면 같은 필터의 첫 페이지로 돌아간다.
    if (err.response?.status === 404 && currentPage > 1) {
      await router.replace({ name: 'community', query: market === null ? {} : { market_id: market } })
    } else {
      error.value = true
    }
  } finally {
    if (!controller.signal.aborted) loading.value = false
  }
}, { immediate: true })

watch(marketRetry, async (_next, _previous, onCleanup) => {
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  marketLoading.value = true
  marketError.value = false
  try {
    const data = await getMarkets(controller.signal)
    if (!controller.signal.aborted) markets.value = data
  } catch {
    if (!controller.signal.aborted) marketError.value = true
  } finally {
    if (!controller.signal.aborted) marketLoading.value = false
  }
}, { immediate: true })
</script>

<template>
  <div>
    <PageHeading title="커뮤니티" description="시장 소식과 구매 경험을 다른 사장님들과 나눠요.">
      <UiButton :to="{ name: 'post-create', query: listQuery }"><UiIcon name="pencil" /> 글쓰기</UiButton>
    </PageHeading>

    <div class="market-filters" aria-label="시장 태그 필터">
      <UiChip :value="null" :model-value="marketId" @update:model-value="changeList($event)">전체</UiChip>
      <UiChip v-for="market in markets" :key="market.id" :value="market.id" :model-value="marketId" @update:model-value="changeList($event)">
        {{ marketLabel(market.name) }}
      </UiChip>
      <UiSkeleton v-if="marketLoading" width="100px" height="34px" />
    </div>
    <UiAlert v-if="marketError" tone="warning" class="market-alert">
      시장 태그를 불러오지 못했어요. <UiButton size="small" variant="outline" @click="marketRetry++">다시 시도</UiButton>
    </UiAlert>

    <UiCard v-if="loading" role="status" aria-label="게시글 목록 조회 중" class="loading-list">
      <UiSkeleton v-for="n in 5" :key="n" height="62px" />
    </UiCard>
    <UiCard v-else-if="error">
      <UiEmptyState title="게시글을 불러오지 못했어요" description="잠시 후 다시 시도해 주세요." icon="exclamation-circle">
        <UiButton @click="retry++">다시 시도</UiButton>
      </UiEmptyState>
    </UiCard>
    <UiCard v-else-if="!posts.length">
      <UiEmptyState title="아직 게시글이 없어요" description="시장 소식이나 구매 경험을 공유해 보세요." icon="chat-square-text">
        <UiButton v-if="marketId !== null" variant="outline" @click="changeList(null)">전체 게시글 보기</UiButton>
        <UiButton v-else :to="{ name: 'post-create', query: listQuery }">첫 글 작성하기</UiButton>
      </UiEmptyState>
    </UiCard>
    <template v-else>
      <p class="post-count" aria-live="polite">총 {{ total }}개의 게시글</p>
      <UiCard :padded="false" class="post-list-card">
        <ul class="post-list">
          <li v-for="post in posts" :key="post.id">
            <RouterLink :to="{ name: 'post-detail', params: { id: post.id }, query: listQuery }" class="post-row">
              <div class="post-row__main">
                <div class="post-row__title">
                  <UiBadge :tone="post.market_name ? 'soft' : 'neutral'">{{ marketLabel(post.market_name) || '시장 무관' }}</UiBadge>
                  <h2>{{ post.title }}</h2>
                </div>
                <p class="post-row__meta">{{ post.author_nickname || '사용자' }} · <time :datetime="post.created_at">{{ dateTime(post.created_at) }}</time></p>
              </div>
              <span class="post-row__comments"><UiIcon name="chat-square" /> 댓글 {{ post.comment_count }}</span>
            </RouterLink>
          </li>
        </ul>
      </UiCard>
      <UiPagination :page="page" :page-count="pageCount" @update:page="changeList(marketId, $event)" />
    </template>
  </div>
</template>

<style scoped>
.market-filters { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 24px; }
.market-alert { margin-bottom: 16px; }
.loading-list { display: grid; gap: 16px; }
.post-count { color: var(--color-muted); margin: 0 0 12px; font-size: 14px; }
.post-list-card { overflow: hidden; }
.post-list { list-style: none; padding: 0; margin: 0; }
.post-list li + li { border-top: 1px solid var(--color-border); }
.post-row { display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 20px 24px; color: inherit; text-decoration: none; transition: background .15s; }
.post-row:hover { background: var(--color-primary-soft); }
.post-row:focus-visible { outline-offset: -3px; }
.post-row__main { min-width: 0; }
.post-row__title { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
.post-row__title h2 { margin: 0; font-size: 17px; overflow-wrap: anywhere; min-width: 0; }
.post-row__meta { margin: 6px 0 0; font-size: 13px; color: var(--color-muted); }
.post-row__comments { display: inline-flex; flex: none; align-items: center; gap: 6px; font-size: 14px; color: var(--color-muted); white-space: nowrap; }
:deep(.ui-pagination) { flex-wrap: wrap; }
@media (max-width: 520px) {
  .post-row { gap: 10px; padding: 16px; align-items: flex-start; }
  .post-row__title { align-items: flex-start; flex-direction: column; }
  .post-row__comments { font-size: 12px; }
}
</style>
