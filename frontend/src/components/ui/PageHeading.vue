<script setup>
import UiBreadcrumb from './UiBreadcrumb.vue'

defineProps({
  title: { type: String, required: true },
  description: String,
  breadcrumbs: Array,
})
</script>

<template>
  <UiBreadcrumb v-if="breadcrumbs" :items="breadcrumbs" />
  <header class="page-heading">
    <div>
      <h1>{{ title }}</h1>
      <p v-if="description">{{ description }}</p>
    </div>
    <div v-if="$slots.default" class="page-heading__actions"><slot /></div>
  </header>
</template>

<style scoped>
.page-heading {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 28px;
}
.page-heading__actions { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }

h1 {
  margin: 0;
  font-size: clamp(28px, 4vw, 40px);
  font-weight: 800;
  line-height: 1.2;
  letter-spacing: -0.04em;
}

p {
  margin: 8px 0 0;
  color: var(--color-muted);
}
</style>
