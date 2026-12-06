<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  ArrowRight,
  ArrowUpRight,
  BarChart3,
  BookOpen,
  CheckCircle2,
  Clock3,
  FolderPlus,
  LockKeyhole,
  PieChart,
  ScanLine,
} from 'lucide-vue-next'
import { getApiError, recordsApi, wardrobeApi } from '../api'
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
const wardrobeMessage = ref('')
const wardrobeError = ref('')
const addedCategories = ref({})
const categoryEmojis = { 棉服: '🧥', 短袖: '👕', 衬衫: '👔', 鞋子: '👟', 包: '👜' }
const collectionEmoji = (item, index) =>
  categoryEmojis[item.category] || ['👗', '👕', '🧢', '👟', '👜'][index % 5]

async function addCategoryToWardrobe(item) {
  wardrobeMessage.value = ''
  wardrobeError.value = ''
  try {
    await wardrobeApi.create({ category: item.category })
    addedCategories.value = { ...addedCategories.value, [item.category]: true }
    wardrobeMessage.value = `【${item.category}】已加入我的衣橱`
  } catch (error) {
    wardrobeError.value = getApiError(error, '加入衣橱失败，请稍后重试')
  }
}

const statCards = computed(() => [
  {
    label: '总识别数量',
    en: 'TOTAL ARCHIVE',
    value: Number(stats.value.total || 0).toLocaleString('zh-CN'),
    unit: '次',
    emoji: '👗',
    tone: 'forest',
  },
  {
    label: '近 7 天识别数',
    en: 'LAST 7 DAYS',
    value: Number(stats.value.recent7 || 0).toLocaleString('zh-CN'),
    unit: '次',
    emoji: '👕',
    tone: 'copper',
  },
  {
    label: '平均置信度',
    en: 'AVG. CONFIDENCE',
    value: formatConfidence(stats.value.average_confidence),
    unit: '',
    emoji: '🧢',
    tone: 'sage',
  },
  {
    label: '品类图鉴',
    en: 'COLLECTION',
    value: `${stats.value.collection_count || 0} / ${stats.value.categories_total || stats.value.collection.length || 5}`,
    unit: '类',
    emoji: '👜',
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
      backgroundColor: '#fffdf9',
      borderWidth: 2,
      borderColor: '#f3b7ce',
      padding: [10, 13],
      textStyle: { color: '#5f4d58', fontSize: 12 },
      formatter: (params) => `${params[0]?.axisValue || ''}<br/>识别次数　<strong>${params[0]?.value || 0} 次</strong>`,
    },
    xAxis: {
      type: 'category',
      data: daily.map((item) => item.date),
      axisTick: { show: false },
      axisLine: { lineStyle: { color: '#f0cede' } },
      axisLabel: { color: '#a58694', fontSize: 10, margin: 13 },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      splitNumber: 4,
      axisLabel: { color: '#b095a1', fontSize: 10 },
      splitLine: { lineStyle: { color: '#fbe8f1', type: 'dashed' } },
    },
    series: [{
      type: 'bar',
      barWidth: '42%',
      data: daily.map((item, index) => ({
        value: Number(item.count || 0),
        itemStyle: {
          color: ['#ffb3ce', '#c9b8ff', '#9fe3c8', '#ffd98e', '#ffb98a'][index % 5],
          borderRadius: [12, 12, 4, 4],
        },
      })),
      emphasis: { itemStyle: { color: '#ff8fb8' } },
    }],
  }
})

