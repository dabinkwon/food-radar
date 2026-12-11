<script setup>
import { useRouter } from 'vue-router'
import PageHeading from '../components/ui/PageHeading.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiCard from '../components/ui/UiCard.vue'
import UiPriceChange from '../components/ui/UiPriceChange.vue'

const router = useRouter()

const prices = [
  { name: '양파', grade: '일반 · 상품', price: '2,400', change: 2.1 },
  { name: '대파', grade: '일반 · 상품', price: '3,600', change: -4.0 },
  { name: '감자', grade: '수미 · 상품', price: '3,000', change: 1.3 },
]
</script>

<template>
  <div>
  <UiCard tone="soft" class="hero">
    <PageHeading
      title="오늘 장볼 식자재를 비교해 보세요."
      description="시장별 도매가에 운송비까지 더해서 가장 적게 드는 곳을 찾아 드려요."
    >
      <UiButton v-if="router.hasRoute('recommendations')" :to="{ name: 'recommendations' }">구매 추천 시작</UiButton>
      <UiButton v-if="router.hasRoute('ingredients')" :to="{ name: 'ingredients' }" variant="outline">시세 먼저 보기</UiButton>
    </PageHeading>
  </UiCard>

  <section class="prices" aria-labelledby="prices-title">
    <h2 id="prices-title">오늘의 대표 시세</h2>
    <ul>
      <li v-for="item in prices" :key="item.name">
        <UiCard>
          <p class="prices__name">{{ item.name }} <span>{{ item.grade }}</span></p>
          <p class="prices__row">
            <strong>{{ item.price }}원<small>/kg</small></strong>
            <UiPriceChange :percent="item.change" />
          </p>
        </UiCard>
      </li>
    </ul>
  </section>
  </div>
</template>

<style scoped>
.hero { padding: clamp(28px, 6vw, 72px); }
.hero :deep(.page-heading) { margin: 0; }
.hero :deep(h1) { font-size: clamp(32px, 5vw, 56px); max-width: 11em; }
.hero :deep(.page-heading > div:first-child) { flex-basis: 100%; }
.hero :deep(.page-heading__actions) { margin-top: 12px; }
.prices { margin-top: 40px; }
.prices h2 { margin: 0 0 16px; font-size: 22px; letter-spacing: -0.02em; }
.prices ul { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; margin: 0; padding: 0; list-style: none; }
.prices p { margin: 0; }
.prices__name { font-weight: 800; }
.prices__name span { margin-left: 6px; color: var(--color-muted); font-size: 13px; font-weight: 400; }
.prices__row { display: flex; align-items: baseline; justify-content: space-between; margin-top: 20px; }
.prices strong { font-size: 28px; letter-spacing: -0.03em; }
.prices small { margin-left: 2px; color: var(--color-muted); font-size: 14px; font-weight: 400; }
</style>
