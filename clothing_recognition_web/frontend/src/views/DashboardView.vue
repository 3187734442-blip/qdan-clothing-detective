<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  ArrowRight,
  ArrowUpRight,
  BarChart3,
  BadgeCheck,
  BookOpen,
  CheckCircle2,
  Clock3,
  Database,
  Layers3,
  LockKeyhole,
  PieChart,
  ScanLine,
  Shirt,
  Sparkles,
  Tags,
} from 'lucide-vue-next'
import { getApiError, recordsApi } from '../api'
import EChart from '../components/EChart.vue'
import EmptyState from '../components/EmptyState.vue'
import ErrorState from '../components/ErrorState.vue'
import { formatConfidence, formatDateTime } from '../utils/format'

const createStats = () => ({
  total: 0,
  recent7: 0,
  average_confidence: 0,
  collection_count: 0,
  categories_total: 5,
  daily: [],
  distribution: [],
  collection: [],
})

const stats = ref(createStats())
const loading = ref(true)
const loaded = ref(false)
const errorMessage = ref('')
const collectionIcons = [Shirt, Layers3, Sparkles, Tags, BookOpen]

const statCards = computed(() => [
  {
    label: '总识别数量',
    en: 'TOTAL ARCHIVE',
    value: Number(stats.value.total || 0).toLocaleString('zh-CN'),
    unit: '次',
    icon: Database,
    tone: 'forest',
  },
  {
    label: '近 7 天识别数',
    en: 'LAST 7 DAYS',
    value: Number(stats.value.recent7 || 0).toLocaleString('zh-CN'),
    unit: '次',
    icon: BarChart3,
    tone: 'copper',
  },
  {
    label: '平均置信度',
    en: 'AVG. CONFIDENCE',
    value: formatConfidence(stats.value.average_confidence),
    unit: '',
    icon: BadgeCheck,
    tone: 'sage',
  },
  {
    label: '品类图鉴',
    en: 'COLLECTION',
    value: `${stats.value.collection_count || 0} / ${stats.value.categories_total || stats.value.collection.length || 5}`,
    unit: '类',
    icon: BookOpen,
    tone: 'sand',
  },
])

const barOption = computed(() => {
  const daily = stats.value.daily || []
  return {
    animationDuration: 650,
    grid: { left: 8, right: 12, top: 24, bottom: 6, containLabel: true },
    tooltip: {
      trigger: 'axis',
      backgroundColor: '#293b32',
      borderWidth: 0,
      padding: [10, 13],
      textStyle: { color: '#fff', fontSize: 12 },
      formatter: (params) => `${params[0]?.axisValue || ''}<br/>识别次数　<strong>${params[0]?.value || 0} 次</strong>`,
    },
    xAxis: {
      type: 'category',
      data: daily.map((item) => item.date),
      axisTick: { show: false },
      axisLine: { lineStyle: { color: '#e5e9e2' } },
      axisLabel: { color: '#8b948c', fontSize: 10, margin: 13 },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      splitNumber: 4,
      axisLabel: { color: '#a0a7a0', fontSize: 10 },
      splitLine: { lineStyle: { color: '#edf0ea', type: 'dashed' } },
    },
    series: [{
      type: 'bar',
      barWidth: '42%',
      data: daily.map((item, index) => ({
        value: Number(item.count || 0),
        itemStyle: {
          color: index === daily.length - 1 ? '#b47a5a' : '#7b9182',
          borderRadius: [5, 5, 1, 1],
        },
      })),
      emphasis: { itemStyle: { color: '#536f5e' } },
    }],
  }
})

