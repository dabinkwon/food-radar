<script setup>
// 점선 테두리 종이 쪽지. 검색·조건 입력 영역, 안내와 오류 메시지를 담는다.
// tape: 위쪽에 마스킹 테이프를 붙인다. tilt: 살짝 기울인다(도). 입력 폼에는 기울이지 않는 편이 좋다.
defineProps({
  as: { type: String, default: 'div' },
  tape: Boolean,
  tilt: { type: Number, default: 0 },
  padded: { type: Boolean, default: true },
})
</script>

<template>
  <component :is="as" class="paper-note" :class="{ 'paper-note--padded': padded, 'paper-note--tape': tape }" :style="{ '--tilt': `${tilt}deg` }">
    <slot />
  </component>
</template>

<style scoped>
.paper-note {
  position: relative;
  min-width: 0;
  border: 2px dashed var(--ink-soft);
  border-radius: 6px;
  background: var(--tag);
  box-shadow: 0 10px 18px -10px rgb(42 31 23 / 0.35);
  transform: rotate(var(--tilt));
}
.paper-note--padded { padding: clamp(16px, 2.4vw, 26px); }
.paper-note--tape::before {
  content: "";
  position: absolute;
  top: -13px;
  left: 50%;
  width: 96px;
  height: 26px;
  margin-left: -48px;
  background: rgb(244 184 59 / 0.72);
  transform: rotate(-3deg);
}
</style>
