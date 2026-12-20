<script setup>
import { useRouter } from 'vue-router'
import RepresentativePrices from '../components/home/RepresentativePrices.vue'
import PurchaseOverview from '../components/home/PurchaseOverview.vue'
import PageHeading from '../components/ui/PageHeading.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiCard from '../components/ui/UiCard.vue'

const router = useRouter()
</script>

<template>
  <div>
    <UiCard tone="soft" class="hero">
      <PageHeading
        title="오늘 장볼 식자재를 비교해 보세요."
        description="시장별 소매 시세에 운송비까지 더해서 가장 적게 드는 곳을 찾아 드려요."
      >
        <UiButton v-if="router.hasRoute('recommendations')" :to="{ name: 'recommendations' }">구매 추천 시작</UiButton>
        <UiButton v-if="router.hasRoute('ingredients')" :to="{ name: 'ingredients' }" variant="outline">시세 먼저 보기</UiButton>
      </PageHeading>
    </UiCard>

    <RepresentativePrices />
    <PurchaseOverview />
  </div>
</template>

<style scoped>
.hero { padding: clamp(28px, 6vw, 72px); }
.hero :deep(.page-heading) { margin: 0; }
.hero :deep(h1) { font-size: clamp(32px, 5vw, 56px); max-width: 11em; }
.hero :deep(.page-heading > div:first-child) { flex-basis: 100%; }
.hero :deep(.page-heading__actions) { margin-top: 12px; }
</style>
