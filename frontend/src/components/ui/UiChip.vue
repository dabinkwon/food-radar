<script setup>
// 필터/태그 선택용 알약 버튼. v-model로 선택 값을 받고, 값이 같으면 선택된 상태다.
defineProps({
  modelValue: null,
  value: null,
  count: Number,
})
defineEmits(['update:modelValue'])
</script>

<template>
  <button
    type="button"
    class="ui-chip"
    :aria-pressed="modelValue === value"
    @click="$emit('update:modelValue', value)"
  >
    <slot />
    <span v-if="count !== undefined" class="ui-chip__count">{{ count }}</span>
  </button>
</template>

<style scoped>
.ui-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 34px;
  padding: 0 14px;
  border: 1px solid var(--color-control-border);
  border-radius: 999px;
  background: var(--color-surface);
  color: var(--color-text);
  font: inherit;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s, border-color 0.15s, color 0.15s;
}
.ui-chip:hover { background: var(--color-primary-soft); }
.ui-chip[aria-pressed="true"] {
  border-color: var(--color-primary);
  background: var(--color-primary-soft);
  color: var(--color-primary-hover);
}
.ui-chip__count { font-weight: 600; opacity: 0.75; }
</style>
