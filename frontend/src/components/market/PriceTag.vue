<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import IngredientThumb from '../recommendation/IngredientThumb.vue'
import UiPriceChange from '../ui/UiPriceChange.vue'
import UiSkeleton from '../ui/UiSkeleton.vue'
import { ingredientCutout } from '../../utils/ingredientPhotos'

// 시장 가격표 한 장. 품목 이름, 빨간 매직 가격, 전일 대비, 시장·조사일을 보여 준다.
// hang: 줄에 매달린 모양(TagRope 안에서 사용). false이면 바닥에 놓인 가격표로 그려진다.
// to를 주면 가격표 전체가 링크가 된다.
const props = defineProps({
  name: String,
  variant: String,
  price: String,                  // 이미 포맷된 가격. 예: "2,450원"
  unit: { type: String, default: '/kg' },
  change: Number,                 // 전일 대비 퍼센트. 없으면 "자료 없음"
  showChange: { type: Boolean, default: true },
  where: String,                  // 예: "경동 · 2026.12.14"
  emptyText: { type: String, default: '수집된 시세가 없어요' },
  to: [String, Object],
  hang: { type: Boolean, default: true },
  tilt: { type: Number, default: 0 },   // 목록에서의 순서. 기울기를 번갈아 준다.
  headingLevel: { type: String, default: 'h3' },
  loading: Boolean,
})
const cutout = computed(() => ingredientCutout(props.name))
</script>

<template>
  <component :is="to ? RouterLink : 'div'" v-bind="to ? { to } : {}" class="price-tag" :class="[`price-tag--${tilt % 3}`, { 'price-tag--hang': hang, 'price-tag--link': to, 'price-tag--cut': cutout }]">
    <article class="price-tag__body">
      <span class="price-tag__hole" aria-hidden="true" />
      <img v-if="cutout" class="price-tag__cutout" :src="cutout" alt="" width="256" height="256">
      <template v-if="loading">
        <UiSkeleton width="50%" height="28px" /><UiSkeleton height="44px" /><UiSkeleton width="70%" />
      </template>
      <template v-else>
        <div class="price-tag__head">
          <div class="price-tag__heading">
            <component :is="headingLevel" class="price-tag__name">{{ name }}</component>
            <p v-if="variant" class="price-tag__variant">{{ variant }}</p>
          </div>
          <IngredientThumb v-if="name" class="price-tag__thumb" :name="name" :size="76" />
        </div>
        <p v-if="price" class="price-tag__price"><span class="price-tag__won">{{ price }}</span><small>{{ unit }}</small></p>
        <p v-else class="price-tag__empty">{{ emptyText }}</p>
        <p v-if="showChange && price" class="price-tag__change">
          <span>전일 대비</span>
          <UiPriceChange v-if="change != null" :percent="change" :digits="2" />
          <span v-else>자료 없음</span>
        </p>
        <p v-if="where" class="price-tag__where">{{ where }}</p>
      </template>
    </article>
  </component>
</template>

<style scoped>
.price-tag {
  --tilt: -1.4deg;
  position: relative;
  display: block;
  min-width: 0;
  color: inherit;
  text-decoration: none;
  transform: rotate(var(--tilt));
  transform-origin: 50% 0;
  filter: drop-shadow(0 12px 12px rgb(42 31 23 / 0.28));
}
.price-tag--1 { --tilt: 1.2deg; }
.price-tag--2 { --tilt: -0.7deg; }
.price-tag--link:focus-visible { outline: none; }
.price-tag--link:focus-visible .price-tag__body { outline: 3px solid var(--leaf); outline-offset: 4px; }

/* 줄에서 내려온 끈 (매달린 가격표만) */
.price-tag--hang::before {
  content: "";
  position: absolute;
  left: 50%;
  top: -34px;
  width: 3px;
  height: 46px;
  margin-left: -1px;
  background: var(--string);
}
.price-tag--hang.price-tag--link:hover, .price-tag--hang.price-tag--link:focus-visible { animation: price-tag-sway 1.1s ease-in-out; }
.price-tag:not(.price-tag--hang).price-tag--link { transition: transform 0.15s; }
.price-tag:not(.price-tag--hang).price-tag--link:hover { transform: rotate(0deg) translateY(-5px); }
@keyframes price-tag-sway {
  0% { transform: rotate(var(--tilt)); }
  22% { transform: rotate(calc(var(--tilt) + 4deg)); }
  50% { transform: rotate(calc(var(--tilt) - 3deg)); }
  78% { transform: rotate(calc(var(--tilt) + 1.2deg)); }
  100% { transform: rotate(var(--tilt)); }
}

.price-tag__body {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 4px;
  height: 100%;
  min-height: 232px;
  padding: 38px 24px 22px;
  background: var(--tag);
  /* 윗모서리를 비스듬히 자른 가격표 모양 */
  clip-path: polygon(12% 0, 88% 0, 100% 12%, 100% 100%, 0 100%, 0 12%);
}
.price-tag__body::after {
  content: "";
  position: absolute;
  inset: 10px;
  border: 2px dashed rgb(42 31 23 / 0.2);
  clip-path: polygon(11% 0, 89% 0, 100% 11%, 100% 100%, 0 100%, 0 11%);
  pointer-events: none;
}
.price-tag__hole {
  position: absolute;
  top: 12px;
  left: 50%;
  width: 16px;
  height: 16px;
  margin-left: -8px;
  border-radius: 50%;
  background: var(--paper);
  box-shadow: inset 0 2px 3px rgb(42 31 23 / 0.45);
}
.price-tag__head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.price-tag__heading { min-width: 0; }
.price-tag__name { margin: 0; font-family: var(--font-display); font-size: 32px; font-weight: 400; line-height: 1.15; overflow-wrap: anywhere; }
.price-tag__variant { margin: 0; color: var(--ink-soft); font-size: 13px; }
.price-tag__price { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px; margin: 12px 0 0; color: var(--marker); font-family: var(--font-display); }
.price-tag__won {
  padding-bottom: 8px;
  font-size: clamp(36px, 3.6vw, 46px);
  line-height: 1;
  letter-spacing: -0.02em;
  background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 10' preserveAspectRatio='none'%3E%3Cpath d='M2 6 C16 1 30 9 46 5 S78 1 92 6 S112 8 118 4' fill='none' stroke='%23d7311f' stroke-width='3.2' stroke-linecap='round'/%3E%3C/svg%3E") left bottom / 100% 9px no-repeat;
}
.price-tag__price small { color: var(--ink-soft); font-family: inherit; font-size: 15px; font-weight: 700; }
.price-tag__empty { margin: 14px 0 0; color: var(--ink-soft); font-size: 15px; }
.price-tag__change { display: flex; align-items: center; gap: 8px; margin: auto 0 0; padding-top: 14px; color: var(--ink-soft); font-size: 13px; }
.price-tag__where { margin: 2px 0 0; color: var(--ink-soft); font-family: var(--font-note); font-size: 21px; font-weight: 700; letter-spacing: -0.03em; }
.price-tag:not(:has(.price-tag__change)) .price-tag__where { margin-top: auto; padding-top: 14px; }
.price-tag__cutout { display: none; }   /* 차분한(calm) 화면에서만 쓴다 */
</style>
