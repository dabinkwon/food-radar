import { ref } from 'vue'
import { defineStore } from 'pinia'

let nextId = 1

export const useToastStore = defineStore('toast', () => {
  const toasts = ref([])

  function dismiss(id) {
    toasts.value = toasts.value.filter((toast) => toast.id !== id)
  }

  function push(message, tone = 'info', duration = 4000) {
    const id = nextId++
    toasts.value.push({ id, message, tone })
    if (duration > 0) setTimeout(() => dismiss(id), duration)
    return id
  }

  return {
    toasts,
    dismiss,
    push,
    success: (message) => push(message, 'success'),
    error: (message) => push(message, 'danger', 6000),
    info: (message) => push(message, 'info'),
  }
})
