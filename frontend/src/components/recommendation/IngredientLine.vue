<script setup>
import IngredientThumb from './IngredientThumb.vue'

// 썸네일 + 품목명 + 보조 설명 한 줄. 표의 품목 칸에 쓴다.
defineProps({
  name: { type: String, required: true },
  image: String,
  tone: String,
  size: { type: Number, default: 44 },
  sub: String,
})
</script>

<template>
  <span class="line">
    <IngredientThumb :name="name" :image="image" :tone="tone" :size="size" />
    <span>
      <strong>{{ name }}</strong>
      <small v-if="sub">{{ sub }}</small>
    </span>
  </span>
</template>

<style scoped>
.line { display: flex; align-items: center; gap: 12px; }
strong, small { display: block; }
strong { font-size: 15px; }
small { color: var(--color-muted); font-size: 12px; font-weight: 400; }
@media (max-width: 640px) { small { display: none; } }
</style>
