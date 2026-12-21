import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  scrollBehavior: (to, from, saved) => saved || (to.hash ? { el: to.hash } : { top: 0 }),
  routes: [
    { path: '/', name: 'home', component: HomeView, meta: { title: '홈' } },
    { path: '/ingredients', name: 'ingredients', component: () => import('../views/IngredientListView.vue'), meta: { title: '시세 조회' } },
    { path: '/ingredients/:id', name: 'ingredient-detail', component: () => import('../views/IngredientDetailView.vue'), meta: { title: '식자재 상세' } },
    { path: '/recommendations', name: 'recommendations', component: () => import('../views/RecommendationInputView.vue'), meta: { title: '구매 추천' } },
    { path: '/recommendations/result', name: 'recommendation-result', component: () => import('../views/RecommendationResultView.vue'), meta: { title: '시장별 비교 결과' } },
    { path: '/purchase-plans', name: 'purchases', component: () => import('../views/PurchasePlanListView.vue'), meta: { title: '구매 관리' } },
    { path: '/purchase-plans/:id', name: 'purchase-plan-detail', component: () => import('../views/PurchasePlanDetailView.vue'), props: true, meta: { title: '구매 계획 상세' } },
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

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · FOOD RADAR` : 'FOOD RADAR'
})

export default router
