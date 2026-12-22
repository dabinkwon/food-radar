<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import StickerButton from '../market/StickerButton.vue'

// 되돌리기 어려운 동작을 한 번 더 확인하는 모달. 브라우저 기본 <dialog>를 써서
// 배경이 막히고, 키보드 포커스가 안에 갇히며, Esc로 닫힌다.
const props = defineProps({
  open: Boolean,
  title: { type: String, required: true },
  description: String,
  confirmLabel: { type: String, default: '확인' },
  cancelLabel: { type: String, default: '취소' },
  busy: Boolean,
})
const emit = defineEmits(['confirm', 'cancel'])

const dialog = ref(null)

watch(() => props.open, async (open) => {
  const el = dialog.value
  if (!el) return
  if (open && !el.open) {
    el.showModal()
    await nextTick()
    // 실수로 바로 확인되지 않도록 처음 포커스는 취소 쪽에 둔다.
    el.querySelector('[data-cancel] button')?.focus()
  } else if (!open && el.open) {
    el.close()
  }
}, { flush: 'post' })

onBeforeUnmount(() => { if (dialog.value?.open) dialog.value.close() })

function onCancel(event) {
  // Esc: 처리 중에는 닫지 않는다.
  event.preventDefault()
  if (!props.busy) emit('cancel')
}
function onBackdrop(event) {
  if (event.target === dialog.value && !props.busy) emit('cancel')
}
</script>

<template>
  <dialog ref="dialog" class="confirm-dialog" aria-labelledby="confirm-title" @cancel="onCancel" @click="onBackdrop">
    <div class="confirm-dialog__body">
      <h2 id="confirm-title">{{ title }}</h2>
      <p v-if="description">{{ description }}</p>
      <div class="confirm-dialog__actions">
        <span data-cancel class="confirm-dialog__focus">
          <StickerButton variant="ghost" :disabled="busy" @click="emit('cancel')">{{ cancelLabel }}</StickerButton>
        </span>
        <StickerButton variant="danger" class="confirm-dialog__danger" :disabled="busy" @click="emit('confirm')">{{ busy ? '처리하는 중…' : confirmLabel }}</StickerButton>
      </div>
    </div>
  </dialog>
</template>

<style scoped>
.confirm-dialog {
  width: min(420px, calc(100% - 32px));
  padding: 0;
  border: 0;
  border-radius: 24px;
  background: #fff;
  color: var(--calm-ink, #221e1a);
  box-shadow: 0 30px 70px -20px rgb(34 30 26 / 0.45);
}
.confirm-dialog::backdrop { background: rgb(34 30 26 / 0.42); backdrop-filter: blur(2px); }
.confirm-dialog[open] { animation: confirm-in 0.2s var(--ease-out, ease-out); }
.confirm-dialog[open]::backdrop { animation: confirm-fade 0.2s ease-out; }
.confirm-dialog__body { padding: 28px 28px 24px; }
h2 { margin: 0; font-size: 20px; font-weight: 700; letter-spacing: -0.03em; }
p { margin: 10px 0 0; color: var(--calm-soft, #6a625a); font-size: 15px; line-height: 1.6; }
.confirm-dialog__actions { display: flex; justify-content: flex-end; gap: 10px; margin-top: 24px; }
.confirm-dialog__focus { display: inline-flex; outline: none; }
/* 삭제 확인 버튼은 채워진 빨강으로 눈에 띄게 */
.confirm-dialog :deep(.sticker-btn.sticker-btn--danger.confirm-dialog__danger),
.confirm-dialog :deep(.sticker-btn.sticker-btn--danger.confirm-dialog__danger:hover:not(:disabled)) { background: #b72616; border-color: transparent; color: #fff; }
.confirm-dialog :deep(.sticker-btn.sticker-btn--danger.confirm-dialog__danger:hover:not(:disabled)) { background: #9e2012; }
@keyframes confirm-in { from { opacity: 0; transform: translateY(8px) scale(0.98); } to { opacity: 1; transform: none; } }
@keyframes confirm-fade { from { opacity: 0; } to { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { .confirm-dialog[open], .confirm-dialog[open]::backdrop { animation: none; } }
</style>
