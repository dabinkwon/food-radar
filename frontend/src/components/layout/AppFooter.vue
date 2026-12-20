<template>
  <footer class="app-footer">
    <div class="page-container app-footer__inner">
      <p class="app-footer__brand">FOOD RADAR</p>
      <p class="app-footer__credit">제작: 권다빈, 김석환</p>
      <p>시장별 소매 시세와 운송비를 비교해 식자재 구매비를 줄이도록 돕는 서비스</p>
      <p class="app-footer__note">시세는 공공 소매 가격 조사 자료를 기준으로 하며 실제 거래가와 다를 수 있어요.</p>
    </div>
  </footer>
</template>

<style scoped>
.app-footer { margin-top: auto; border-top: 1px solid var(--color-border); }
.app-footer__inner { padding-block: 28px; font-size: 14px; color: var(--color-muted); }
.app-footer p { margin: 4px 0 0; }
.app-footer__brand { margin: 0; color: var(--color-text); font-weight: 800; }
.app-footer__credit { margin-top: 12px; color: var(--color-text); font-weight: 600; }
.app-footer__note { font-size: 13px; }
</style>
