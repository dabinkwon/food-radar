<script setup>
import UiTable from '../ui/UiTable.vue'

// 장부처럼 보이는 표. <thead>, <tbody>를 슬롯으로 넣는다. 숫자 열에는 class="num"을 붙인다.
defineProps({ caption: String })
</script>

<template>
  <div class="ledger">
    <UiTable :caption="caption"><slot /></UiTable>
  </div>
</template>

<style scoped>
.ledger :deep(.ui-table) {
  border: 2px solid var(--ink);
  border-radius: 6px;
  background: var(--tag);
  box-shadow: 6px 6px 0 rgb(42 31 23 / 0.18);
}
.ledger :deep(.ui-table thead th) {
  padding-block: 14px;
  border-bottom: 2px solid var(--ink);
  color: var(--ink-soft);
  font-family: var(--font-note);
  font-size: 21px;
  font-weight: 700;
  letter-spacing: -0.03em;
}
.ledger :deep(.ui-table tbody tr + tr > *) { border-top: 2px dotted rgb(42 31 23 / 0.28); }
.ledger :deep(.ui-table tbody tr:hover) { background: #fff4d6; }
.ledger :deep(.ui-table tbody th) { font-family: var(--font-display); font-size: 19px; font-weight: 400; }
.ledger :deep(.ui-table td) { font-size: 16px; }
@media (max-width: 640px) {
  .ledger :deep(.ui-table th), .ledger :deep(.ui-table td) { padding: 12px 10px; }
}
</style>
