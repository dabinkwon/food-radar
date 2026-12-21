<script setup>
// 도장처럼 찍힌 짧은 라벨. 상태(완료, 최저가)나 개수("5곳 비교")를 보여 줄 때 쓴다.
defineProps({
  tone: { type: String, default: 'leaf' },   // leaf(초록) | marker(빨강) | ink(먹색)
  dashed: Boolean,
})
</script>

<template>
  <span class="stamp" :class="[`stamp--${tone}`, { 'stamp--dashed': dashed }]"><slot /></span>
</template>

<style scoped>
.stamp {
  display: inline-block;
  padding: 2px 11px;
  border: 2px solid currentColor;
  border-radius: 6px;
  font-family: var(--font-display);
  font-size: 15px;
  line-height: 1.5;
  white-space: nowrap;
  transform: rotate(-4deg);
}
.stamp--leaf { color: var(--leaf); }
.stamp--marker { color: var(--marker-ink); }
.stamp--ink { color: var(--ink-soft); }
.stamp--dashed { border-style: dashed; }
</style>
