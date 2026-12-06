<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts/core'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

echarts.use([BarChart, LineChart, PieChart, GridComponent, LegendComponent, TooltipComponent, CanvasRenderer])

const props = defineProps({
  option: { type: Object, required: true },
  height: { type: String, default: '300px' },
  loading: Boolean,
})

const chartElement = ref(null)
let chart = null
let resizeObserver = null

function renderChart() {
  if (!chart || !props.option) return
  chart.setOption(props.option, true)
}

function updateLoading() {
  if (!chart) return
  if (props.loading) {
    chart.showLoading({
      text: '数据加载中…',
      color: '#ff8fb8',
      textColor: '#a58694',
      maskColor: 'rgba(255, 250, 244, 0.82)',
    })
  } else {
    chart.hideLoading()
  }
}

onMounted(() => {
  chart = echarts.init(chartElement.value)
  renderChart()
  updateLoading()
  resizeObserver = new ResizeObserver(() => chart?.resize())
  resizeObserver.observe(chartElement.value)
})

watch(() => props.option, renderChart, { deep: true })
watch(() => props.loading, updateLoading)

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  chart?.dispose()
  chart = null
})
</script>

<template>
  <div ref="chartElement" class="chart-canvas" :style="{ height }" role="img" />
</template>

<style scoped>
.chart-canvas {
  width: 100%;
  min-height: 220px;
}
</style>
