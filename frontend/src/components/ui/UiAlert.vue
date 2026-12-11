<script setup>
import UiIcon from './UiIcon.vue'

const props = defineProps({ tone: { type: String, default: 'info' } })
const icons = { info: 'info-circle', warning: 'exclamation-triangle', danger: 'exclamation-octagon', success: 'check-circle' }
</script>

<template>
  <div class="ui-alert" :class="`ui-alert--${tone}`" :role="tone === 'danger' ? 'alert' : 'status'">
    <UiIcon :name="icons[props.tone]" />
    <div><slot /></div>
  </div>
</template>

<style scoped>
.ui-alert {
  display: flex;
  gap: 10px;
  padding: 12px 14px;
  border-radius: var(--radius-control);
  background: var(--color-primary-soft);
  color: var(--color-primary-hover);
  font-size: 14px;
}
.ui-alert .bi { margin-top: 3px; }
.ui-alert--warning { background: var(--color-warning-soft); color: var(--color-warning); }
.ui-alert--danger { background: var(--color-danger-soft); color: var(--color-danger); }
</style>
