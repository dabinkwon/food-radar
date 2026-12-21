<script setup>
// 아랫면이 톱니 모양인 영수증 쪽지. 숫자 하나를 크게 보여 주는 요약 카드로 쓴다.
// accent: 값을 빨간 매직 글씨와 물결 밑줄로 강조한다.
// 슬롯: value(값 자리를 직접 채움), 기본(값 아래 내용), aside(오른쪽 영역)
defineProps({
  label: { type: String, required: true },
  value: String,
  note: String,
  accent: Boolean,
})
</script>

<template>
  <div class="receipt-slip-wrap">
    <div class="receipt-slip" :class="{ 'receipt-slip--aside': $slots.aside }">
      <div class="receipt-slip__main">
        <p class="receipt-slip__label">{{ label }}</p>
        <p class="receipt-slip__value" :class="{ 'receipt-slip__value--accent': accent }"><slot name="value">{{ value }}</slot></p>
        <p v-if="note" class="receipt-slip__note">{{ note }}</p>
        <slot />
      </div>
      <div v-if="$slots.aside" class="receipt-slip__aside"><slot name="aside" /></div>
    </div>
  </div>
</template>

<style scoped>
/* 그림자는 마스크에 잘리므로 바깥 요소에 준다 */
.receipt-slip-wrap { min-width: 0; filter: drop-shadow(0 10px 8px rgb(42 31 23 / 0.2)); }
.receipt-slip {
  --zig: 12px;
  display: grid;
  gap: 18px 32px;
  min-height: 100%;
  padding: 24px 26px 38px;
  background: var(--tag);
  color: var(--ink);
  -webkit-mask:
    linear-gradient(#000 0 0) top / 100% calc(100% - var(--zig) + 1px) no-repeat,
    conic-gradient(from -45deg at bottom, #0000, #000 1deg 89deg, #0000 90deg) bottom / calc(2 * var(--zig)) var(--zig) repeat-x;
  mask:
    linear-gradient(#000 0 0) top / 100% calc(100% - var(--zig) + 1px) no-repeat,
    conic-gradient(from -45deg at bottom, #0000, #000 1deg 89deg, #0000 90deg) bottom / calc(2 * var(--zig)) var(--zig) repeat-x;
}
.receipt-slip--aside { grid-template-columns: minmax(0, 1fr) auto; align-items: center; padding: 28px 30px 40px; }
.receipt-slip__label { margin: 0; color: var(--ink-soft); font-family: var(--font-note); font-size: 22px; font-weight: 700; letter-spacing: -0.03em; }
.receipt-slip__value { margin: 8px 0 0; font-family: var(--font-display); font-size: clamp(30px, 3.4vw, 42px); line-height: 1.1; letter-spacing: -0.02em; overflow-wrap: anywhere; }
.receipt-slip__value--accent {
  display: inline-block;
  padding-bottom: 10px;
  color: var(--marker);
  font-size: clamp(38px, 4.4vw, 54px);
  background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 120 10' preserveAspectRatio='none'%3E%3Cpath d='M2 6 C16 1 30 9 46 5 S78 1 92 6 S112 8 118 4' fill='none' stroke='%23d7311f' stroke-width='3.2' stroke-linecap='round'/%3E%3C/svg%3E") left bottom / 100% 9px no-repeat;
}
.receipt-slip__note { margin: 8px 0 0; color: var(--ink-soft); font-size: 14px; }
@media (max-width: 640px) {
  .receipt-slip--aside { grid-template-columns: minmax(0, 1fr); padding: 24px 22px 36px; }
}
/* 쪽지가 두 장씩 놓이는 좁은 화면에서도 금액이 두 줄로 쪼개지지 않게 한다 */
@media (max-width: 480px) {
  .receipt-slip { padding: 20px 18px 34px; }
  .receipt-slip__value { font-size: 28px; }
  .receipt-slip__value--accent { font-size: 32px; }
}
</style>
