<script setup>
import { computed, useId } from 'vue'

const props = defineProps({
  label: { type: String, required: true },
  optional: Boolean,
  hint: String,
  error: String,
})

const id = useId()
const descriptionId = `${id}-description`
const controlAttrs = computed(() => ({
  id,
  'aria-describedby': props.error || props.hint ? descriptionId : undefined,
  'aria-invalid': props.error ? 'true' : undefined,
  class: 'ui-control',
}))
</script>

<template>
  <div class="ui-field">
    <label :for="id">{{ label }} <span v-if="optional">(선택)</span></label>
    <slot :control-attrs="controlAttrs" />
    <p v-if="error || hint" :id="descriptionId" :class="{ 'ui-field__error': error }">
      {{ error || hint }}
    </p>
  </div>
</template>

<style scoped>
.ui-field {
  display: grid;
  gap: 6px;
  min-width: 0;
  font-size: 14px;
}

.ui-field label { font-weight: 700; }
.ui-field span, .ui-field p { color: var(--color-muted); font-weight: 400; }
.ui-field p { margin: 0; font-size: 13px; }
.ui-field .ui-field__error { color: var(--color-danger); }
</style>
