<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import Chart from 'chart.js/auto'
import { dotted, kgPrice } from '../../utils/format'

const props = defineProps({
  series: { type: Array, required: true },
  marketName: { type: String, required: true },
})

const canvas = ref(null)
const dayInMs = 86400000
let chart

// UTC 날짜를 일 단위 숫자로 바꾸어 실제 조사일 간격을 유지한다.
function dayNumber(iso) {
  return Date.parse(`${iso}T00:00:00Z`) / dayInMs
}

function isoDate(day) {
  return new Date(day * dayInMs).toISOString().slice(0, 10)
}

watch([canvas, () => props.series, () => props.marketName], () => {
  chart?.destroy()
  chart = undefined
  if (!canvas.value || !props.series.length) return

  chart = new Chart(canvas.value, {
    type: 'line',
    data: {
      datasets: [{
        label: props.marketName,
        data: props.series.map(row => ({
          x: dayNumber(row.survey_date),
          y: row.price_per_kg == null ? null : Number(row.price_per_kg),
        })),
        borderColor: '#2a8264',
        backgroundColor: '#2a8264',
        borderWidth: 2,
        pointRadius: 4,
        pointHoverRadius: 6,
        spanGaps: false,
        tension: 0,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: {
          title: entries => dotted(isoDate(entries[0].parsed.x)),
          label: entry => `${entry.dataset.label} ${kgPrice(entry.parsed.y)}/kg`,
        } },
      },
      scales: {
        x: {
          type: 'linear',
          grid: { display: false },
          ticks: { precision: 0, maxTicksLimit: 7, callback: day => dotted(isoDate(day)).slice(5) },
        },
        y: {
          title: { display: true, text: '원/kg' },
          ticks: { callback: value => Number(value).toLocaleString('ko-KR') },
          grid: { color: '#e7e9e5' },
        },
      },
    },
  })
}, { flush: 'post' })

onBeforeUnmount(() => chart?.destroy())
</script>

<template>
  <div class="chart-wrap">
    <canvas ref="canvas" role="img" :aria-label="`${marketName} 조사일별 kg당 가격 그래프`" />
  </div>
</template>

<style scoped>
.chart-wrap { position: relative; height: 300px; min-width: 0; }
@media (max-width: 540px) { .chart-wrap { height: 240px; } }
</style>
