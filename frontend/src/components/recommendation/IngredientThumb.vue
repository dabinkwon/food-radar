<script setup>
import { computed, ref, watch } from 'vue'
import { ingredientPhoto } from '../../utils/ingredientPhotos'

// 공통 식자재 썸네일. 등록된 식자재에는 이름에 맞는 사진을 표시한다.
const props = defineProps({
  name: { type: String, required: true },
  image: String,
  tone: { type: String, default: 'neutral' },
  size: { type: Number, default: 52 },
})

const source = computed(() => ingredientPhoto(props.name) || props.image)
const failed = ref(false)
watch(source, () => { failed.value = false })
</script>

<template>
  <span class="thumb" :class="`thumb--${tone}`" :style="{ '--size': `${size}px` }" aria-hidden="true">
    <img v-if="source && !failed" :src="source" alt="" loading="lazy" @error="failed = true">
    <template v-else>{{ [...name][0] || '?' }}</template>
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
