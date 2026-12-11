<script setup>
import { RouterLink } from 'vue-router'

defineProps({
  to: [String, Object],
  type: { type: String, default: 'button' },
  variant: { type: String, default: 'primary' },
  size: { type: String, default: 'default' },
  loading: Boolean,
  block: Boolean,
})
</script>

<template>
  <component
    :is="to ? RouterLink : 'button'"
    :to="to"
    :type="to ? undefined : type"
    class="ui-button"
    :class="[`ui-button--${variant}`, `ui-button--${size}`, { 'ui-button--block': block }]"
    :disabled="!to && loading ? true : undefined"
    :aria-busy="loading ? 'true' : undefined"
  >
    <span v-if="loading" class="ui-button__spinner" aria-hidden="true" />
    <slot />
  </component>
</template>

<style scoped>
.ui-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 40px;
  padding: 0 16px;
  border: 1px solid var(--color-primary);
  border-radius: 8px;
  background: var(--color-primary);
  color: #fff;
  font: inherit;
  font-size: 15px;
  font-weight: 600;
  line-height: 1;
  text-decoration: none;
  white-space: nowrap;
  cursor: pointer;
  transition: background 0.12s, border-color 0.12s, color 0.12s;
}
.ui-button--small { min-height: 32px; padding-inline: 12px; font-size: 14px; }
.ui-button--block { width: 100%; min-height: 44px; }

.ui-button--primary:hover:not(:disabled) { border-color: var(--color-primary-hover); background: var(--color-primary-hover); }

.ui-button--outline {
  border-color: var(--color-control-border);
  background: var(--color-surface);
  color: var(--color-text);
}
.ui-button--outline:hover:not(:disabled) {
  border-color: #b9c0b9;
  background: var(--color-neutral-soft);
}

.ui-button--ghost { border-color: transparent; background: transparent; color: var(--color-text); }
.ui-button--ghost:hover:not(:disabled) { background: var(--color-neutral-soft); }

.ui-button--danger { border-color: var(--color-control-border); background: var(--color-surface); color: var(--color-danger); }
.ui-button--danger:hover:not(:disabled) { border-color: #e0aaa5; background: var(--color-danger-soft); }

.ui-button:disabled { border-color: var(--color-border); background: var(--color-neutral-soft); color: #8b908c; cursor: not-allowed; }
.ui-button__spinner { width: 14px; height: 14px; border: 2px solid currentColor; border-right-color: transparent; border-radius: 50%; animation: spin 0.7s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
</style>
