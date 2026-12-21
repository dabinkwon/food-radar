<script setup>
import { computed } from 'vue'
import UiIcon from './UiIcon.vue'

// 시세 등락률. 색만으로 구분하지 않도록 화살표와 부호를 같이 보여 준다.
const props = defineProps({ percent: { type: Number, required: true }, digits: { type: Number, default: 1 } })

const direction = computed(() => (props.percent > 0 ? 'up' : props.percent < 0 ? 'down' : 'flat'))
const text = computed(() => `${Math.abs(props.percent).toFixed(props.digits)}%`)
const label = computed(() => ({ up: '상승', down: '하락', flat: '변동 없음' })[direction.value])
</script>

<template>
  <span class="price-change" :class="`price-change--${direction}`">
    <UiIcon v-if="direction === 'up'" name="caret-up-fill" />
    <UiIcon v-else-if="direction === 'down'" name="caret-down-fill" />
    <span class="sr-only">{{ label }}</span>{{ text }}
  </span>
</template>

<style scoped>
.price-change { position: relative; display: inline-flex; align-items: center; gap: 2px; font-weight: 800; white-space: nowrap; }
.price-change--up { color: var(--color-price-up); }
.price-change--down { color: var(--color-price-down); }
.price-change--flat { color: var(--color-muted); }
</style>
