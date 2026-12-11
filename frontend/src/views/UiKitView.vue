<script setup>
import { ref } from 'vue'
import PageHeading from '../components/ui/PageHeading.vue'
import UiAlert from '../components/ui/UiAlert.vue'
import UiAvatar from '../components/ui/UiAvatar.vue'
import UiBadge from '../components/ui/UiBadge.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiCard from '../components/ui/UiCard.vue'
import UiChip from '../components/ui/UiChip.vue'
import UiEmptyState from '../components/ui/UiEmptyState.vue'
import UiField from '../components/ui/UiField.vue'
import UiPagination from '../components/ui/UiPagination.vue'
import UiPriceChange from '../components/ui/UiPriceChange.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'
import UiStat from '../components/ui/UiStat.vue'
import UiTable from '../components/ui/UiTable.vue'
import { useToastStore } from '../stores/toast'

const toast = useToastStore()
const market = ref('all')
const page = ref(1)
const loading = ref(false)
function fakeSave() {
  loading.value = true
  setTimeout(() => { loading.value = false; toast.success('저장했어요.') }, 1200)
}
</script>

<template>
  <div>
  <PageHeading
    title="공통 UI"
    description="개발 중에만 보이는 컴포넌트 목록이에요."
    :breadcrumbs="[{ label: '홈', to: { name: 'home' } }, { label: '공통 UI' }]"
  />

  <div class="kit">
    <UiCard as="section">
      <h2>버튼 · 배지 · 아바타</h2>
      <div class="row">
        <UiButton>기본</UiButton>
        <UiButton variant="outline">보조</UiButton>
        <UiButton variant="ghost">고스트</UiButton>
        <UiButton variant="danger">삭제</UiButton>
        <UiButton disabled>비활성</UiButton>
        <UiButton :loading="loading" @click="fakeSave">저장하기</UiButton>
      </div>
      <div class="row">
        <UiBadge>저장</UiBadge><UiBadge tone="neutral">완료</UiBadge><UiBadge tone="solid">추천 1위</UiBadge>
        <UiBadge tone="warning">주의</UiBadge><UiBadge tone="danger">오류</UiBadge>
        <UiAvatar name="소담식당" size="small" /><UiAvatar name="소담식당" /><UiAvatar name="소담식당" size="large" />
        <UiPriceChange :percent="2.1" /><UiPriceChange :percent="-3.2" /><UiPriceChange :percent="0" />
      </div>
    </UiCard>

    <UiCard as="section">
      <h2>폼 · 필터 · 알림</h2>
      <div class="grid">
        <UiField label="아이디" hint="영문·숫자 4자 이상" v-slot="{ controlAttrs }">
          <input v-bind="controlAttrs" placeholder="sodam_kitchen">
        </UiField>
        <UiField label="비밀번호" error="아이디 또는 비밀번호가 맞지 않아요." v-slot="{ controlAttrs }">
          <input v-bind="controlAttrs" type="password" value="12345678">
        </UiField>
      </div>
      <div class="row">
        <UiChip v-for="m in ['all', '가락시장', '강서시장', '청량리시장']" :key="m" v-model="market" :value="m">
          {{ m === 'all' ? '전체' : m }}
        </UiChip>
      </div>
      <UiAlert tone="warning">AI가 읽은 값이에요. 영수증과 다르면 직접 고쳐 주세요.</UiAlert>
      <UiAlert tone="danger">시세를 불러오지 못했어요. 잠시 후 다시 시도해 주세요.</UiAlert>
      <div class="row">
        <UiButton variant="outline" size="small" @click="toast.success('저장했어요.')">성공 토스트</UiButton>
        <UiButton variant="outline" size="small" @click="toast.error('저장하지 못했어요. 다시 시도해 주세요.')">오류 토스트</UiButton>
      </div>
    </UiCard>

    <div class="stats">
      <UiStat tone="primary" icon="wallet2" label="12월 실제 지출" value="142,600원" note="완료된 구매 4건" />
      <UiStat icon="calendar3" label="11월 실제 지출" value="168,900원" note="12월보다 26,300원 많았어요" />
      <UiStat icon="chat-square-text" label="작성한 글" value="3개" note="이번 달 1개 작성" />
    </div>

    <UiTable caption="시장별 가격">
      <thead><tr><th>시장</th><th class="num">kg당 가격</th><th class="num">전일 대비</th></tr></thead>
      <tbody>
        <tr><td>가락시장</td><td class="num">2,400원</td><td class="num"><UiPriceChange :percent="2.1" /></td></tr>
        <tr><td>강서시장</td><td class="num">2,300원</td><td class="num"><UiPriceChange :percent="0" /></td></tr>
        <tr><td>구리시장</td><td class="num">2,450원</td><td class="num"><UiPriceChange :percent="-2" /></td></tr>
      </tbody>
    </UiTable>
    <UiPagination v-model:page="page" :page-count="3" />

    <div class="grid">
      <UiCard><h2>불러오는 중</h2><div class="stack"><UiSkeleton width="60%" height="20px" /><UiSkeleton /><UiSkeleton width="80%" /></div></UiCard>
      <UiCard><UiEmptyState title="아직 저장한 계획이 없어요" description="구매 추천에서 시장을 비교하고 저장해 보세요."><UiButton :to="{ name: 'home' }">홈으로</UiButton></UiEmptyState></UiCard>
    </div>
  </div>
  </div>
</template>

<style scoped>
.kit { display: grid; gap: 24px; }
h2 { margin: 0 0 16px; font-size: 18px; }
.row { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-top: 12px; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; }
.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; }
.stack { display: grid; gap: 10px; }
section > :is(.ui-alert) { margin-top: 12px; }
</style>
