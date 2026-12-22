<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { getPosts } from '../api/community'
import { getMarkets } from '../api/ingredients'
import MarketHeading from '../components/market/MarketHeading.vue'
import MarketPage from '../components/market/MarketPage.vue'
import PaperNote from '../components/market/PaperNote.vue'
import Stamp from '../components/market/Stamp.vue'
import StickerButton from '../components/market/StickerButton.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiIcon from '../components/ui/UiIcon.vue'
import UiPagination from '../components/ui/UiPagination.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import { dateTime, marketLabel } from '../utils/format'
import { ingredientCutout } from '../utils/ingredientPhotos'

// 배너 오른쪽 장식 사진
const decor = ['파', '양파', '당근'].map(name => ingredientCutout(name))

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
  <MarketPage calm>
    <section class="banner" aria-labelledby="community-title">
      <div>
        <h1 id="community-title">커뮤니티</h1>
        <p class="lead">시장 소식과 구매 경험을 다른 사장님들과 나눠요.</p>
        <StickerButton :to="{ name: 'post-create', query: listQuery }"><UiIcon name="pencil" />글쓰기</StickerButton>
      </div>
      <div class="banner__art" aria-hidden="true">
        <img v-for="(src, i) in decor" :key="i" :src="src" alt="" width="256" height="256" :class="`art-${i}`">
      </div>
    </section>

    <div class="market-filters" role="group" aria-label="시장 태그 필터">
      <button type="button" :aria-pressed="marketId === null" @click="changeList(null)">전체</button>
      <button v-for="market in markets" :key="market.id" type="button" :aria-pressed="marketId === market.id" @click="changeList(market.id)">
        {{ marketLabel(market.name) }}
      </button>
      <UiSkeleton v-if="marketLoading" width="100px" height="40px" />
    </div>
    <UiAlert v-if="marketError" tone="warning" class="market-alert">
      시장 태그를 불러오지 못했어요. <StickerButton size="sm" variant="ghost" @click="marketRetry++">다시 시도</StickerButton>
    </UiAlert>

    <PaperNote v-if="loading" role="status" aria-label="게시글 목록 조회 중" class="loading-list">
      <UiSkeleton v-for="n in 5" :key="n" height="62px" />
    </PaperNote>
    <PaperNote v-else-if="error">
      <UiEmptyState title="게시글을 불러오지 못했어요" description="잠시 후 다시 시도해 주세요." icon="exclamation-circle">
        <StickerButton size="sm" @click="retry++">다시 시도</StickerButton>
      </UiEmptyState>
    </PaperNote>
    <PaperNote v-else-if="!posts.length">
      <UiEmptyState title="아직 게시글이 없어요" description="시장 소식이나 구매 경험을 공유해 보세요." icon="chat-square-text">
        <StickerButton v-if="marketId !== null" size="sm" variant="ghost" @click="changeList(null)">전체 게시글 보기</StickerButton>
        <StickerButton v-else size="sm" :to="{ name: 'post-create', query: listQuery }">첫 글 작성하기</StickerButton>
      </UiEmptyState>
    </PaperNote>
    <template v-else>
      <p class="post-count" aria-live="polite">총 {{ total }}개의 게시글</p>
      <PaperNote :padded="false" class="post-list-card">
        <ul class="post-list">
          <li v-for="post in posts" :key="post.id">
            <RouterLink :to="{ name: 'post-detail', params: { id: post.id }, query: listQuery }" class="post-row">
              <div class="post-row__main">
                <div class="post-row__title">
                  <Stamp :tone="post.market_name ? 'marker' : 'ink'" :dashed="!post.market_name">{{ marketLabel(post.market_name) || '시장 무관' }}</Stamp>
                  <h2>{{ post.title }}</h2>
                </div>
                <p class="post-row__meta">{{ post.author_nickname || '사용자' }} · <time :datetime="post.created_at">{{ dateTime(post.created_at) }}</time></p>
              </div>
              <span class="post-row__comments"><UiIcon name="chat-square" /> 댓글 {{ post.comment_count }}</span>
            </RouterLink>
          </li>
        </ul>
      </PaperNote>
      <UiPagination :page="page" :page-count="pageCount" @update:page="changeList(marketId, $event)" />
    </template>
  </MarketPage>
</template>

<style scoped>
.banner {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(0, 0.7fr);
  align-items: center;
  gap: 24px;
  margin: clamp(20px, 3vw, 40px) 0 clamp(24px, 3vw, 36px);
  padding: clamp(26px, 3.6vw, 44px) clamp(24px, 4vw, 56px);
  border-radius: 28px;
  background: var(--calm-tint);
  overflow: hidden;
}
h1 { margin: 0; font-size: clamp(32px, 4.2vw, 50px); font-weight: 800; line-height: 1.15; letter-spacing: -0.04em; }
.lead { margin: 12px 0 24px; color: var(--ink-soft); font-size: clamp(15px, 1.4vw, 17px); line-height: 1.65; }
.banner__art { position: relative; min-height: 140px; }
.banner__art img { position: absolute; height: auto; filter: drop-shadow(0 12px 10px rgb(34 30 26 / 0.22)); }
.art-0 { width: 40%; left: 6%; top: 4%; }
.art-1 { width: 48%; right: 2%; top: 0; }
.art-2 { width: 42%; left: 30%; bottom: -10%; }

.market-filters { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 22px; }
.market-filters button {
  min-height: 38px; padding: 6px 18px; border: 1px solid rgb(34 30 26 / 0.3); border-radius: 999px;
  background: transparent; color: var(--ink); font: inherit; font-size: 14px; font-weight: 600; cursor: pointer;
  transition: background 0.15s, border-color 0.15s;
}
.market-filters button:hover { background: rgb(34 30 26 / 0.05); }
.market-filters button[aria-pressed='true'] { border-color: var(--calm-button); background: var(--calm-button); color: #fff; }
.market-filters button:focus-visible { outline: 2px solid var(--calm-button); outline-offset: 3px; }
.market-alert { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 18px; }
.loading-list { display: grid; gap: 12px; }
.post-count { margin: 0 0 14px; color: var(--ink-soft); font-size: 15px; }
.post-list-card { overflow: hidden; }
.post-list { margin: 0; padding: 0; list-style: none; }
.post-list li + li { border-top: 1px solid var(--calm-line); }
.post-row { display: flex; align-items: center; justify-content: space-between; gap: 18px; padding: 18px 26px; color: inherit; text-decoration: none; transition: background 0.15s; }
.post-row:hover { background: rgb(255 255 255 / 0.6); }
.post-row:focus-visible { outline: 2px solid var(--calm-button); outline-offset: -2px; }
.post-row__main { min-width: 0; }
.post-row__title { display: flex; align-items: center; gap: 12px; min-width: 0; }
.post-row__title h2 { margin: 0; overflow: hidden; font-size: 17px; font-weight: 700; letter-spacing: -0.02em; text-overflow: ellipsis; white-space: nowrap; }
.post-row__meta { margin: 6px 0 0; color: var(--ink-soft); font-size: 13px; }
.post-row__comments { flex: none; color: var(--ink-soft); font-size: 14px; font-weight: 600; }
@media (max-width: 760px) {
  .banner { grid-template-columns: minmax(0, 1fr); }
  .banner__art { display: none; }
}
@media (max-width: 640px) {
  .post-row { flex-direction: column; align-items: flex-start; gap: 8px; padding: 16px 18px; }
  .post-row__title { flex-wrap: wrap; gap: 8px; }
  .post-row__title h2 { white-space: normal; }
}
</style>
