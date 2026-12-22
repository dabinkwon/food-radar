<script setup>
import { ingredientCutout } from '../../utils/ingredientPhotos'
import MarketHeading from '../market/MarketHeading.vue'
import MarketPage from '../market/MarketPage.vue'

// 로그인·회원가입이 함께 쓰는 틀. 왼쪽에는 재료 사진, 오른쪽에는 입력 폼이 들어간다.
defineProps({
  title: { type: String, required: true },
  description: String,
})
defineEmits(['submit'])
const photos = ['양파', '당근', '토마토', '감자'].map(name => ingredientCutout(name))
</script>

<template>
  <MarketPage calm>
    <div class="account-card">
      <div class="account-card__visual" aria-hidden="true">
        <p class="brand">FOOD RADAR</p>
        <div class="photos">
          <img v-for="(src, i) in photos" :key="i" :src="src" alt="" width="256" height="256" :class="`p-${i}`">
        </div>
      </div>
      <div class="account-card__content">
        <MarketHeading level="h1" :title="title" :note="description" />
        <form class="account-form" @submit.prevent="$emit('submit')">
          <slot />
        </form>
        <div v-if="$slots.footer" class="account-card__footer">
          <slot name="footer" />
        </div>
      </div>
    </div>
  </MarketPage>
</template>

<style scoped>
.account-card { max-width: 1040px; margin: clamp(20px, 3vw, 40px) auto 0; display: grid; grid-template-columns: minmax(0, 0.85fr) minmax(0, 1.15fr); border-radius: 28px; overflow: hidden; background: #fff; box-shadow: 0 0 0 1px var(--calm-line); }
.account-card__visual { position: relative; min-height: 460px; padding: 36px; background: var(--calm-tint); }
.brand { margin: 0; color: var(--calm-button); font-size: 15px; font-weight: 800; letter-spacing: 0.04em; }
.photos { position: absolute; inset: 70px 20px 20px; }
.photos img { position: absolute; height: auto; filter: drop-shadow(0 14px 12px rgb(34 30 26 / 0.22)); }
.p-0 { width: 52%; left: 4%; top: 4%; }
.p-1 { width: 44%; right: 2%; top: 22%; }
.p-2 { width: 46%; left: 6%; bottom: 8%; }
.p-3 { width: 38%; right: 8%; bottom: 0; }
.account-card__content { min-width: 0; padding: clamp(28px, 4vw, 56px); align-self: center; }
.account-card__content :deep(.market-heading) { margin-bottom: 26px; }
.account-card__content :deep(.market-heading__title) { font-size: clamp(28px, 3.4vw, 38px); }
.account-form { display: grid; gap: 18px; }
.account-card__footer { margin-top: 24px; padding-top: 18px; border-top: 1px solid var(--calm-line); font-size: 14px; color: var(--ink-soft); }
.account-card__footer :deep(a) { color: var(--calm-button); font-weight: 700; }
@media (max-width: 760px) {
  .account-card { grid-template-columns: 1fr; max-width: 520px; }
  .account-card__visual { display: none; }
}
</style>
