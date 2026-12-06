<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  CheckCircle2,
  CircleAlert,
  Database,
  Gauge,
  HardDrive,
  Image as ImageIcon,
  LineChart as LineChartIcon,
  RefreshCw,
} from 'lucide-vue-next'
import { adminApi, getApiError } from '../api'
import EChart from '../components/EChart.vue'
import EmptyState from '../components/EmptyState.vue'
import ErrorState from '../components/ErrorState.vue'
import { formatConfidence, formatFileSize } from '../utils/format'

const models = ref([])
const loading = ref(true)
const errorMessage = ref('')
const selectedKey = ref('')
const historyLoading = ref(false)
const historyError = ref('')
const histories = ref({})

const loadedCount = computed(() => models.value.filter((model) => model.loaded).length)
const missingCount = computed(() => models.value.filter((model) => !model.weight_exists).length)
const selectedModel = computed(() => models.value.find((model) => model.key === selectedKey.value))
const selectedHistory = computed(() => histories.value[selectedKey.value] || [])
const modelEmojis = { resnet18: '👚', mobilenetv3_distill: '🎒', alexnet: '🧢', resnet34: '🧥' }
const modelEmoji = (key) => modelEmojis[key] || '🧵'

function formatParameters(value) {
  const number = Number(value)
  if (!Number.isFinite(number)) return '--'
  if (number >= 1000000) return `${(number / 1000000).toFixed(1)} M`
  if (number >= 1000) return `${(number / 1000).toFixed(1)} K`
  return number.toLocaleString('zh-CN')
}

function statusText(model) {
  if (model.loaded) return '已加载'
  if (model.weight_exists) return '未加载'
  return '权重缺失'
}

function statusClass(model) {
  if (model.loaded) return 'model-status--ready'
  if (model.weight_exists) return 'model-status--warning'
  return 'model-status--missing'
}

const accuracyOption = computed(() => {
  const history = selectedHistory.value
  return {
    animationDuration: 650,
    grid: { left: 10, right: 18, top: 40, bottom: 8, containLabel: true },
    tooltip: {
      trigger: 'axis',
      backgroundColor: '#fffdf9',
      borderWidth: 2,
      borderColor: '#f3b7ce',
      padding: [10, 13],
      textStyle: { color: '#5f4d58', fontSize: 12 },
      valueFormatter: (value) => `${(Number(value) * 100).toFixed(2)}%`,
    },
    legend: {
      top: 4,
      right: 6,
      icon: 'circle',
      itemWidth: 8,
      itemHeight: 8,
      textStyle: { color: '#a58694', fontSize: 10 },
    },
    xAxis: {
      type: 'category',
      data: history.map((item) => `E${item.epoch}`),
      axisTick: { show: false },
      axisLine: { lineStyle: { color: '#f0cede' } },
      axisLabel: { color: '#a58694', fontSize: 10, margin: 12 },
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 1,
      splitNumber: 4,
      axisLabel: { color: '#b095a1', fontSize: 10, formatter: (value) => `${Math.round(value * 100)}%` },
      splitLine: { lineStyle: { color: '#fbe8f1', type: 'dashed' } },
    },
    series: [
      {
        name: '训练准确率',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 7,
        data: history.map((item) => Number(item.train_acc || 0)),
        lineStyle: { width: 2, color: '#c9b8ff' },
        itemStyle: { color: '#c9b8ff' },
        areaStyle: { color: 'rgba(201, 184, 255, 0.12)' },
      },
      {
        name: '验证准确率',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 7,
        data: history.map((item) => Number(item.val_acc || 0)),
        lineStyle: { width: 2.5, color: '#ff9ec7' },
        itemStyle: { color: '#ff9ec7' },
      },
    ],
  }
})

