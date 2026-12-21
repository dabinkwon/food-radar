<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

// 굵은 테두리와 단단한 그림자가 있는 스티커 버튼. to가 있으면 링크, 없으면 button으로 그려진다.
const props = defineProps({
  to: [String, Object],
  variant: { type: String, default: 'primary' },   // primary(빨강) | ghost(종이색) | danger(삭제 같은 되돌리기 어려운 동작)
  size: { type: String, default: 'md' },           // md | sm
  type: { type: String, default: 'button' },
  block: Boolean,
  disabled: Boolean,
})
const classes = computed(() => ['sticker-btn', `sticker-btn--${props.variant}`, `sticker-btn--${props.size}`, { 'sticker-btn--block': props.block }])
</script>

<template>
  <RouterLink v-if="to && !disabled" :to="to" :class="classes"><slot /></RouterLink>
  <button v-else :type="type" :class="classes" :disabled="disabled"><slot /></button>
</template>

<style scoped>
.sticker-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  min-height: 54px;
  padding: 12px 26px;
  border: 2.5px solid var(--ink);
  border-radius: 14px;
  font-family: var(--font-display);
  font-size: 20px;
  line-height: 1;
  text-decoration: none;
  cursor: pointer;
  transition: transform 0.12s, box-shadow 0.12s;
}
.sticker-btn--primary { background: var(--marker); color: #fff; box-shadow: 4px 4px 0 var(--ink); }
.sticker-btn--ghost { background: var(--tag); color: var(--ink); box-shadow: 4px 4px 0 rgb(42 31 23 / 0.25); }
.sticker-btn--danger { background: var(--tag); border-color: var(--marker-ink); color: var(--marker-ink); box-shadow: 4px 4px 0 rgb(183 38 22 / 0.3); }
.sticker-btn:hover:not(:disabled) { transform: translate(-2px, -2px); }
.sticker-btn--primary:hover:not(:disabled) { box-shadow: 6px 6px 0 var(--ink); }
.sticker-btn--ghost:hover:not(:disabled) { box-shadow: 6px 6px 0 rgb(42 31 23 / 0.25); }
.sticker-btn--danger:hover:not(:disabled) { box-shadow: 6px 6px 0 rgb(183 38 22 / 0.3); }
.sticker-btn:active:not(:disabled) { transform: translate(3px, 3px); box-shadow: 1px 1px 0 var(--ink); }
.sticker-btn:focus-visible { outline: 3px solid var(--leaf); outline-offset: 4px; }
.sticker-btn:disabled { opacity: 0.45; cursor: not-allowed; box-shadow: none; }
/* 비활성인 빨간 버튼이 바랜 분홍으로 보이지 않게 종이색 점선으로 */
.sticker-btn--primary:disabled { border-style: dashed; background: var(--paper-deep); color: var(--ink-soft); opacity: 0.8; }
.sticker-btn--sm { min-height: 40px; padding: 8px 16px; border-width: 2px; border-radius: 10px; font-size: 16px; box-shadow: 3px 3px 0 rgb(42 31 23 / 0.25); }
.sticker-btn--sm.sticker-btn--primary { box-shadow: 3px 3px 0 var(--ink); }
.sticker-btn--sm.sticker-btn--danger { box-shadow: 3px 3px 0 rgb(183 38 22 / 0.3); }
.sticker-btn--block { display: flex; width: 100%; }
@media (max-width: 520px) { .sticker-btn:not(.sticker-btn--sm) { min-height: 52px; } }
</style>
