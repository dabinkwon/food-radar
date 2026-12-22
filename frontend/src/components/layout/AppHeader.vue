<script setup>
import { ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import StickerButton from '../market/StickerButton.vue'
import UiAvatar from '../ui/UiAvatar.vue'
import UiButton from '../ui/UiButton.vue'
import UiIcon from '../ui/UiIcon.vue'

defineProps({
  account: Object,
  restoring: Boolean,
  loggingOut: Boolean,
})
defineEmits(['logout'])

const router = useRouter()
const route = useRoute()
const menuOpen = ref(false)
watch(() => route.fullPath, () => { menuOpen.value = false })

// 하위 경로(/purchase-plans/3 등)에서도 해당 메뉴를 현재 위치로 표시한다.
const inSection = (name) => {
  const base = router.resolve({ name }).path
  return base !== '/' && route.path.startsWith(`${base}/`)
}

const navigation = [
  { name: 'home', label: '홈' },
  { name: 'ingredients', label: '시세 조회' },
  { name: 'recommendations', label: '구매 추천' },
  { name: 'purchases', label: '구매 관리' },
  { name: 'community', label: '커뮤니티' },
]
</script>

<template>
  <header class="app-header">
    <a href="#main" class="skip-link">본문으로 건너뛰기</a>
    <div class="page-container app-header__inner">
      <RouterLink :to="{ name: 'home' }" class="brand">
        <img class="brand__mark" src="../../assets/brand-mark.png" alt="" width="40" height="40">
        FOOD RADAR
      </RouterLink>

      <button
        type="button"
        class="menu-toggle"
        :aria-expanded="menuOpen"
        aria-controls="primary-nav"
        :aria-label="menuOpen ? '메뉴 닫기' : '메뉴 열기'"
        @click="menuOpen = !menuOpen"
      >
        <UiIcon :name="menuOpen ? 'x-lg' : 'list'" />
      </button>

      <div id="primary-nav" class="app-header__menu" :class="{ 'is-open': menuOpen }">
        <nav aria-label="주 메뉴" class="app-nav">
          <template v-for="item in navigation" :key="item.name">
            <RouterLink
              v-if="router.hasRoute(item.name)"
              :to="{ name: item.name }"
              :class="{ 'is-section': inSection(item.name) }"
            >
              {{ item.label }}
            </RouterLink>
            <span v-else aria-disabled="true">{{ item.label }}</span>
          </template>
        </nav>

        <div v-if="account" class="account">
          <component
            :is="router.hasRoute('profile') ? RouterLink : 'span'"
            :to="router.hasRoute('profile') ? { name: 'profile' } : undefined"
            class="account__me"
            aria-label="마이페이지"
          >
            <UiAvatar :name="account.nickname || account.username" size="small" />
            <span class="account__name" :title="account.nickname || account.username">{{ account.nickname || account.username }}</span>
          </component>
          <UiButton size="small" variant="outline" :loading="loggingOut" @click="$emit('logout')">로그아웃</UiButton>
        </div>
        <div v-else-if="restoring" class="account" role="status">로그인 상태 확인 중</div>
        <div v-else-if="router.hasRoute('login') || router.hasRoute('signup')" class="account">
          <RouterLink v-if="router.hasRoute('login')" :to="{ name: 'login' }">로그인</RouterLink>
          <StickerButton v-if="router.hasRoute('signup')" :to="{ name: 'signup' }" size="sm" class="signup-btn">회원가입</StickerButton>
        </div>
      </div>
    </div>
  </header>
</template>

<style scoped>
.app-header {
  position: sticky;
  top: 0;
  z-index: 20;
  border-bottom: 1px solid var(--color-border);
  background: rgb(246 247 245 / 0.92);
  backdrop-filter: blur(10px);
}

.skip-link {
  position: absolute;
  left: 16px;
  top: -60px;
  padding: 10px 14px;
  border-radius: var(--radius-control);
  background: var(--color-text);
  color: var(--color-surface);
  font-weight: 700;
}
.skip-link:focus { top: 12px; }

.app-header__inner {
  display: flex;
  align-items: center;
  gap: 16px 28px;
  min-height: var(--header-height);
}

.app-header__menu { display: flex; flex: 1; align-items: center; gap: 28px; }

.brand, .app-nav, .account, .account__me { display: flex; align-items: center; }

.app-header a { color: inherit; text-decoration: none; }
/* 헤더의 일반 링크 규칙(색 상속)이 스티커 버튼의 글씨 색을 덮어쓰지 않게 한다 */
.app-header a.sticker-btn--primary { color: #fff; }
/* 회원가입 버튼은 다른 화면과 같은 올리브 그린 알약 */
.app-header a.sticker-btn--primary.signup-btn { border-radius: 999px; border-color: #31492a; background: #31492a; box-shadow: none; transform: none; }
.app-header a.sticker-btn--primary.signup-btn:hover { background: #456238; border-color: #456238; }

.brand { gap: 10px; font-size: 18px; font-weight: 800; letter-spacing: -0.01em; }

.brand__mark { width: 40px; height: 40px; object-fit: contain; filter: saturate(0.6) contrast(0.95); }

.app-nav { gap: 4px 28px; margin-inline-start: auto; font-weight: 600; }

.app-nav > * {
  position: relative;
  padding-block: 9px;
  white-space: nowrap;
  transition: color 0.15s;
}
/* 메뉴 표시는 글씨 색을 바꾸지 않고 모양으로 한다. 올리면 연두 선이 왼쪽에서 쓱 그어지고, 현재 페이지는 짙은 초록 물결 밑줄. */
.app-nav > a {
  padding-inline: 4px;
  /* 손으로 그은 듯 살짝 휜 얇은 선. 끝이 둥글고, 너비를 0에서 100%로 늘려 그어지는 느낌을 낸다 */
  background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 10' preserveAspectRatio='none'%3E%3Cpath d='M3 5.2 C26 3.4 52 6.6 78 4.8 S106 4.4 117 5.6' fill='none' stroke='%238fb36d' stroke-width='3.2' stroke-linecap='round'/%3E%3C/svg%3E") left bottom 6px / 0% 6px no-repeat;
  transition: background-size 0.35s cubic-bezier(0.22, 1, 0.36, 1);
}
.app-nav > a:hover, .app-nav > a:focus-visible { background-size: 100% 6px; }
.app-nav > a:focus-visible { border-radius: 4px; }
.app-nav > a.router-link-exact-active,
.app-nav > a.is-section,
.app-nav > a.router-link-active:not([href="/"]) {
  font-weight: 800;
  background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 10' preserveAspectRatio='none'%3E%3Cpath d='M2 6 C16 1 30 9 46 5 S78 1 92 6 S112 8 118 4' fill='none' stroke='%2342622f' stroke-width='2.8' stroke-linecap='round'/%3E%3C/svg%3E") left bottom 5px / 100% 7px no-repeat;
}
.app-nav > a:focus-visible { outline: 2px solid var(--calm-button, var(--color-primary)); outline-offset: 2px; }
.app-nav [aria-disabled="true"] { color: var(--color-muted); opacity: 0.7; }

.account {
  gap: 12px;
  padding-inline-start: 20px;
  border-inline-start: 1px solid var(--color-border);
  font-size: 14px;
  white-space: nowrap;
}
.account__me { gap: 8px; font-weight: 600; min-width: 0; }
/* 계정 아바타: 랜딩의 연한 풀색 면에 짙은 올리브 글씨 (테마 화면 밖이라 market-page의 아바타 규칙이 닿지 않는다) */
.account__me :deep(.ui-avatar) { border: 1px solid #cfd9bd; background: #eef1e4; color: #31492a; font-family: inherit; font-size: 15px; font-weight: 700; }
.account__name { max-width: 130px; overflow: hidden; text-overflow: ellipsis; }

.menu-toggle {
  display: none;
  margin-inline-start: auto;
  width: 44px;
  height: 44px;
  border: 1px solid var(--color-control-border);
  border-radius: 8px;
  background: var(--color-surface);
  color: var(--color-text);
  font-size: 20px;
  cursor: pointer;
}

@media (max-width: 980px) {
  .menu-toggle { display: grid; place-items: center; }

  .app-header__menu {
    position: absolute;
    inset: 100% 0 auto;
    display: none;
    flex-direction: column;
    align-items: stretch;
    gap: 0;
    padding: 8px var(--page-gutter) 20px;
    border-bottom: 1px solid var(--color-border);
    background: var(--color-background);
    box-shadow: var(--shadow-float);
  }
  .app-header__menu.is-open { display: flex; }

  .app-nav { flex-direction: column; align-items: stretch; margin: 0; gap: 0; }
  .app-nav > * { padding-block: 14px; border-bottom: 1px solid var(--color-border); }
  /* 펼친 메뉴는 줄 전체가 눌리는 모양이라 형광펜·물결 대신 초록 글씨로 현재 위치를 보여 준다 */
  .app-nav > a, .app-nav > a:hover, .app-nav > a:focus-visible { padding-inline: 0; background: none; transition: none; }
  .app-nav > a.router-link-exact-active,
  .app-nav > a.is-section,
  .app-nav > a.router-link-active:not([href="/"]) { background: none; color: var(--calm-button, var(--color-primary)); }
  .account { margin-top: 16px; padding: 0; border: 0; justify-content: space-between; }
}
</style>
