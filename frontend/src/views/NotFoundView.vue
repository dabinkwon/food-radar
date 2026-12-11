<script setup>
import UiButton from '../components/ui/UiButton.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
</script>

<template>
  <UiEmptyState
    icon="compass"
    title="찾으시는 페이지가 없어요"
    description="주소가 바뀌었거나 삭제된 페이지일 수 있어요. 홈에서 다시 시작해 보세요."
  >
    <UiButton :to="{ name: 'home' }">홈으로 가기</UiButton>
  </UiEmptyState>
</template>
