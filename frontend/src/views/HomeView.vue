<script setup>
import { onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import basket from '../assets/food-radar-basket.webp'
import RepresentativePrices from '../components/home/RepresentativePrices.vue'
import PurchaseOverview from '../components/home/PurchaseOverview.vue'
import MarketPage from '../components/market/MarketPage.vue'
import StickerButton from '../components/market/StickerButton.vue'

const router = useRouter()

// 흰 배경을 지운 재료 사진 (assets/ingredients-cutout)
const cutouts = import.meta.glob('../assets/ingredients-cutout/*.webp', { eager: true, query: '?url', import: 'default' })

// 시세를 보여 주는 식자재가 장바구니로 모이는 장면. angle은 원 위의 위치, fx·fy는 처음 날아오는 위치(cqw).
// 재료가 한 개씩 장바구니에 담기고, 모두 담기면 그대로 멈춘다.
// lx·ly·rot은 바구니 안에서 놓이는 자리(중심 기준 cqw)와 기울기.
const R = 38
const order = [0, 3, 1, 4, 2, 5]   // 이웃한 재료가 연달아 담기지 않게 순서를 섞는다
const orbit = [
  { name: '양파', file: 'onion', angle: -90, fx: 0, fy: -70, lx: -13, ly: -3, rot: -14 },
  { name: '당근', file: 'carrot', angle: -30, fx: 70, fy: -50, lx: 12, ly: -4, rot: 18 },
  { name: '감자', file: 'potato', angle: 30, fx: 80, fy: 40, lx: 7, ly: 7, rot: -8 },
  { name: '토마토', file: 'tomato', angle: 90, fx: 10, fy: 80, lx: -1, ly: -8, rot: 10 },
  { name: '시금치', file: 'spinach', angle: 150, fx: -80, fy: 50, lx: -9, ly: 7, rot: 22 },
  { name: '파', file: 'green-onion', angle: 210, fx: -75, fy: -45, lx: 0, ly: 1, rot: -20 },
].map((item, i) => {
  const rad = item.angle * Math.PI / 180
  const turn = order.indexOf(i)
  return {
    ...item,
    photo: cutouts[`../assets/ingredients-cutout/${item.file}.webp`],
    intro: 0.15 + i * 0.12,
    turn,
    z: 4 + turn,                       // 나중에 담긴 재료가 위에 쌓인다
    tx: -R * Math.sin(rad) + item.lx,  // 원 위 자리에서 바구니 안 자리까지의 거리
    ty: R * Math.cos(rad) + item.ly,
  }
})

// 재료별 상태: ''(원 위에서 대기) | 'in'(바구니에 담김)
const phase = reactive(Object.fromEntries(orbit.map(item => [item.name, ''])))
const basketEl = ref(null)
const timers = []
const wait = (fn, ms) => timers.push(setTimeout(fn, ms))

const IN_STEP = 900      // 재료 하나가 담기는 간격
const FLIGHT = 1150      // 날아가는 시간

function bump() {
  basketEl.value?.animate(
    [{ transform: 'scale(1, 1)' }, { transform: 'scale(1.025, 0.97)', offset: 0.3 }, { transform: 'scale(0.995, 1.012)', offset: 0.6 }, { transform: 'scale(1, 1)' }],
    { duration: 520, easing: 'ease-out' },
  )
}

function fill() {
  const byTurn = [...orbit].sort((a, b) => a.turn - b.turn)
  byTurn.forEach((item, k) => {
    wait(() => { phase[item.name] = 'in' }, k * IN_STEP)
    wait(bump, k * IN_STEP + FLIGHT * 0.8)
  })
}

onMounted(() => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    orbit.forEach(item => { phase[item.name] = 'in' })   // 움직임을 줄인 설정이면 담긴 모습으로 둔다
    return
  }
  wait(fill, 1600)   // 재료가 처음 모이는 연출이 끝난 뒤 시작
})
onBeforeUnmount(() => timers.forEach(clearTimeout))
</script>

