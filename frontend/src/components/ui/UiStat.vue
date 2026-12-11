<script setup>
import UiIcon from './UiIcon.vue'

defineProps({
  label: { type: String, required: true },
  value: { type: String, required: true },
  note: String,
  icon: String,
  tone: { type: String, default: 'default' },
})
</script>

<template>
  <div class="ui-stat" :class="`ui-stat--${tone}`">
    <div class="ui-stat__head">
      <p class="ui-stat__label">{{ label }}</p>
      <span v-if="icon" class="ui-stat__icon"><UiIcon :name="icon" /></span>
    </div>
    <p class="ui-stat__value">{{ value }}</p>
    <p v-if="note" class="ui-stat__note"><slot name="note">{{ note }}</slot></p>
  </div>
</template>

<style scoped>
.ui-stat {
  position: relative;
  display: flex;
  flex-direction: column;
  min-width: 0;
  gap: 2px;
  padding: 22px 24px;
  overflow: hidden;
  border: 1px solid var(--color-border);
  border-radius: 16px;
  background: var(--color-surface);
  box-shadow: 0 1px 2px rgb(25 28 27 / 0.04), 0 8px 24px -12px rgb(25 28 27 / 0.12);
}
.ui-stat p { margin: 0; }
.ui-stat__head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.ui-stat__label { font-size: 14px; font-weight: 600; color: var(--color-muted); }
.ui-stat__icon {
  display: grid;
  flex: none;
  width: 36px;
  height: 36px;
  place-items: center;
  border-radius: 10px;
  background: var(--color-primary-soft);
  color: var(--color-primary);
  font-size: 17px;
}
.ui-stat__value { margin-top: 14px; font-size: clamp(28px, 3vw, 36px); font-weight: 800; letter-spacing: -0.035em; line-height: 1.1; }
.ui-stat__note { margin-top: 13px; font-size: 14px; color: var(--color-muted); padding-top: 2px; }

.ui-stat--primary {
  border-color: transparent;
  background: linear-gradient(135deg, #34906f 0%, #2a8264 55%, #237257 100%);
  color: #fff;
  box-shadow: 0 12px 28px -12px rgb(42 130 100 / 0.55);
}
.ui-stat--primary::after {
  content: "";
  position: absolute;
  right: -48px;
  bottom: -64px;
  width: 180px;
  height: 180px;
  border-radius: 50%;
  background: rgb(255 255 255 / 0.1);
  pointer-events: none;
}
.ui-stat--primary .ui-stat__label, .ui-stat--primary .ui-stat__note { color: rgb(255 255 255 / 0.9); }
.ui-stat--primary .ui-stat__icon { background: rgb(255 255 255 / 0.2); color: #fff; }
</style>
