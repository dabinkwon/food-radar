<script setup>
import { useRouter } from 'vue-router'
import brandMark from '../assets/brand-mark.png'
import produce from '../assets/account-produce.jpg'
import RepresentativePrices from '../components/home/RepresentativePrices.vue'
import PurchaseOverview from '../components/home/PurchaseOverview.vue'
import MarketPage from '../components/market/MarketPage.vue'
import StickerButton from '../components/market/StickerButton.vue'

const router = useRouter()
</script>

<template>
  <MarketPage class="landing">
    <section class="hero" aria-labelledby="hero-title">
      <div class="hero__copy">
        <p class="note">장 보러 가기 전에, 가격표부터</p>
        <h1 id="hero-title">
          오늘 장볼 식자재,<br>
          어디가 <span class="circled">제일 쌀까?</span>
        </h1>
        <p class="lead">시장별 소매 시세에 운송비까지 더해서 가장 적게 드는 곳을 찾아 드려요.</p>

        <div class="cta">
          <StickerButton v-if="router.hasRoute('recommendations')" :to="{ name: 'recommendations' }">
            구매 추천 시작 <span aria-hidden="true">→</span>
          </StickerButton>
        </div>
      </div>

      <div class="hero__board" aria-hidden="true">
        <figure class="polaroid">
          <img :src="produce" alt="" width="539" height="666">
          <figcaption>오늘의 장바구니</figcaption>
        </figure>
        <img class="logo-sticker" :src="brandMark" alt="" width="256" height="256">
      </div>
    </section>

    <RepresentativePrices />
    <PurchaseOverview />
  </MarketPage>
</template>

<style scoped>
.landing { padding-bottom: 24px; }

/* ───────── 히어로 ───────── */
.hero {
  display: grid;
  grid-template-columns: minmax(0, 1.12fr) minmax(0, 0.88fr);
  align-items: center;
  gap: clamp(24px, 4vw, 56px);
  padding-block: clamp(28px, 5vw, 64px) clamp(24px, 4vw, 44px);
}
.note {
  display: inline-block;
  margin: 0 0 14px;
  color: var(--marker-ink);
  font-family: var(--font-note);
  font-size: clamp(22px, 2.4vw, 28px);
  font-weight: 700;
  letter-spacing: -0.03em;
  transform: rotate(-2deg);
  transform-origin: left center;
}
.note::before { content: "✎ "; }
h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: clamp(40px, 6.2vw, 84px);
  font-weight: 400;
  line-height: 1.12;
  letter-spacing: -0.02em;
  color: var(--ink);
}
/* 빨간 매직으로 동그라미 친 글자 */
.circled {
  position: relative;
  display: inline-block;
  padding-inline: 0.14em;
  color: var(--marker);
  white-space: nowrap;
}
.circled::after {
  content: "";
  position: absolute;
  inset: -0.12em -0.14em -0.1em;
  background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 90' preserveAspectRatio='none'%3E%3Cpath d='M20 50 C14 20 100 8 168 9 C246 10 292 24 288 48 C284 74 204 82 140 80 C74 78 12 72 16 46 C18 30 44 20 78 14' fill='none' stroke='%23d7311f' stroke-width='5' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center / 100% 100% no-repeat;
  pointer-events: none;
}
.lead {
  max-width: 30em;
  margin: 22px 0 0;
  color: var(--ink-soft);
  font-size: clamp(16px, 1.5vw, 19px);
  line-height: 1.65;
}

.cta { display: flex; flex-wrap: wrap; gap: 14px 16px; margin-top: 30px; }

/* ───────── 히어로 오른쪽: 벽에 붙인 사진, 스티커 ───────── */
.hero__board { position: relative; min-height: 440px; }
.polaroid {
  position: absolute;
  top: 6px;
  right: clamp(0px, 3vw, 36px);
  width: min(300px, 62%);
  margin: 0;
  padding: 12px 12px 14px;
  background: #fffdf7;
  box-shadow: 0 2px 3px rgb(42 31 23 / 0.2), 0 18px 30px -12px rgb(42 31 23 / 0.45);
  transform: rotate(3.2deg);
}
.polaroid img { display: block; width: 100%; height: auto; aspect-ratio: 4 / 4.6; object-fit: cover; background: #e8e4dc; }
.polaroid figcaption {
  padding-top: 10px;
  color: var(--ink);
  font-family: var(--font-note);
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -0.03em;
  text-align: center;
  transform: rotate(-1deg);
}
/* 마스킹 테이프 */
.polaroid::before, .polaroid::after {
  content: "";
  position: absolute;
  top: -14px;
  width: 84px;
  height: 28px;
  background: rgb(244 184 59 / 0.72);
  box-shadow: 0 1px 2px rgb(42 31 23 / 0.15);
}
.polaroid::before { left: -22px; transform: rotate(-38deg); }
.polaroid::after { right: -22px; transform: rotate(36deg); background: rgb(215 49 31 / 0.55); }

.logo-sticker {
  position: absolute;
  left: clamp(0px, 2vw, 18px);
  bottom: 0;
  width: clamp(150px, 17vw, 216px);
  height: auto;
  transform: rotate(-9deg);
  /* 스티커처럼 흰 테두리를 두른다 */
  filter:
    drop-shadow(3px 0 0 #fff) drop-shadow(-3px 0 0 #fff) drop-shadow(0 3px 0 #fff) drop-shadow(0 -3px 0 #fff)
    drop-shadow(0 8px 9px rgb(42 31 23 / 0.3));
}
@media (max-width: 900px) {
  .hero { grid-template-columns: minmax(0, 1fr); }
  .hero__board { min-height: 380px; max-width: 460px; margin-inline: auto; width: 100%; }
  .polaroid { right: 6%; width: min(260px, 66%); }
}
@media (max-width: 520px) {
  .cta > * { flex: 1 1 100%; }
  .hero__board { min-height: 340px; }
}
</style>