const pieOption = computed(() => {
  const distribution = stats.value.distribution || []
  const palette = ['#536f5e', '#b47a5a', '#91a293', '#d1b79d', '#77847d', '#c6cec2']
  return {
    animationDuration: 700,
    color: palette,
    tooltip: {
      trigger: 'item',
      backgroundColor: '#293b32',
      borderWidth: 0,
      padding: [10, 13],
      textStyle: { color: '#fff', fontSize: 12 },
      formatter: '{b}<br/>{c} 次 · {d}%',
    },
    legend: {
      bottom: 0,
      left: 'center',
      icon: 'circle',
      itemWidth: 7,
      itemHeight: 7,
      itemGap: 16,
      textStyle: { color: '#768078', fontSize: 10 },
    },
    series: [{
      type: 'pie',
      radius: ['47%', '70%'],
      center: ['50%', '43%'],
      padAngle: 2,
      avoidLabelOverlap: true,
      itemStyle: { borderColor: '#fff', borderWidth: 2, borderRadius: 4 },
      label: { show: false },
      emphasis: {
        scaleSize: 5,
        label: { show: true, formatter: '{d}%', color: '#34443a', fontSize: 15, fontWeight: 600 },
      },
      data: distribution.map((item) => ({ name: item.category, value: Number(item.count || 0) })),
    }],
  }
})

