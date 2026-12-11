<script setup>
import { computed } from 'vue'
import UiIcon from './UiIcon.vue'

const props = defineProps({
  page: { type: Number, required: true },
  pageCount: { type: Number, required: true },
})
const emit = defineEmits(['update:page'])

const pages = computed(() => Array.from({ length: props.pageCount }, (_, i) => i + 1))
function go(page) {
  if (page >= 1 && page <= props.pageCount && page !== props.page) emit('update:page', page)
}
</script>

<template>
  <nav v-if="pageCount > 1" aria-label="페이지 이동" class="ui-pagination">
    <button type="button" aria-label="이전 페이지" :disabled="page === 1" @click="go(page - 1)">
      <UiIcon name="chevron-left" />
    </button>
    <button
      v-for="p in pages"
      :key="p"
      type="button"
      :aria-current="p === page ? 'page' : undefined"
      @click="go(p)"
    >{{ p }}</button>
    <button type="button" aria-label="다음 페이지" :disabled="page === pageCount" @click="go(page + 1)">
      <UiIcon name="chevron-right" />
    </button>
  </nav>
</template>

<style scoped>
.ui-pagination { display: flex; justify-content: center; gap: 4px; margin-top: 24px; }
button {
  min-width: 36px;
  min-height: 36px;
  padding: 0 8px;
  border: 1px solid var(--color-border);
  border-radius: 8px;
  background: var(--color-surface);
  color: var(--color-text);
  font: inherit;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}
button:hover:not(:disabled):not([aria-current]) { background: var(--color-primary-soft); }
button[aria-current] { border-color: var(--color-primary); background: var(--color-primary); color: #fff; }
button:disabled { opacity: 0.4; cursor: not-allowed; }
</style>
