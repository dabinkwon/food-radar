<script setup>
import { computed } from 'vue'

const props = defineProps({
  name: { type: String, required: true },
  size: { type: String, default: 'default' },
})

const initial = computed(() => [...props.name.trim()][0] ?? '?')
</script>

<template>
  <span class="ui-avatar" :class="`ui-avatar--${size}`" aria-hidden="true">{{ initial }}</span>
</template>

<style scoped>
.ui-avatar {
  display: inline-grid;
  flex: none;
  width: 40px;
  height: 40px;
  place-items: center;
  border-radius: 50%;
  background: #dfeae5;
  color: var(--color-primary-hover);
  font-weight: 800;
}
.ui-avatar--small { width: 28px; height: 28px; font-size: 13px; }
.ui-avatar--large { width: 64px; height: 64px; font-size: 26px; }
</style>