const lossOption = computed(() => {
  const history = selectedHistory.value
  const hasValLoss = history.some((item) => item.val_loss !== null && item.val_loss !== undefined)
  const series = [
    {
      name: '训练损失',
      type: 'line',
      smooth: true,
      symbol: 'circle',
      symbolSize: 7,
      data: history.map((item) => Number(item.train_loss ?? item.loss ?? 0)),
      lineStyle: { width: 2, color: '#c9b8ff' },
      itemStyle: { color: '#c9b8ff' },
      areaStyle: { color: 'rgba(201, 184, 255, 0.12)' },
    },
  ]
  if (hasValLoss) {
    series.push({
      name: '验证损失',
      type: 'line',
      smooth: true,
      symbol: 'circle',
      symbolSize: 7,
      data: history.map((item) => (item.val_loss === null || item.val_loss === undefined ? '-' : Number(item.val_loss))),
      lineStyle: { width: 2.5, color: '#ff9ec7' },
      itemStyle: { color: '#ff9ec7' },
    })
  }
  return {
    animationDuration: 800,
    grid: { left: 10, right: 18, top: 40, bottom: 8, containLabel: true },
    tooltip: {
      trigger: 'axis',
      backgroundColor: '#fffdf9',
      borderWidth: 2,
      borderColor: '#f3b7ce',
      padding: [10, 13],
      textStyle: { color: '#5f4d58', fontSize: 12 },
    },
    legend: {
      top: 4,
      right: 6,
      icon: 'circle',
      itemWidth: 8,
      itemHeight: 8,
      textStyle: { color: '#a58694', fontSize: 10 },
    },
    xAxis: {
      type: 'category',
      data: history.map((item) => `E${item.epoch}`),
      axisTick: { show: false },
      axisLine: { lineStyle: { color: '#f0cede' } },
      axisLabel: { color: '#a58694', fontSize: 10, margin: 12 },
    },
    yAxis: {
      type: 'value',
      splitNumber: 4,
      axisLabel: { color: '#b095a1', fontSize: 10 },
      splitLine: { lineStyle: { color: '#fbe8f1', type: 'dashed' } },
    },
    series,
  }
})

async function loadHistory(key) {
  const model = models.value.find((item) => item.key === key)
  historyError.value = ''
  if (!model?.history_available) {
    historyError.value = '暂无该模型的训练历史，请先完成训练'
    return
  }
  if (histories.value[key]) return
  historyLoading.value = true
  try {
    const { data } = await adminApi.modelHistory(key)
    histories.value = { ...histories.value, [key]: data.history || [] }
  } catch (error) {
    historyError.value = getApiError(error, '训练历史加载失败，请稍后重试')
  } finally {
    historyLoading.value = false
  }
}

function selectModel(model) {
  if (selectedKey.value === model.key) return
  selectedKey.value = model.key
  loadHistory(model.key)
}

