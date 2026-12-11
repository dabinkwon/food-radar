<script setup>
// 표를 카드 안에 넣고 좁은 화면에서 가로 스크롤되게 한다. <table> 안쪽은 슬롯으로 채운다.
// 숫자 열에는 class="num"을 붙이면 오른쪽 정렬된다.
defineProps({ caption: String })
</script>

<template>
  <div class="ui-table" tabindex="0" role="region" :aria-label="caption">
    <table>
      <caption v-if="caption" class="sr-only">{{ caption }}</caption>
      <slot />
    </table>
  </div>
</template>

<style scoped>
.ui-table { overflow-x: auto; border: 1px solid var(--color-border); border-radius: var(--radius-card); background: var(--color-surface); }
table { width: 100%; border-collapse: collapse; }
.ui-table :deep(th), .ui-table :deep(td) { padding: 16px 20px; text-align: left; white-space: nowrap; }
.ui-table :deep(thead th) { padding-block: 14px; border-bottom: 1px solid var(--color-border); color: var(--color-muted); font-size: 13px; font-weight: 600; }
.ui-table :deep(tbody tr + tr > *) { border-top: 1px solid var(--color-border); }
.ui-table :deep(tbody tr:hover) { background: #f8f9f6; }
.ui-table :deep(.num) { text-align: right; }
</style>
