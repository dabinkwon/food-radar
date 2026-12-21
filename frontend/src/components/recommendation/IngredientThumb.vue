<script setup>
// 식자재 썸네일. image가 없으면 이름 첫 글자를 담은 자리표시 타일을 보여 준다.
defineProps({
  name: { type: String, required: true },
  image: String,
  tone: { type: String, default: 'neutral' },
  size: { type: Number, default: 52 },
})
</script>

<template>
  <span class="thumb" :class="`thumb--${tone}`" :style="{ '--size': `${size}px` }" aria-hidden="true">
    <img v-if="image" :src="image" alt="" loading="lazy">
    <template v-else>{{ [...name][0] }}</template>
  </span>
</template>

<style scoped>
.thumb {
  display: inline-grid;
  flex: none;
  width: var(--size);
  height: var(--size);
  place-items: center;
  overflow: hidden;
  border: 2px solid var(--ink, #191c1b);
  border-radius: calc(var(--size) * 0.2);
  background: var(--paper-deep, var(--color-neutral-soft));
  box-shadow: 2px 2px 0 rgb(42 31 23 / 0.22);
  color: var(--ink, var(--color-text));
  font-family: var(--font-display, inherit);
  font-size: calc(var(--size) * 0.46);
  font-weight: 400;
}
.thumb img { width: 100%; height: 100%; object-fit: cover; }
.thumb--green { background: #dcead7; }
.thumb--amber { background: #f9e4b8; }
.thumb--sand { background: #efe3c8; }
</style>
