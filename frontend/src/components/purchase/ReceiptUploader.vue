<script setup>
import { ref } from 'vue'
import UiAlert from '../ui/UiAlert.vue'
import UiIcon from '../ui/UiIcon.vue'
import { won } from '../../utils/format'

// 영수증 올리기 영역. 상태(receipt)는 부모가 관리하고, 여기서는 보여 주기만 한다.
defineProps({
  receipt: { type: Object, required: true },
  readTotal: { type: Number, default: 0 },
  mismatch: Boolean,
  warnings: { type: Array, default: () => [] },
})
const emit = defineEmits(['file'])

const input = ref(null)
function onChange(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (file) emit('file', file)
}
</script>

<template>
  <div>
    <input ref="input" class="sr-only" type="file" accept="image/jpeg,image/png" tabindex="-1" aria-hidden="true" @change="onChange">

    <button v-if="receipt.state === 'idle' || receipt.state === 'failed'" type="button" class="drop" @click="input.click()">
      <UiIcon name="camera" />
      <strong>영수증 사진 올리기</strong>
      <small>JPG·PNG, 5MB 이하 · 올리면 구매일과 총액을 읽어 드려요(선택)</small>
      <small class="tip">영수증을 평평하게 펴고 밝은 곳에서, 글씨가 또렷하게 보이도록 찍어 주세요.</small>
    </button>
    <div v-else class="receipt">
      <img :src="receipt.preview" alt="올린 영수증 미리보기">
      <div>
        <strong>{{ receipt.name }}</strong>
        <p v-if="receipt.state === 'reading'" role="status"><span class="spinner" aria-hidden="true" />AI가 영수증을 읽는 중이에요</p>
        <p v-else role="status"><UiIcon name="check-lg" />AI가 영수증을 읽었어요</p>
        <button type="button" class="link" :disabled="receipt.state === 'reading'" @click="input.click()">다른 사진 올리기</button>
      </div>
    </div>

    <UiAlert v-if="receipt.state === 'failed'" tone="danger" class="gap">{{ receipt.error }}</UiAlert>
    <UiAlert v-else-if="receipt.state === 'read'" tone="warning" class="gap">AI가 읽은 값이에요. 영수증과 다르면 직접 고쳐 주세요.</UiAlert>

    <UiAlert v-for="message in warnings" :key="message" tone="warning" class="gap">{{ message }}</UiAlert>

    <details v-if="receipt.state === 'read'" class="read" open>
      <summary>AI가 읽은 내역 <span>{{ receipt.storeName }} · {{ receipt.items.length }}줄</span></summary>
      <ul>
        <li v-for="line in receipt.items" :key="line.name"><span>{{ line.name }}</span><strong>{{ won(line.amount) }}</strong></li>
        <li class="read__sum"><span>합계</span><strong>{{ won(readTotal) }}</strong></li>
      </ul>
      <p v-if="mismatch" class="read__warn" role="status">입력한 총지출이 읽은 합계와 달라요. 영수증과 맞는지 확인해 주세요.</p>
    </details>
  </div>
</template>

<style scoped>
.drop {
  display: grid; justify-items: center; gap: 4px; width: 100%; padding: 20px 16px; border: 2px dashed var(--ink-soft, #b6c9bf); border-radius: 10px;
  background: transparent; color: var(--ink, var(--color-text)); font: inherit; text-align: center; cursor: pointer; transition: background 0.15s, border-color 0.15s;
}
.drop:hover { border-color: var(--ink, var(--color-primary)); background: #fff4d6; }
.drop:focus-visible { outline: 3px solid var(--leaf, var(--color-primary)); outline-offset: 3px; }
.drop .bi { color: var(--marker, var(--color-primary)); font-size: 24px; }
.drop strong { font-family: var(--font-display, inherit); font-size: 20px; font-weight: 400; }
.drop small { color: var(--ink-soft, var(--color-muted)); font-size: 12px; text-wrap: balance; }
.drop .tip { color: var(--marker-ink, var(--color-primary-hover)); font-weight: 700; }
.receipt { display: flex; align-items: center; gap: 14px; padding: 12px; border: 2px dashed var(--ink-soft, #b6c9bf); border-radius: 10px; background: #fffaf0; }
.receipt img { flex: none; width: 64px; height: 80px; border: 2px solid var(--ink, transparent); border-radius: 4px; object-fit: cover; background: #fff; transform: rotate(-2deg); }
.receipt strong { display: block; overflow-wrap: anywhere; }
.receipt p { display: flex; align-items: center; gap: 6px; margin: 4px 0; color: var(--leaf, var(--color-primary-hover)); font-size: 13px; font-weight: 700; }
.link { padding: 0; border: 0; background: none; color: var(--marker-ink, var(--color-primary-hover)); font: inherit; font-size: 13px; font-weight: 700; text-decoration: underline; text-underline-offset: 3px; cursor: pointer; }
.link:disabled { color: var(--ink-soft, var(--color-muted)); cursor: default; }
.spinner { width: 12px; height: 12px; border: 2px solid currentColor; border-right-color: transparent; border-radius: 50%; animation: spin 0.7s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
.gap { margin-top: 12px; }
.read { margin-top: 12px; border: 2px dashed var(--ink-soft, var(--color-border)); border-radius: 8px; background: #fffaf0; font-size: 13px; }
.read summary { display: flex; justify-content: space-between; gap: 8px; padding: 10px 14px; font-weight: 700; cursor: pointer; }
.read summary span { color: var(--ink-soft, var(--color-muted)); font-weight: 400; }
.read ul { margin: 0; padding: 0 14px 10px; list-style: none; }
.read li { display: flex; justify-content: space-between; gap: 8px; padding-block: 6px; }
.read__sum { margin-top: 4px; border-top: 2px dotted rgb(42 31 23 / 0.28); }
.read__warn { margin: 0; padding: 0 14px 12px; color: var(--marker-ink, var(--color-warning)); font-weight: 700; }
</style>
