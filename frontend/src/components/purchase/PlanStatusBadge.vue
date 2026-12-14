<script setup>
import UiBadge from '../ui/UiBadge.vue'

// 구매 계획 상태(planned | completed)를 배지로 보여 준다.
defineProps({ status: { type: String, required: true } })
</script>

<template>
  <UiBadge :tone="status === 'completed' ? 'soft' : 'neutral'">{{ status === 'completed' ? '완료' : '저장' }}</UiBadge>
</template>
