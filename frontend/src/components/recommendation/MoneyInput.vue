<script setup>
import { computed, useAttrs } from 'vue'

defineOptions({ inheritAttrs: false })
// 숫자만 받는 입력. 천 단위 쉼표를 보여 주고 값은 숫자(비우면 null)로 올린다.
const props = defineProps({
  modelValue: Number,
  suffix: { type: String, default: '원' },
  placeholder: String,
  controlAttrs: Object,
  invalid: Boolean,
})
const emit = defineEmits(['update:modelValue'])
const attrs = useAttrs()

const inputAttrs = () => {
  const { class: _c, style: _s, ...own } = attrs
  const { class: _cc, ...control } = props.controlAttrs ?? {}
  return { ...control, ...own }
}
const display = computed(() => (props.modelValue == null ? '' : props.modelValue.toLocaleString('ko-KR')))

function onInput(event) {
  const digits = event.target.value.replace(/\D/g, '')
  const value = digits === '' ? null : Number(digits)
  event.target.value = value == null ? '' : value.toLocaleString('ko-KR')
  emit('update:modelValue', value)
}
</script>

<template>
  <div class="money" :class="[{ 'is-invalid': invalid }, attrs.class]" :style="attrs.style">
    <input
      v-bind="inputAttrs()"
      class="money__input"
      type="text"
      inputmode="numeric"
      autocomplete="off"
      :value="display"
      :placeholder="placeholder"
      :aria-invalid="invalid ? 'true' : undefined"
      @input="onInput"
    >
    <span class="money__suffix" aria-hidden="true">{{ suffix }}</span>
  </div>
</template>

<style scoped>
.money {
  display: flex;
  align-items: center;
  min-height: 46px;
  min-width: 0;
  padding-inline: 14px;
  border: 1px solid var(--color-control-border);
  border-radius: var(--radius-control);
  background: var(--color-surface);
  transition: border-color 0.15s, box-shadow 0.15s;
}
.money:hover { border-color: #c4cac4; }
.money:focus-within { border-color: var(--color-primary); box-shadow: 0 0 0 3px rgb(42 130 100 / 0.2); }
.money.is-invalid { border-color: var(--color-danger); }
.money__input {
  flex: 1;
  min-width: 0;
  padding: 10px 0;
  border: 0;
  background: transparent;
  color: var(--color-text);
  font: inherit;
  text-align: right;
}
.money__input:focus-visible { outline: none; }
.money__input::placeholder { color: var(--color-muted); }
.money__suffix { margin-left: 4px; color: var(--color-muted); }
</style>
