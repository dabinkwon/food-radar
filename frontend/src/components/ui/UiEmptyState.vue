<script setup>
import UiIcon from './UiIcon.vue'

defineProps({
  title: { type: String, required: true },
  description: String,
  icon: { type: String, default: 'inbox' },
})
</script>

<template>
  <div class="ui-empty">
    <span class="ui-empty__icon"><UiIcon :name="icon" /></span>
    <h2>{{ title }}</h2>
    <p v-if="description">{{ description }}</p>
    <div class="ui-empty__actions"><slot /></div>
  </div>
</template>

<style scoped>
.ui-empty { display: grid; justify-items: center; gap: 8px; padding: 56px 16px; text-align: center; }
.ui-empty__icon { display: grid; width: 56px; height: 56px; place-items: center; border-radius: 16px; background: var(--color-primary-soft); color: var(--color-primary); font-size: 24px; }
h2 { margin: 8px 0 0; font-size: 20px; letter-spacing: -0.02em; }
p { margin: 0; max-width: 42ch; color: var(--color-muted); }
.ui-empty__actions { margin-top: 12px; }
.ui-empty__actions:empty { display: none; }
</style>
