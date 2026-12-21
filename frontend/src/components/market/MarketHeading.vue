<script setup>
// 화면 제목과 구역 제목. 형광펜을 칠한 제목 아래에 손글씨 설명을 두고, 오른쪽에 버튼 같은 것을 놓을 수 있다.
defineProps({
  title: { type: String, required: true },
  note: String,
  level: { type: String, default: 'h2' },   // 화면 제목은 'h1', 구역 제목은 'h2'
  id: String,
})
</script>

<template>
  <header class="market-heading" :class="`market-heading--${level}`">
    <div>
      <component :is="level" :id="id" class="market-heading__title"><span class="market-heading__mark">{{ title }}</span></component>
      <p v-if="note || $slots.note" class="market-heading__note"><slot name="note">{{ note }}</slot></p>
    </div>
    <div v-if="$slots.default" class="market-heading__actions"><slot /></div>
  </header>
</template>

<style scoped>
.market-heading { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 10px 16px; margin-bottom: 22px; }
.market-heading__title { margin: 0; font-family: var(--font-display); font-weight: 400; letter-spacing: -0.01em; color: var(--ink); }
.market-heading--h2 .market-heading__title { font-size: clamp(28px, 3.4vw, 38px); }
.market-heading--h1 .market-heading__title { font-size: clamp(36px, 5vw, 56px); line-height: 1.12; }
/* 형광펜을 칠한 듯한 밑줄 */
.market-heading__mark { background: linear-gradient(transparent 62%, rgb(244 184 59 / 0.75) 62% 92%, transparent 92%); padding-inline: 0.1em; }
.market-heading__note { margin: 6px 0 0; color: var(--ink-soft); font-family: var(--font-note); font-size: 22px; font-weight: 700; letter-spacing: -0.03em; }
.market-heading--h1 { margin-bottom: 28px; }
.market-heading--h1 .market-heading__note { font-size: 24px; }
</style>
