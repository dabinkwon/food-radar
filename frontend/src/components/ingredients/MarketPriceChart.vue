<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import Chart from 'chart.js/auto'
import { dotted, kgPrice } from '../../utils/format'

const props = defineProps({
  series: { type: Array, required: true },
  marketName: { type: String, required: true },
})

// 테마 색을 그대로 따른다(assets/market-theme.css). 값을 못 읽으면 기본색을 쓴다.
const themeColor = (name, fallback) => getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback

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
        borderColor: themeColor('--calm-button', '#31492a'),
        backgroundColor: 'rgb(49 73 42 / 0.1)',
        fill: 'start',
        pointBackgroundColor: '#fff',
        pointBorderColor: themeColor('--calm-button', '#31492a'),
        pointBorderWidth: 2,
        borderWidth: 3,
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
          ticks: { precision: 0, maxTicksLimit: 7, color: themeColor('--ink-soft', '#5d625f'), callback: day => dotted(isoDate(day)).slice(5) },
        },
        y: {
          title: { display: true, text: '원/kg' },
          ticks: { color: themeColor('--ink-soft', '#5d625f'), callback: value => Number(value).toLocaleString('ko-KR') },
          grid: { color: 'rgb(34 30 26 / 0.12)' },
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