async function loadStats() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await recordsApi.stats()
    stats.value = { ...createStats(), ...data }
    loaded.value = true
  } catch (error) {
    errorMessage.value = getApiError(error, '统计数据加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

onMounted(loadStats)
</script>

<template>
  <div class="page dashboard-page">
    <header class="page-header dashboard-header">
      <div>
        <span class="eyebrow">YOUR WARDROBE, ORGANIZED</span>
        <h1>衣橱总览</h1>
        <p>追踪每一次识别，让衣着数据与品类收藏清晰可见。</p>
      </div>
      <RouterLink class="button button--primary" :to="{ name: 'predict' }">
        <ScanLine />开始识别<ArrowUpRight />
      </RouterLink>
    </header>

    <section v-if="loading && !loaded" class="stats-grid" aria-label="统计数据加载中">
      <div v-for="index in 4" :key="index" class="stat-card stat-card--skeleton panel">
        <div class="skeleton" style="width: 42px; height: 42px" />
        <div class="skeleton" style="width: 45%; height: 12px; margin-top: 20px" />
        <div class="skeleton" style="width: 62%; height: 28px; margin-top: 12px" />
      </div>
    </section>

    <section v-else-if="errorMessage && !loaded" class="panel">
      <ErrorState :description="errorMessage" @retry="loadStats" />
    </section>

    <template v-else>
      <section class="stats-grid" aria-label="衣橱统计数据">
        <article v-for="card in statCards" :key="card.label" class="stat-card panel">
          <div class="stat-card__top">
            <span class="stat-card__icon" :class="`stat-card__icon--${card.tone}`">
              <component :is="card.icon" :stroke-width="1.55" />
            </span>
            <span class="stat-card__en">{{ card.en }}</span>
          </div>
          <p>{{ card.label }}</p>
          <div class="stat-card__value"><strong>{{ card.value }}</strong><span v-if="card.unit">{{ card.unit }}</span></div>
        </article>
      </section>

      <section class="charts-grid">
        <article class="chart-panel panel">
          <header class="panel-heading">
            <div><span class="panel-heading__icon"><BarChart3 /></span><span><strong>近 7 天识别趋势</strong><small>每日识别次数变化</small></span></div>
            <span class="badge">近 7 天</span>
          </header>
          <EChart v-if="stats.daily?.length" :option="barOption" height="296px" aria-label="近7天识别次数柱状图" />
          <EmptyState
            v-else
            compact
            :icon="BarChart3"
            title="暂无趋势数据"
            description="完成图片识别后，这里会展示每日识别变化。"
          />
        </article>

        <article class="chart-panel panel">
          <header class="panel-heading">
            <div><span class="panel-heading__icon panel-heading__icon--copper"><PieChart /></span><span><strong>服装类别分布</strong><small>已识别品类占比</small></span></div>
          </header>
          <EChart
            v-if="stats.distribution?.some((item) => Number(item.count) > 0)"
            :option="pieOption"
            height="296px"
            aria-label="服装类别分布饼图"
          />
          <EmptyState
            v-else
            compact
            :icon="PieChart"
            title="等待第一件收藏"
            description="完成识别后，服装类别将在这里形成分布图。"
          />
        </article>
      </section>

      <section class="collection-section">
        <header class="section-heading">
          <div>
            <span class="eyebrow">THE COLLECTION</span>
            <h2>品类图鉴</h2>
            <p>每一次新类别的识别，都是一枚新的衣橱印记。</p>
          </div>
          <RouterLink :to="{ name: 'records' }" class="collection-link">查看识别档案<ArrowRight /></RouterLink>
        </header>

        <div v-if="stats.collection?.length" class="collection-grid">
          <article
            v-for="(item, index) in stats.collection"
            :key="item.category_en || item.category"
            class="collection-card panel"
            :class="{ 'collection-card--locked': !item.unlocked }"
          >
            <div class="collection-card__top">
              <span class="collection-card__number">{{ String(index + 1).padStart(2, '0') }}</span>
              <span v-if="item.unlocked" class="collection-status collection-status--unlocked"><CheckCircle2 />已收录</span>
              <span v-else class="collection-status"><LockKeyhole />待解锁</span>
            </div>
            <span class="collection-card__icon"><component :is="collectionIcons[index % collectionIcons.length]" :stroke-width="1.35" /></span>
            <h3>{{ item.category }}</h3>
            <p>{{ item.category_en || 'WARDROBE ITEM' }}</p>
            <div class="collection-card__footer">
              <Clock3 />
              <span v-if="item.unlocked && item.last_recognized_at">最近 {{ formatDateTime(item.last_recognized_at) }}</span>
              <span v-else>完成识别即可点亮图鉴</span>
            </div>
          </article>
        </div>
        <div v-else class="panel">
          <EmptyState
            :icon="BookOpen"
            title="图鉴正在等待开启"
            description="上传一张服装图片，开始收录你的第一类衣橱图鉴。"
          >
            <RouterLink class="button button--secondary" :to="{ name: 'predict' }"><ScanLine />开始第一次识别</RouterLink>
          </EmptyState>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.dashboard-header {
  margin-bottom: 28px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 17px;
}

.stat-card {
  position: relative;
  min-width: 0;
  padding: 21px 22px 22px;
  overflow: hidden;
}

.stat-card:not(.stat-card--skeleton)::after {
  position: absolute;
  right: -22px;
  bottom: -36px;
  width: 92px;
  height: 92px;
  background: #f6f7f3;
  border-radius: 50%;
  content: "";
  opacity: 0.65;
}

.stat-card__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.stat-card__icon {
  display: inline-flex;
  width: 42px;
  height: 42px;
  align-items: center;
  justify-content: center;
  color: #4e6958;
  background: #eaf0e9;
  border-radius: 12px;
}

.stat-card__icon svg {
  width: 20px;
  height: 20px;
}

.stat-card__icon--copper {
  color: #a46c4d;
  background: #f4eae3;
}

.stat-card__icon--sage {
  color: #647d6b;
  background: #edf1eb;
}

.stat-card__icon--sand {
  color: #8d765e;
  background: #f3efe7;
}

.stat-card__en {
  overflow: hidden;
  color: #a6ada5;
  font-size: 7px;
  font-weight: 700;
  letter-spacing: 0.13em;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.stat-card > p {
  margin: 19px 0 7px;
  color: #7c857d;
  font-size: 12px;
}

.stat-card__value {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: baseline;
  gap: 7px;
}

.stat-card__value strong {
  color: var(--ink);
  font-family: Georgia, "Times New Roman", serif;
  font-size: clamp(27px, 2.2vw, 34px);
  font-weight: 500;
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
}

.stat-card__value span {
  color: #929b92;
  font-size: 11px;
}

.charts-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.42fr) minmax(320px, 0.9fr);
  gap: 17px;
  margin-top: 17px;
}

.chart-panel {
  min-width: 0;
  padding: 22px 23px 16px;
}

.panel-heading,
.panel-heading > div {
  display: flex;
  align-items: center;
}

.panel-heading {
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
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

.collection-section {
  margin-top: 34px;
}

.section-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 19px;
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

.collection-link {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding-bottom: 4px;
  color: #65776a;
  font-size: 11px;
  font-weight: 600;
}

.collection-link:hover {
  color: var(--copper);
}

.collection-link svg {
  width: 15px;
}

.collection-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 14px;
}

.collection-card {
  position: relative;
  min-width: 0;
  padding: 17px 17px 0;
  overflow: hidden;
  transition: transform 180ms ease, box-shadow 180ms ease;
}

.collection-card:hover {
  box-shadow: var(--shadow-md);
  transform: translateY(-3px);
}

.collection-card__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.collection-card__number {
  color: #a3aaa2;
  font-family: Georgia, serif;
  font-size: 10px;
}

.collection-status {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 7px;
  color: #9a9f99;
  font-size: 8px;
  background: #f0f1ee;
  border-radius: 99px;
}

.collection-status svg {
  width: 10px;
  height: 10px;
}

.collection-status--unlocked {
  color: #5c7c65;
  background: #ebf2e9;
}

.collection-card__icon {
  display: flex;
  width: 62px;
  height: 62px;
  align-items: center;
  justify-content: center;
  margin: 18px auto 14px;
  color: #607968;
  background: #edf2ea;
  border: 1px solid #e4ebe1;
  border-radius: 22px 12px 20px 12px;
  transform: rotate(-3deg);
}

.collection-card__icon svg {
  width: 30px;
  height: 30px;
  transform: rotate(3deg);
}

.collection-card h3 {
  overflow: hidden;
  margin: 0 0 6px;
  color: #35443a;
  font-family: "Songti SC", "STSong", serif;
  font-size: 17px;
  font-weight: 600;
  text-align: center;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.collection-card > p {
  overflow: hidden;
  margin: 0 0 18px;
  color: #9b9f96;
  font-size: 8px;
  letter-spacing: 0.11em;
  text-align: center;
  text-overflow: ellipsis;
  text-transform: uppercase;
  white-space: nowrap;
}

.collection-card__footer {
  display: flex;
  min-height: 39px;
  align-items: center;
  gap: 5px;
  margin: 0 -17px;
  padding: 10px 13px;
  color: #89948b;
  font-size: 8px;
  line-height: 1.4;
  background: #f7f8f5;
  border-top: 1px solid #edf0ea;
}

.collection-card__footer svg {
  width: 11px;
  height: 11px;
  flex: 0 0 auto;
}

.collection-card--locked {
  background: #fafbf8;
  box-shadow: none;
}

.collection-card--locked .collection-card__icon {
  color: #a1a8a0;
  background: #f0f2ed;
  border-color: #e8ebe5;
  filter: grayscale(1);
}

.collection-card--locked h3 {
  color: #858e86;
}

@media (max-width: 1280px) {
  .collection-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}

@media (max-width: 1180px) {
  .stats-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .charts-grid { grid-template-columns: 1fr; }
}

@media (max-width: 640px) {
  .stats-grid { gap: 12px; }
  .stat-card { padding: 17px 16px; }
  .stat-card__en { display: none; }
  .stat-card__icon { width: 38px; height: 38px; }
  .stat-card__value strong { font-size: 27px; }
  .chart-panel { padding: 18px 13px 12px; }
  .panel-heading { padding-inline: 5px; }
  .section-heading { align-items: flex-start; }
  .section-heading p { max-width: 230px; line-height: 1.6; }
  .collection-link { padding-top: 24px; white-space: nowrap; }
  .collection-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
}

@media (max-width: 420px) {
  .stat-card > p { font-size: 11px; }
  .stat-card__value strong { font-size: 24px; }
  .collection-grid { grid-template-columns: 1fr; }
  .collection-card { display: grid; grid-template-columns: 56px 1fr; column-gap: 14px; padding: 15px 15px 0; }
  .collection-card__top { grid-column: 1 / -1; }
  .collection-card__icon { grid-row: 2 / 4; width: 54px; height: 54px; margin: 17px 0; }
  .collection-card h3 { align-self: end; margin-top: 15px; text-align: left; }
  .collection-card > p { align-self: start; margin-bottom: 14px; text-align: left; }
  .collection-card__footer { grid-column: 1 / -1; margin: 0 -15px; }
}
</style>
