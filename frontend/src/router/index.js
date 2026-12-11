import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  scrollBehavior: (to, from, saved) => saved || (to.hash ? { el: to.hash } : { top: 0 }),
  routes: [
    { path: '/', name: 'home', component: HomeView, meta: { title: '홈' } },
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