async function loadModels() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await adminApi.models()
    models.value = data.models || []
    const preferred = models.value.find((model) => model.key === selectedKey.value)
      || models.value.find((model) => model.history_available)
      || models.value[0]
    if (preferred) {
      selectedKey.value = preferred.key
      await loadHistory(preferred.key)
    }
  } catch (error) {
    errorMessage.value = getApiError(error, '模型信息加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

onMounted(loadModels)
</script>

<template>
  <div class="page model-page">
    <header class="page-header model-header">
      <div>
        <span class="eyebrow">MAGIC BRAIN ROOM</span>
        <h1><span class="emoji-icon title-emoji">🧢</span>模型管理</h1>
        <p>看看小侦探的三个识别小帮手，谁最会认衣服呢？</p>
      </div>
      <button class="button button--secondary" type="button" :disabled="loading" @click="loadModels">
        <RefreshCw :class="{ 'loading-spinner': loading }" />刷新模型信息
      </button>
    </header>

    <section v-if="loading && !models.length" class="model-cards" aria-label="模型信息加载中">
      <div v-for="index in 3" :key="index" class="model-card panel">
        <div class="skeleton" style="width: 46px; height: 46px" />
        <div class="skeleton" style="width: 52%; height: 16px; margin-top: 22px" />
        <div class="skeleton" style="width: 78%; height: 11px; margin-top: 11px" />
        <div class="skeleton" style="width: 100%; height: 74px; margin-top: 22px" />
      </div>
    </section>

    <section v-else-if="errorMessage" class="panel">
      <ErrorState :description="errorMessage" @retry="loadModels" />
    </section>

    <template v-else>
      <section class="model-summary panel">
        <div><span><span class="emoji-icon">🧵</span></span><div><small>模型总数</small><strong>{{ models.length }}</strong></div></div>
        <div><span><span class="emoji-icon">✅</span></span><div><small>已加载</small><strong>{{ loadedCount }}</strong></div></div>
        <div><span><span class="emoji-icon">⚠️</span></span><div><small>权重缺失</small><strong>{{ missingCount }}</strong></div></div>
        <p>模型管理只给衣橱小管家看，小小侦探暂时看不到哦。</p>
      </section>

      <section class="model-cards" aria-label="模型列表">
        <article
          v-for="model in models"
          :key="model.key"
          class="model-card panel"
          :class="{ 'model-card--selected': selectedKey === model.key, 'model-card--missing': !model.loaded }"
          @click="selectModel(model)"
        >
          <header class="model-card__head">
            <span class="model-card__icon"><span class="emoji-icon">{{ modelEmoji(model.key) }}</span></span>
            <span class="model-status" :class="statusClass(model)">
              <CheckCircle2 v-if="model.loaded" />
              <CircleAlert v-else />
              {{ statusText(model) }}
            </span>
          </header>

          <h3>{{ model.label }}</h3>
          <p class="model-card__name">{{ model.model_name }}</p>
          <p class="model-card__description">{{ model.description }}</p>

          <div class="model-metrics">
            <div><span><Gauge />验证准确率</span><strong>{{ formatConfidence(model.val_acc) }}</strong></div>
            <div><span><Database />参数量</span><strong>{{ formatParameters(model.parameters) }}</strong></div>
            <div><span><ImageIcon />输入尺寸</span><strong>{{ model.input_size?.join(' × ') }}</strong></div>
            <div><span><HardDrive />权重大小</span><strong>{{ model.weight_exists ? formatFileSize(model.weight_size) : '未找到' }}</strong></div>
          </div>

          <footer class="model-card__footer">
            <span :title="model.weight_file">{{ model.weight_file }}</span>
            <button
              class="button button--ghost"
              type="button"
              :disabled="!model.history_available"
              @click.stop="selectModel(model)"
            >
              <span class="emoji-icon">📊</span>{{ model.history_available ? '查看训练指标' : '暂无训练历史' }}
            </button>
          </footer>
        </article>
      </section>

      <section class="history-section">
        <header class="section-heading">
          <div>
            <span class="eyebrow">TRAINING METRICS</span>
            <h2>训练指标</h2>
            <p>{{ selectedModel ? `${selectedModel.label} · 共 ${selectedHistory.length} 个 epoch` : '选择一个模型查看训练曲线' }}</p>
          </div>
          <span v-if="selectedModel" class="badge">{{ selectedModel.model_name }}</span>
        </header>

        <div v-if="historyError" class="panel">
          <EmptyState
            compact
            :icon="LineChartIcon"
            title="暂无训练指标"
            :description="historyError"
          />
        </div>
        <div v-else-if="historyLoading" class="history-charts">
          <div class="panel history-panel"><div class="skeleton" style="height: 260px" /></div>
          <div class="panel history-panel"><div class="skeleton" style="height: 260px" /></div>
        </div>
        <div v-else class="history-charts">
          <article class="panel history-panel">
            <header class="panel-heading">
              <div><span class="panel-heading__icon"><span class="emoji-icon">📈</span></span><span><strong>准确率曲线</strong><small>训练 / 验证准确率</small></span></div>
            </header>
            <EChart :option="accuracyOption" height="278px" aria-label="模型准确率曲线" />
          </article>
          <article class="panel history-panel">
            <header class="panel-heading">
              <div><span class="panel-heading__icon panel-heading__icon--copper"><span class="emoji-icon">📉</span></span><span><strong>损失曲线</strong><small>训练 / 验证损失</small></span></div>
            </header>
            <EChart :option="lossOption" height="278px" aria-label="模型损失曲线" />
          </article>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.model-header {
  margin-bottom: 26px;
}

.model-summary {
  display: flex;
  align-items: center;
  gap: 34px;
  padding: 18px 24px;
}

.model-summary > div {
  display: flex;
  align-items: center;
  gap: 11px;
}

.model-summary > div > span {
  display: inline-flex;
  width: 38px;
  height: 38px;
  align-items: center;
  justify-content: center;
  color: #5d7665;
  background: #edf2eb;
  border-radius: 10px;
}

.model-summary > div > span svg {
  width: 18px;
}

.model-summary > div > div {
  display: grid;
  gap: 2px;
}

.model-summary small {
  color: #9aa199;
  font-size: 9px;
}

.model-summary strong {
  color: #34443a;
  font-family: Georgia, serif;
  font-size: 21px;
  font-weight: 500;
}

.model-summary > p {
  margin: 0 0 0 auto;
  color: #9aa199;
  font-size: 10px;
}

.model-cards {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 17px;
  margin-top: 17px;
}

.model-card {
  min-width: 0;
  padding: 21px 22px 0;
  cursor: pointer;
  transition: border-color 160ms ease, box-shadow 160ms ease, transform 160ms ease;
}

.model-card:hover {
  transform: translateY(-2px);
}

.model-card--selected {
  border-color: #819686;
  box-shadow: inset 0 0 0 1px rgba(115, 135, 122, 0.16), var(--shadow-md);
}

.model-card--missing {
  background: #fafbf8;
}

.model-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.model-card__icon {
  display: inline-flex;
  width: 46px;
  height: 46px;
  align-items: center;
  justify-content: center;
  color: #5d7665;
  background: #edf2eb;
  border-radius: 13px;
}

.model-card__icon svg {
  width: 22px;
}

.model-status {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 5px 8px;
  color: #9a9f99;
  font-size: 8px;
  background: #f0f1ee;
  border-radius: 99px;
}

.model-status svg {
  width: 11px;
  height: 11px;
}

.model-status--ready {
  color: #5c7c65;
  background: #ebf2e9;
}

.model-status--warning {
  color: #a17652;
  background: #f6efe7;
}

.model-status--missing {
  color: #a87556;
  background: #fbefed;
}

.model-card h3 {
  margin: 18px 0 3px;
  color: #33453a;
  font-family: "Songti SC", "STSong", serif;
  font-size: 20px;
  font-weight: 600;
}

.model-card__name {
  margin: 0 0 9px;
  color: #9ba59c;
  font-size: 8px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.model-card__description {
  min-height: 34px;
  margin: 0 0 16px;
  color: #8b948c;
  font-size: 10px;
  line-height: 1.7;
}

.model-metrics {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 18px;
}

.model-metrics > div {
  display: grid;
  gap: 5px;
  padding: 10px 11px;
  background: #f7f8f5;
  border: 1px solid #edf0ea;
  border-radius: 10px;
}

.model-metrics span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #9aa199;
  font-size: 8px;
}

.model-metrics span svg {
  width: 11px;
  height: 11px;
}

.model-metrics strong {
  color: #4b5a50;
  font-size: 11px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.model-card__footer {
  display: flex;
  min-height: 49px;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin: 0 -22px;
  padding: 8px 14px 8px 22px;
  border-top: 1px solid #edf0ea;
}

.model-card__footer > span {
  overflow: hidden;
  color: #a0a7a0;
  font-size: 8px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.model-card__footer .button {
  min-height: 34px;
  padding: 7px 10px;
  font-size: 9px;
}

.model-card__footer .button svg {
  width: 12px;
}

.history-section {
  margin-top: 34px;
}

.section-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 18px;
}

.section-heading h2 {
  margin: 8px 0 6px;
  color: var(--ink);
  font-family: "Songti SC", "STSong", serif;
  font-size: 25px;
  font-weight: 600;
}

.section-heading p {
  margin: 0;
  color: #8b938b;
  font-size: 12px;
}

.history-charts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 17px;
}

.history-panel {
  min-width: 0;
  padding: 20px 22px 12px;
}

.panel-heading,
.panel-heading > div {
  display: flex;
  align-items: center;
}

.panel-heading {
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 6px;
}

.panel-heading > div {
  gap: 11px;
}

.panel-heading__icon {
  display: inline-flex;
  width: 35px;
  height: 35px;
  align-items: center;
  justify-content: center;
  color: #5d7665;
  background: #edf2eb;
  border-radius: 10px;
}

.panel-heading__icon--copper {
  color: #a97455;
  background: #f5ece5;
}

.panel-heading__icon svg {
  width: 17px;
}

.panel-heading > div > span:last-child {
  display: grid;
  gap: 4px;
}

.panel-heading strong {
  color: #3b493f;
  font-size: 13px;
  font-weight: 600;
}

.panel-heading small {
  color: #9aa199;
  font-size: 9px;
}

@media (max-width: 1280px) {
  .model-cards { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (max-width: 1080px) {
  .model-summary { flex-wrap: wrap; gap: 18px 28px; }
  .model-summary > p { width: 100%; margin-left: 0; }
  .history-charts { grid-template-columns: 1fr; }
}

@media (max-width: 720px) {
  .model-cards { grid-template-columns: 1fr; }
  .model-summary { padding: 16px 18px; }
  .model-card { padding: 18px 17px 0; }
  .model-card__footer { margin: 0 -17px; padding-inline: 17px; }
  .history-panel { padding: 17px 13px 10px; }
  .panel-heading { padding-inline: 5px; }
  .section-heading { align-items: flex-start; flex-direction: column; }
}

/* Monochrome editorial theme */
.model-summary > div > span {
  color: #c7bfb2;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 50%;
}

.model-summary small {
  color: #7f8186;
}

.model-summary strong {
  color: #f1f0ec;
  font-weight: 400;
}

.model-summary > p {
  color: #6f7176;
}

.model-card {
  border-radius: 3px;
}

.model-card--selected {
  border-color: rgba(255, 255, 255, 0.55);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.16);
}

.model-card--missing {
  background: #101113;
}

.model-card__icon {
  color: #c7bfb2;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 50%;
}

.model-status {
  color: #8e9095;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 2px;
}

.model-status--ready {
  color: #e6e5e0;
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.16);
}

.model-status--warning {
  color: #c7bfb2;
  background: transparent;
  border-color: rgba(199, 191, 178, 0.25);
}

.model-status--missing {
  color: #c98b84;
  background: transparent;
  border-color: rgba(179, 107, 99, 0.28);
}

.model-card h3 {
  color: #f1f0ec;
  font-weight: 400;
}

.model-card__name {
  color: #6f7176;
}

.model-card__description {
  color: #8e9095;
}

.model-metrics > div {
  background: #101113;
  border-color: rgba(255, 255, 255, 0.07);
  border-radius: 2px;
}

.model-metrics span {
  color: #7f8186;
}

.model-metrics strong {
  color: #d8d7d2;
  font-weight: 500;
}

.model-card__footer {
  border-top-color: rgba(255, 255, 255, 0.07);
}

.model-card__footer > span {
  color: #6f7176;
}

.section-heading h2 {
  color: #f1f0ec;
  font-weight: 400;
}

.section-heading p {
  color: #8e9095;
}

.panel-heading__icon {
  color: #c7bfb2;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 50%;
}

.panel-heading__icon--copper {
  color: #a8a9ad;
  background: transparent;
  border-color: rgba(255, 255, 255, 0.1);
}

.panel-heading strong {
  color: #f1f0ec;
  font-weight: 500;
}

.panel-heading small {
  color: #7f8186;
}

.history-panel {
  border-radius: 3px;
}

/* Q版卡通涂鸦主题 */
.title-emoji {
  margin-right: 8px;
  font-size: 0.82em;
  vertical-align: -0.06em;
}

.model-summary {
  background:
    radial-gradient(circle at 100% 0, rgba(255, 244, 214, 0.5), transparent 38%),
    #fffdf9;
  border-color: #f0cede;
}

.model-summary > div > span {
  width: 42px;
  height: 42px;
  font-size: 21px;
  background: #fff0f6;
  border: 1.5px dashed #f2bed4;
  border-radius: 15px;
}

.model-summary small {
  color: #b08e9c;
  font-weight: 600;
}

.model-summary strong {
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-size: 24px;
  font-weight: 800;
}

.model-summary > p {
  color: #a88a97;
}

.model-card {
  background:
    radial-gradient(circle at 100% 100%, rgba(238, 231, 255, 0.38), transparent 42%),
    #fffdf9;
  border: 2px dashed #f0cede;
  border-radius: 24px;
  transition: transform 240ms var(--spring), box-shadow 240ms ease, border-color 200ms ease;
}

.model-card:hover {
  transform: translateY(-4px) scale(1.015) rotate(-0.3deg);
  box-shadow: 0 16px 30px rgba(255, 143, 184, 0.17);
}

.model-card--selected {
  border: 2px dashed #ff9ec7;
  box-shadow: 0 12px 26px rgba(255, 143, 184, 0.18);
}

.model-card--missing {
  background: #faf7ff;
  border-color: #e7dcfa;
}

.model-card__icon {
  width: 50px;
  height: 50px;
  font-size: 26px;
  background: #fff2f8;
  border: 2px dashed #f0bed3;
  border-radius: 18px;
  transform: rotate(-3deg);
}

.model-status {
  color: #b08e9c;
  background: #fff9fc;
  border: 1.5px dashed #eed2df;
  border-radius: 99px;
}

.model-status--ready {
  color: #3f8f72;
  background: #e1f8ec;
  border-color: #b9e9d5;
}

.model-status--warning {
  color: #a87833;
  background: #fff4d9;
  border-color: #f1d79d;
}

.model-status--missing {
  color: #d56b6b;
  background: #fff0f0;
  border-color: #f5c9c9;
}

.model-card h3 {
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-weight: 800;
}

.model-card__name {
  color: #b08e9c;
}

.model-card__description {
  color: #9a808d;
}

.model-metrics > div {
  background: #fff7fb;
  border: 1.5px dashed #f2d2e1;
  border-radius: 14px;
}

.model-metrics span {
  color: #b08e9c;
}

.model-metrics strong {
  color: #6d5764;
  font-weight: 700;
}

.model-card__footer {
  border-top: 1.5px dashed #f2d2e1;
}

.model-card__footer > span {
  color: #b08e9c;
}

.section-heading h2 {
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-weight: 800;
}

.section-heading p {
  color: #9a808d;
}

.panel-heading__icon,
.panel-heading__icon--copper {
  width: 38px;
  height: 38px;
  font-size: 18px;
  background: #fff0f6;
  border: 1.5px dashed #f2bed4;
  border-radius: 14px;
}

.panel-heading__icon--copper {
  background: #fff4d9;
  border-color: #f1d79d;
}

.panel-heading strong {
  color: #5f4d58;
  font-weight: 800;
}

.panel-heading small {
  color: #b08e9c;
}

.history-panel {
  background: #fffdf9;
  border: 2px dashed #f0cede;
  border-radius: 24px;
}
</style>
