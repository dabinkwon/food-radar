<script setup>
import brandMark from '../../assets/brand-mark.png'
import produce from '../../assets/account-produce.jpg'
import MarketHeading from '../market/MarketHeading.vue'
import MarketPage from '../market/MarketPage.vue'
import PaperNote from '../market/PaperNote.vue'

// 로그인·회원가입이 함께 쓰는 틀. 왼쪽에는 벽에 붙인 사진, 오른쪽에는 입력 폼이 들어간다.
defineProps({
  title: { type: String, required: true },
  description: String,
})
defineEmits(['submit'])
</script>

<template>
  <MarketPage>
    <PaperNote :padded="false" tape class="account-card">
      <div class="account-card__visual" aria-hidden="true">
        <figure class="polaroid">
          <img :src="produce" alt="" width="539" height="666">
          <figcaption>오늘의 장바구니</figcaption>
        </figure>
        <img class="logo-sticker" :src="brandMark" alt="" width="256" height="256">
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
    </PaperNote>
  </MarketPage>
</template>

<style scoped>
.account-card { max-width: 1080px; margin: 28px auto 0; display: grid; grid-template-columns: minmax(0, 0.9fr) minmax(0, 1.1fr); }
.account-card__visual { position: relative; display: grid; place-items: center; min-height: 420px; padding: 44px 32px; overflow: hidden; background: var(--paper-deep); border-right: 2px dashed var(--ink-soft); }
.polaroid { position: relative; width: min(260px, 82%); margin: 0 0 24px; padding: 12px 12px 14px; background: #fffdf7; box-shadow: 0 2px 3px rgb(42 31 23 / 0.2), 0 18px 30px -12px rgb(42 31 23 / 0.45); transform: rotate(-3deg); }
.polaroid img { display: block; width: 100%; height: auto; aspect-ratio: 4 / 4.6; object-fit: cover; background: #e8e4dc; }
.polaroid figcaption { padding-top: 10px; font-family: var(--font-note); font-size: 24px; font-weight: 700; letter-spacing: -0.03em; text-align: center; }
.polaroid::before { content: ""; position: absolute; top: -14px; left: 50%; width: 84px; height: 28px; margin-left: -42px; background: rgb(244 184 59 / 0.72); box-shadow: 0 1px 2px rgb(42 31 23 / 0.15); transform: rotate(3deg); }
/* 스티커처럼 흰 테두리를 두른다 (홈 히어로와 같은 모양) */
.logo-sticker {
  position: absolute; right: 8%; bottom: 6%; width: 120px; height: auto; transform: rotate(9deg);
  filter: drop-shadow(3px 0 0 #fff) drop-shadow(-3px 0 0 #fff) drop-shadow(0 3px 0 #fff) drop-shadow(0 -3px 0 #fff) drop-shadow(0 8px 9px rgb(42 31 23 / 0.3));
}
.account-card__content { min-width: 0; padding: clamp(26px, 4vw, 52px); align-self: center; }
.account-card__content :deep(.market-heading) { margin-bottom: 26px; }
.account-card__content :deep(.market-heading__title) { font-size: clamp(30px, 3.6vw, 42px); }
.account-form { display: grid; gap: 18px; }
.account-card__footer { margin-top: 24px; padding-top: 18px; border-top: 2px dotted rgb(42 31 23 / 0.28); font-size: 14px; color: var(--ink-soft); }
.account-card__footer :deep(a) { color: var(--marker-ink); font-weight: 700; }
@media (max-width: 760px) {
  .account-card { grid-template-columns: 1fr; max-width: 520px; }
  .account-card__visual { min-height: 0; padding: 36px 20px 28px; border-right: 0; border-bottom: 2px dashed var(--ink-soft); }
  .polaroid { width: min(190px, 60%); margin-bottom: 4px; }
  /* 사진 설명 글씨를 가리지 않도록 위쪽 모서리에 붙인다 */
  .logo-sticker { width: 78px; left: 7%; right: auto; top: 10%; bottom: auto; transform: rotate(-10deg); }
}
</style>
