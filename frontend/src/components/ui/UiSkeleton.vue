<script setup>
defineProps({
  width: { type: String, default: '100%' },
  height: { type: String, default: '16px' },
})
</script>

<template>
  <span class="ui-skeleton" :style="{ width, height }" aria-hidden="true" />
</template>

<style scoped>
.ui-skeleton {
  display: block;
  border-radius: 8px;
  background: linear-gradient(90deg, var(--color-neutral-soft) 25%, #f7f8f5 50%, var(--color-neutral-soft) 75%) 0 0 / 200% 100%;
  animation: shimmer 1.4s linear infinite;
}
@keyframes shimmer { to { background-position: -200% 0; } }
</style>
