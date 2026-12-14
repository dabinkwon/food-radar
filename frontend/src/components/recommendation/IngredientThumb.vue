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
  border-radius: calc(var(--size) * 0.22);
  background: var(--color-neutral-soft);
  color: var(--color-text);
  font-size: calc(var(--size) * 0.42);
  font-weight: 800;
}
.thumb img { width: 100%; height: 100%; object-fit: cover; }
.thumb--green { background: #dfeae5; color: var(--color-primary-hover); }
.thumb--amber { background: var(--color-warning-soft); color: var(--color-warning); }
.thumb--sand { background: #efe9dc; color: #6b5a33; }
</style>
