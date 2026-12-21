<script setup>
import PageHeading from '../ui/PageHeading.vue'
import UiCard from '../ui/UiCard.vue'

defineProps({
  title: { type: String, required: true },
  description: String,
})
defineEmits(['submit'])
</script>

<template>
  <UiCard :padded="false" class="account-card">
    <div class="account-card__visual">
      <img class="account-card__photo" src="../../assets/account-produce.jpg" alt="" width="539" height="666">
    </div>
    <div class="account-card__content">
      <PageHeading :title="title" :description="description" />
      <form class="account-form" @submit.prevent="$emit('submit')">
        <slot />
      </form>
      <div v-if="$slots.footer" class="account-card__footer">
        <slot name="footer" />
      </div>
    </div>
  </UiCard>
</template>

<style scoped>
.account-card { max-width: 1080px; margin: 0 auto; display: grid; grid-template-columns: 1fr 1fr; overflow: hidden; }
.account-card__visual { position: relative; min-height: 0; }
.account-card__photo { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.account-card__content { min-width: 0; padding: clamp(24px, 4vw, 52px); align-self: center; }
.account-card__content :deep(.page-heading) { margin-bottom: 24px; }
.account-card__content :deep(h1) { font-size: clamp(28px, 3.3vw, 40px); }
.account-form { display: grid; gap: 16px; }
.account-form :deep(.ui-button--block) { min-height: 50px; }
.account-card__footer { margin-top: 22px; font-size: 14px; color: var(--color-muted); }
.account-card__footer :deep(a) { font-weight: 700; }
@media (max-width: 760px) {
  .account-card { grid-template-columns: 1fr; max-width: 520px; }
  .account-card__visual { height: 150px; }
  .account-card__photo { object-position: center 52%; }
}
</style>
