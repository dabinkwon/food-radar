<script setup>
defineProps({
  as: { type: String, default: 'div' },
  padded: { type: Boolean, default: true },
  tone: { type: String, default: 'default' },
})
</script>

<template>
  <component :is="as" class="ui-card" :class="[`ui-card--${tone}`, { 'ui-card--padded': padded }]">
    <slot />
  </component>
</template>

<style scoped>
.ui-card {
  min-width: 0;
  border: 1px solid var(--color-border);
  border-radius: 16px;
  background: var(--color-surface);
  box-shadow: 0 1px 2px rgb(25 28 27 / 0.04), 0 8px 24px -12px rgb(25 28 27 / 0.1);
}

.ui-card--soft { background: #f0f6f2; box-shadow: none; }

.ui-card--padded {
  padding: clamp(16px, 2.1vw, 24px);
}
</style>
