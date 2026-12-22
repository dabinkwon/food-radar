<script>
// 테마 화면이 둘 이상 겹쳐 있어도(화면 전환 중) 배경이 깜박이지 않도록 사용 중인 화면 수를 센다.
let active = 0
let activeCalm = 0
</script>

<script setup>
import { onBeforeUnmount, onMounted } from 'vue'

// calm: 손글씨·기울임·테이프를 걷어 낸 차분한 변형 (assets/market-calm.css)
const props = defineProps({ calm: Boolean })

// 시장 가격표 테마를 쓰는 화면의 바깥 틀. 마운트되는 동안만 body에 종이 배경(is-market)을 켠다.
onMounted(() => {
  active += 1
  document.body.classList.add('is-market')
  if (props.calm) { activeCalm += 1; document.body.classList.add('is-calm') }
})
onBeforeUnmount(() => {
  active -= 1
  if (active <= 0) document.body.classList.remove('is-market')
  if (props.calm) { activeCalm -= 1; if (activeCalm <= 0) document.body.classList.remove('is-calm') }
})
</script>

<template>
  <div class="market-page" :class="{ 'market-page--calm': calm }"><slot /></div>
</template>