<template>
  <MarketPage calm class="landing">
    <section class="hero" aria-labelledby="hero-title">
      <div class="hero__copy">
        <h1 id="hero-title">오늘 장볼 식자재,<br>어디가 제일 쌀까요?</h1>
        <p class="lead">시장별 소매 시세에 운송비까지 더해서, 가장 적게 드는 곳을 찾아 드려요.</p>
        <div class="cta">
          <StickerButton v-if="router.hasRoute('recommendations')" :to="{ name: 'recommendations' }">구매 추천 시작</StickerButton>
          <StickerButton :to="{ name: 'ingredients' }" variant="ghost">전체 시세 보기</StickerButton>
        </div>
      </div>

      <div class="stage" aria-hidden="true">
        <div class="stage__disc" />
        <div class="stage__ring" />
        <div v-for="item in orbit" :key="item.name" class="item" :class="phase[item.name] && `is-${phase[item.name]}`" :style="{ '--a': `${item.angle}deg`, '--fx': `${item.fx}cqw`, '--fy': `${item.fy}cqw`, '--tx': `${item.tx}cqw`, '--ty': `${item.ty}cqw`, '--intro': `${item.intro}s`, '--rot': `${item.rot}deg`, zIndex: item.z }">
          <div class="item__fly"><div class="item__pose"><img :src="item.photo" alt="" width="256" height="256"></div></div>
        </div>
        <img ref="basketEl" class="basket" :src="basket" alt="" width="480" height="367">
      </div>
    </section>

    <RepresentativePrices />
    <PurchaseOverview />
  </MarketPage>
</template>

<style scoped>
.landing { padding-bottom: 48px; }

.hero {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
  align-items: center;
  gap: clamp(28px, 5vw, 72px);
  padding-block: clamp(32px, 6vw, 80px) clamp(36px, 5vw, 64px);
}
h1 {
  margin: 0;
  font-family: var(--font-display);
  font-size: clamp(36px, 5.4vw, 68px);
  font-weight: 800;
  line-height: 1.18;
  letter-spacing: -0.04em;
  color: var(--ink);
}
.lead {
  max-width: 26em;
  margin: 24px 0 0;
  color: var(--ink-soft);
  font-size: clamp(16px, 1.4vw, 18px);
  line-height: 1.7;
}
.cta { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 36px; }

/* ───────── 식자재가 한곳으로 모이는 장면 ───────── */
.stage {
  --r: 38cqw;
  position: relative;
  container-type: inline-size;
  width: min(100%, 520px);
  aspect-ratio: 1;
  margin-inline: auto 0;
}
.stage__disc { position: absolute; inset: 2%; border-radius: 50%; background: #e9e4da; }
.stage__ring { position: absolute; inset: calc(50% - var(--r)); border: 1px dashed rgb(34 30 26 / 0.28); border-radius: 50%; }
.basket {
  position: absolute;
  left: 18%;
  top: 27%;
  width: 64%;
  height: auto;
  filter: drop-shadow(0 18px 16px rgb(34 30 26 / 0.3));
  animation: stage-center 0.7s var(--ease-out) both;
}
.item {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 0;
  height: 0;
  transform: rotate(var(--a)) translateY(calc(var(--r) * -1)) rotate(calc(var(--a) * -1));
}
.item__fly { animation: stage-gather 1.1s var(--ease-out) var(--intro) both; }
/* 바구니 위로 포물선을 그리며 올라가 입구 위에서 멈추고, 중력에 끌려 안으로 떨어진다 */
.item.is-in .item__pose { animation: stage-drop 1.15s linear both; }
.item img {
  display: block;
  position: absolute;
  left: -16.5cqw;
  top: -16.5cqw;
  width: 33cqw;
  height: 33cqw;
  object-fit: contain;
  filter: drop-shadow(0 8px 8px rgb(34 30 26 / 0.28));
}
@keyframes stage-gather {
  from { transform: translate(var(--fx), var(--fy)) scale(0.5); opacity: 0; }
  60% { opacity: 1; }
  to { transform: none; opacity: 1; }
}
@keyframes stage-drop {
  0% { transform: none; animation-timing-function: cubic-bezier(0.25, 0.7, 0.45, 1); }
  48% { transform: translate(var(--tx), calc(var(--ty) - 14cqw)) scale(0.98) rotate(calc(var(--rot) * 0.4)); animation-timing-function: cubic-bezier(0.55, 0, 0.9, 0.6); }
  80% { transform: translate(var(--tx), calc(var(--ty) + 1cqw)) scale(0.78, 0.68) rotate(var(--rot)); animation-timing-function: cubic-bezier(0.2, 0.7, 0.4, 1); }
  90% { transform: translate(var(--tx), calc(var(--ty) - 1.8cqw)) scale(0.7, 0.78) rotate(var(--rot)); animation-timing-function: ease-in; }
  100% { transform: translate(var(--tx), var(--ty)) scale(0.74) rotate(var(--rot)); }
}
@keyframes stage-center { from { transform: scale(0.7); opacity: 0; } to { transform: none; opacity: 1; } }
@media (prefers-reduced-motion: reduce) {
  .item__fly, .basket { animation: none; }
  .item.is-in .item__pose { animation-duration: 0.01ms; }
}
@media (max-width: 900px) {
  .hero { grid-template-columns: minmax(0, 1fr); }
  .stage { margin-inline: auto; }
}
@media (max-width: 520px) {
  .cta > * { flex: 1 1 100%; }
}
</style>