const pieOption = computed(() => {
  const distribution = stats.value.distribution || []
  const palette = ['#ff9ec7', '#c9b8ff', '#9fe3c8', '#ffd98e', '#ffb98a', '#f7c6d9']
  return {
    animationDuration: 800,
    color: palette,
    tooltip: {
      trigger: 'item',
      backgroundColor: '#fffdf9',
      borderWidth: 2,
      borderColor: '#f3b7ce',
      padding: [10, 13],
      textStyle: { color: '#5f4d58', fontSize: 12 },
      formatter: '{b}<br/>{c} 次 · {d}%',
    },
    legend: {
      bottom: 0,
      left: 'center',
      icon: 'circle',
      itemWidth: 8,
      itemHeight: 8,
      itemGap: 16,
      textStyle: { color: '#a58694', fontSize: 10 },
    },
    series: [{
      type: 'pie',
      radius: ['48%', '69%'],
      center: ['50%', '43%'],
      padAngle: 2,
      avoidLabelOverlap: true,
      itemStyle: { borderColor: '#fffdf9', borderWidth: 3, borderRadius: 8 },
      label: { show: false },
      emphasis: {
        scaleSize: 5,
        label: { show: true, formatter: '{d}%', color: '#5f4d58', fontSize: 15, fontWeight: 700 },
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
        <span class="eyebrow">MY CUTE WARDROBE</span>
        <h1><span class="emoji-icon title-emoji">👗</span>衣橱总览</h1>
        <p>和小侦探一起，看看衣橱里都收藏了哪些可爱衣服吧！</p>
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
              <span class="emoji-icon">{{ card.emoji }}</span>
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
            <p>每认识一个新品类，图鉴就会亮起一颗小星星。</p>
          </div>
          <RouterLink :to="{ name: 'records' }" class="collection-link">查看识别档案<ArrowRight /></RouterLink>
        </header>

        <!-- 加入衣橱操作提示 -->
        <p v-if="wardrobeMessage" class="collection-action-message">{{ wardrobeMessage }}</p>
        <p v-if="wardrobeError" class="collection-action-error">{{ wardrobeError }}</p>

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
            <span class="collection-card__icon"><span class="emoji-icon collection-emoji">{{ collectionEmoji(item, index) }}</span></span>
            <h3>{{ item.category }}</h3>
            <p>{{ item.category_en || 'WARDROBE ITEM' }}</p>
            <div class="collection-card__footer">
              <Clock3 />
              <span v-if="item.unlocked && item.last_recognized_at">最近 {{ formatDateTime(item.last_recognized_at) }}</span>
              <span v-else>完成识别即可点亮图鉴</span>
            </div>
            <!-- 已点亮图鉴可一键加入我的衣橱 -->
            <button
              v-if="item.unlocked"
              class="collection-add-button"
              type="button"
              :disabled="addedCategories[item.category]"
              @click="addCategoryToWardrobe(item)"
            >
              <FolderPlus />
              {{ addedCategories[item.category] ? '已加入衣橱' : '加入衣橱' }}
            </button>
          </article>
        </div>
        <div v-else class="panel">
          <EmptyState
            :icon="BookOpen"
            title="图鉴正在等待开启"
            description="上传一张服装图片，点亮你的第一枚衣橱图鉴吧！"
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

/* Monochrome editorial theme */
.stat-card:not(.stat-card--skeleton)::after {
  background: #1b1c20;
  opacity: 0.5;
}

.stat-card__icon,
.stat-card__icon--copper,
.stat-card__icon--sage,
.stat-card__icon--sand {
  color: #c7bfb2;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 2px;
}

.stat-card__en {
  color: #6f7176;
}

.stat-card > p {
  color: #8e9095;
}

.stat-card__value strong {
  color: #f1f0ec;
  font-weight: 400;
}

.stat-card__value span {
  color: #6f7176;
}

.panel-heading__icon,
.panel-heading__icon--copper {
  color: #c7bfb2;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 2px;
}

.panel-heading strong {
  color: #f1f0ec;
  font-weight: 500;
}

.panel-heading small {
  color: #7f8186;
}

.section-heading h2 {
  color: #f1f0ec;
  font-weight: 400;
}

.section-heading p {
  color: #8e9095;
}

.collection-link {
  color: #b8b9bd;
}

.collection-link:hover {
  color: #f1f0ec;
}

.collection-card {
  background: #151619;
  border-color: rgba(255, 255, 255, 0.08);
}

.collection-card__number {
  color: #6f7176;
}

.collection-status {
  color: #8e9095;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 2px;
}

.collection-status--unlocked {
  color: #e6e5e0;
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.16);
}

.collection-card__icon {
  color: #c7bfb2;
  background: transparent;
  border-color: rgba(255, 255, 255, 0.1);
  border-radius: 50%;
  transform: none;
}

.collection-card__icon svg {
  transform: none;
}

.collection-card h3 {
  color: #f1f0ec;
  font-weight: 400;
}

.collection-card > p {
  color: #6f7176;
}

.collection-card__footer {
  color: #8e9095;
  background: #101113;
  border-top-color: rgba(255, 255, 255, 0.06);
}

.collection-card--locked {
  background: #101113;
}

.collection-card--locked .collection-card__icon {
  color: #5a5c61;
  background: transparent;
  border-color: rgba(255, 255, 255, 0.06);
}

.collection-card--locked h3 {
  color: #77797e;
}

/* Q版卡通涂鸦主题 */
.title-emoji {
  margin-right: 8px;
  font-size: 0.82em;
  vertical-align: -0.06em;
}

.stat-card {
  background:
    radial-gradient(circle at 100% 100%, rgba(255, 217, 142, 0.16), transparent 40%),
    #fffdf9;
  border-color: #f3c8da;
  border-radius: 24px;
  transition: transform 240ms var(--spring), box-shadow 240ms ease;
}

.stat-card:hover {
  transform: translateY(-4px) scale(1.015);
  box-shadow: 0 16px 30px rgba(255, 143, 184, 0.18);
}

.stat-card:not(.stat-card--skeleton)::after {
  background: #ffe4ef;
  opacity: 0.55;
}

.stat-card__icon,
.stat-card__icon--copper,
.stat-card__icon--sage,
.stat-card__icon--sand {
  width: 48px;
  height: 48px;
  font-size: 25px;
  background: #ffe8f2;
  border: 2px dashed #f1b9d0;
  border-radius: 18px;
  transform: rotate(-3deg);
}

.stat-card__icon--copper {
  background: #fff2df;
  border-color: #f5d49c;
}

.stat-card__icon--sage {
  background: #e6f9f0;
  border-color: #b7e8d4;
}

.stat-card__icon--sand {
  background: #eee7ff;
  border-color: #d2c3fa;
}

.stat-card__en {
  color: #b596a3;
}

.stat-card > p {
  color: #947b87;
  font-weight: 600;
}

.stat-card__value strong {
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-size: 34px;
  font-weight: 800;
}

.stat-card__value span {
  color: #ad8f9b;
}

.chart-panel {
  border-color: #f2d0df;
}

.panel-heading__icon,
.panel-heading__icon--copper {
  width: 38px;
  height: 38px;
  color: #d47a9f;
  background: #fff0f6;
  border: 1.5px dashed #f2bed4;
  border-radius: 14px;
}

.panel-heading__icon--copper {
  color: #c98c45;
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

.section-heading h2 {
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-weight: 800;
}

.section-heading p {
  color: #9a808d;
}

.collection-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 7px 12px;
  color: #c16f92;
  font-weight: 700;
  background: #fff0f6;
  border: 1.5px dashed #f1b9d0;
  border-radius: 99px;
}

.collection-link:hover {
  color: #a95780;
  background: #ffe4ef;
}

.collection-card {
  background:
    radial-gradient(circle at 100% 100%, rgba(255, 228, 239, 0.42), transparent 42%),
    #fffdf9;
  border-color: #f0cede;
  border-radius: 24px;
  transition: transform 240ms var(--spring), box-shadow 240ms ease;
}

.collection-card:hover {
  transform: translateY(-4px) scale(1.015) rotate(-0.4deg);
  box-shadow: 0 16px 30px rgba(255, 143, 184, 0.17);
}

.collection-card__number {
  color: #c2a1ae;
}

.collection-status {
  color: #b08e9c;
  background: #fff9fc;
  border: 1.5px dashed #eed2df;
  border-radius: 99px;
}

.collection-status--unlocked {
  color: #3f8f72;
  background: #e1f8ec;
  border-color: #b9e9d5;
}

.collection-card__icon {
  width: 76px;
  height: 76px;
  font-size: 40px;
  background: #fff2f8;
  border: 2px dashed #f0bed3;
  border-radius: 42% 58% 55% 45% / 48% 44% 56% 52%;
  transform: rotate(-4deg);
}

.collection-emoji {
  font-size: 40px;
}

.collection-card h3 {
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-weight: 800;
}

.collection-card > p {
  color: #b08e9c;
}

.collection-card__footer {
  color: #9f808d;
  background: #fff7fb;
  border-top: 1.5px dashed #f2d2e1;
}

.collection-card--locked {
  background: #faf7ff;
  border-color: #e7dcfa;
}

.collection-card--locked .collection-card__icon {
  color: #c4b2d6;
  background: #f5f0ff;
  border-color: #e3d7f7;
}

.collection-card--locked h3 {
  color: #9c8795;
}

/* 图鉴区「加入衣橱」提示与按钮 */
.collection-action-message,
.collection-action-error {
  margin: 0 0 14px;
  padding: 9px 15px;
  font-size: 13px;
  font-weight: 700;
  border-radius: 14px;
}

.collection-action-message {
  color: #3f8f72;
  background: #e1f8ec;
  border: 1.5px dashed #b9e9d5;
}

.collection-action-error {
  color: #c0506e;
  background: #fff0f4;
  border: 1.5px dashed #f3b7ce;
}

.collection-add-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  margin-top: 12px;
  padding: 9px 12px;
  color: #c16f92;
  font-size: 13px;
  font-weight: 700;
  background: #fff0f6;
  border: 1.5px dashed #f1b9d0;
  border-radius: 99px;
  cursor: pointer;
  transition: transform 180ms var(--spring), background 180ms ease;
}

.collection-add-button:hover:not(:disabled) {
  background: #ffe4ef;
  transform: translateY(-2px);
}

.collection-add-button:disabled {
  color: #3f8f72;
  background: #e1f8ec;
  border-color: #b9e9d5;
  cursor: default;
}

.collection-add-button svg {
  width: 15px;
  height: 15px;
}
</style>
