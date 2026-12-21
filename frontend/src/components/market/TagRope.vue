<script setup>
// 가격표 여러 장을 걸어 두는 줄. 안에 <PriceTag>를 넣는다. 좁은 화면에서는 한 줄에 한 장씩 세로로 늘어난다.
defineProps({ columns: { type: Number, default: 3 } })
</script>

<template>
  <div class="tag-rope" :style="{ '--columns': columns }"><slot /></div>
</template>

<style scoped>
.tag-rope { position: relative; display: grid; grid-template-columns: repeat(var(--columns), minmax(0, 1fr)); gap: 26px; padding-top: 40px; }
.tag-rope::before {
  content: "";
  position: absolute;
  top: 8px;
  left: -6px;
  right: -6px;
  height: 6px;
  border-radius: 3px;
  background: repeating-linear-gradient(135deg, #8a6a43 0 4px, #b6935f 4px 8px);
  box-shadow: 0 2px 3px rgb(42 31 23 / 0.25);
}
@media (max-width: 860px) {
  .tag-rope { grid-template-columns: minmax(0, 1fr); gap: 34px; max-width: 420px; margin-inline: auto; }
}
</style>
