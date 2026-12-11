<script setup>
import { useToastStore } from '../../stores/toast'
import UiIcon from '../ui/UiIcon.vue'

const toast = useToastStore()
const icons = { success: 'check-circle-fill', danger: 'exclamation-octagon-fill', info: 'info-circle-fill' }
</script>

<template>
  <div class="toaster" aria-live="polite">
    <TransitionGroup name="toast">
      <div v-for="item in toast.toasts" :key="item.id" class="toast" :class="`toast--${item.tone}`">
        <UiIcon :name="icons[item.tone]" />
        <p>{{ item.message }}</p>
        <button type="button" aria-label="알림 닫기" @click="toast.dismiss(item.id)"><UiIcon name="x-lg" /></button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toaster {
  position: fixed;
  right: var(--page-gutter);
  bottom: 24px;
  z-index: 50;
  display: grid;
  gap: 10px;
  width: min(360px, calc(100% - 2 * var(--page-gutter)));
}
.toast {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 14px 16px;
  border-radius: var(--radius-control);
  background: var(--color-text);
  color: var(--color-surface);
  box-shadow: var(--shadow-float);
  font-size: 14px;
}
.toast p { flex: 1; margin: 0; }
.toast .bi { margin-top: 2px; }
.toast--success .bi { color: #7fd3bf; }
.toast--danger .bi { color: #ff9d95; }
.toast button { padding: 2px; border: 0; background: none; color: inherit; opacity: 0.7; cursor: pointer; }
.toast button:hover { opacity: 1; }
.toast-enter-active, .toast-leave-active { transition: opacity 0.25s, transform 0.3s var(--ease-out); }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateY(12px); }
</style>
