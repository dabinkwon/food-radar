<script setup>
import { RouterLink } from 'vue-router'

// items: [{ label, to? }] — 마지막 항목은 현재 페이지로 취급한다.
defineProps({ items: { type: Array, required: true } })
</script>

<template>
  <nav aria-label="현재 위치" class="ui-breadcrumb">
    <ol>
      <li v-for="(item, index) in items" :key="item.label">
        <RouterLink v-if="item.to && index < items.length - 1" :to="item.to">{{ item.label }}</RouterLink>
        <span v-else aria-current="page">{{ item.label }}</span>
      </li>
    </ol>
  </nav>
</template>

<style scoped>
.ui-breadcrumb { margin-bottom: 14px; font-size: 14px; }
ol { display: flex; flex-wrap: wrap; gap: 6px; margin: 0; padding: 0; list-style: none; }
li + li::before { content: "›"; margin-right: 6px; color: var(--color-muted); }
a { font-weight: 600; text-decoration: none; }
a:hover { text-decoration: underline; }
span { color: var(--color-muted); }
</style>
