import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import { useAuthStore } from '../stores/auth'
import { loginDestination } from '../utils/auth'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  scrollBehavior: (to, from, saved) => saved || (to.hash ? { el: to.hash } : { top: 0 }),
  routes: [
    { path: '/', name: 'home', component: HomeView, meta: { title: '홈' } },
    { path: '/ingredients', name: 'ingredients', component: () => import('../views/IngredientListView.vue'), meta: { title: '시세 조회' } },
    { path: '/ingredients/:id', name: 'ingredient-detail', component: () => import('../views/IngredientDetailView.vue'), meta: { title: '식자재 상세' } },
    { path: '/recommendations', name: 'recommendations', component: () => import('../views/RecommendationInputView.vue'), meta: { title: '구매 추천' } },
    { path: '/recommendations/result', name: 'recommendation-result', component: () => import('../views/RecommendationResultView.vue'), meta: { title: '시장별 비교 결과' } },
    { path: '/purchase-plans', name: 'purchases', component: () => import('../views/PurchasePlanListView.vue'), meta: { title: '구매 관리', requiresAuth: true } },
    { path: '/purchase-plans/:id', name: 'purchase-plan-detail', component: () => import('../views/PurchasePlanDetailView.vue'), props: true, meta: { title: '구매 계획 상세', requiresAuth: true } },
    { path: '/login', name: 'login', component: () => import('../views/LoginView.vue'), meta: { title: '로그인', guestOnly: true } },
    { path: '/signup', name: 'signup', component: () => import('../views/SignUpView.vue'), meta: { title: '회원가입', guestOnly: true } },
    { path: '/mypage', name: 'profile', component: () => import('../views/MyPageView.vue'), meta: { title: '마이페이지', requiresAuth: true } },
    { path: '/community', name: 'community', component: () => import('../views/PostListView.vue'), meta: { title: '커뮤니티' } },
    { path: '/community/new', name: 'post-create', component: () => import('../views/PostFormView.vue'), meta: { title: '글쓰기', requiresAuth: true } },
    { path: '/community/:id', name: 'post-detail', component: () => import('../views/PostDetailView.vue'), props: true, meta: { title: '게시글' } },
    { path: '/community/:id/edit', name: 'post-edit', component: () => import('../views/PostFormView.vue'), props: true, meta: { title: '게시글 수정', requiresAuth: true } },
    ...(import.meta.env.DEV
      ? [{ path: '/ui', name: 'ui-kit', component: () => import('../views/UiKitView.vue'), meta: { title: '공통 UI' } }]
      : []),
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('../views/NotFoundView.vue'),
      meta: { title: '페이지를 찾을 수 없어요' },
    },
  ],
})

router.beforeEach(async (to) => {
  if (!to.meta.requiresAuth && !to.meta.guestOnly) return

  const auth = useAuthStore()
  if (auth.restoring) await auth.restoreSession()

  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.guestOnly && auth.isAuthenticated) {
    return loginDestination(router, to.query.redirect)
  }
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · FOOD RADAR` : 'FOOD RADAR'
})

export default router
