<script setup>
// Bootstrap Icons 이름(bi-*)에서 "bi-"를 뺀 이름을 받는다.
defineProps({
  name: { type: String, required: true },
  label: String,
})
</script>

<template>
  <i
    class="bi"
    :class="`bi-${name}`"
    :role="label ? 'img' : undefined"
    :aria-label="label"
    :aria-hidden="label ? undefined : 'true'"
  />
</template>
