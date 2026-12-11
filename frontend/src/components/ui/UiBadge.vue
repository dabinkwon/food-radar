<script setup>
defineProps({
  tone: { type: String, default: 'soft' },
})
</script>

<template>
  <span class="ui-badge" :class="`ui-badge--${tone}`"><slot /></span>
</template>

<style scoped>
.ui-badge {
  display: inline-flex;
  align-items: center;
  width: fit-content;
  padding: 4px 10px;
  border-radius: 999px;
  background: var(--color-primary-soft);
  color: var(--color-primary-hover);
  font-size: 12px;
  font-weight: 700;
}

.ui-badge--neutral {
  background: var(--color-neutral-soft);
  color: var(--color-text);
}

.ui-badge--warning { background: var(--color-warning-soft); color: var(--color-warning); }
.ui-badge--danger { background: var(--color-danger-soft); color: var(--color-danger); }

.ui-badge--solid {
  background: var(--color-primary);
  color: var(--color-surface);
}
</style>
