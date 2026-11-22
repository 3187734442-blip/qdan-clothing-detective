<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Eye,
  FileImage,
  History,
  Layers3,
  Plus,
  RefreshCw,
} from 'lucide-vue-next'
import { getApiError, recordsApi } from '../api'
import EmptyState from '../components/EmptyState.vue'
import ErrorState from '../components/ErrorState.vue'
import RecordImage from '../components/RecordImage.vue'
import { confidenceLevel, formatConfidence, formatDateTime, modeLabel } from '../utils/format'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const loaded = ref(false)
const errorMessage = ref('')
const records = ref({ items: [], total: 0, page: 1, page_size: 10, pages: 1 })

const currentPage = computed(() => {
  const page = Number.parseInt(route.query.page, 10)
  return Number.isFinite(page) && page > 0 ? page : 1
})
const totalPages = computed(() => Math.max(1, Number(records.value.pages) || 1))
const pageItems = computed(() => {
  const current = currentPage.value
  const total = totalPages.value
  const wanted = new Set([1, total, current - 1, current, current + 1])
  const pages = [...wanted].filter((page) => page >= 1 && page <= total).sort((a, b) => a - b)
  const items = []
  pages.forEach((page, index) => {
    if (index > 0 && page - pages[index - 1] > 1) items.push(`ellipsis-${page}`)
    items.push(page)
  })
  return items
})

async function loadRecords() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await recordsApi.list(currentPage.value, 10)
    records.value = data
    loaded.value = true
  } catch (error) {
    errorMessage.value = getApiError(error, '识别记录加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

function changePage(page) {
  if (page < 1 || page > totalPages.value || page === currentPage.value) return
  router.push({ name: 'records', query: page === 1 ? {} : { page: String(page) } })
}

watch(() => route.query.page, loadRecords, { immediate: true })
</script>

<template>
  <div class="page records-page">
    <header class="page-header">
      <div>
        <span class="eyebrow">THE RECOGNITION ARCHIVE</span>
        <h1>识别记录</h1>
        <p>每一次判断都有迹可循，回看服装类别、模型模式与置信度。</p>
      </div>
      <div class="records-header__actions">
        <button class="button button--ghost" type="button" :disabled="loading" @click="loadRecords"><RefreshCw :class="{ 'loading-spinner': loading }" />刷新</button>
        <RouterLink class="button button--primary" :to="{ name: 'predict' }"><Plus />新建识别</RouterLink>
      </div>
    </header>

    <section class="records-panel panel">
      <div class="records-toolbar">
        <div><span class="records-toolbar__icon"><History /></span><div><strong>识别档案</strong><small>共 {{ records.total || 0 }} 条记录</small></div></div>
        <span class="badge">每页 {{ records.page_size || 10 }} 条</span>
      </div>

      <div v-if="loading" class="records-loading" aria-label="记录加载中">
        <div v-for="index in 6" :key="index" class="record-skeleton">
          <div class="skeleton record-skeleton__image" />
          <div><div class="skeleton" style="width: 100px; height: 13px" /><div class="skeleton" style="width: 68px; height: 9px; margin-top: 9px" /></div>
          <div class="skeleton" style="width: 74px; height: 23px" />
          <div class="skeleton" style="width: 55px; height: 23px" />
          <div class="skeleton record-skeleton__time" style="height: 12px" />
        </div>
      </div>

      <ErrorState v-else-if="errorMessage && !loaded" :description="errorMessage" @retry="loadRecords" />

      <EmptyState
        v-else-if="!records.items?.length"
        :icon="FileImage"
        title="台账还是一片空白"
        description="完成第一次服装识别后，图片、类别、置信度和时间会自动记录在这里。"
      >
        <RouterLink class="button button--primary" :to="{ name: 'predict' }"><Plus />开始第一次识别</RouterLink>
      </EmptyState>

      <template v-else>
        <div v-if="errorMessage" class="inline-alert records-error" role="alert">{{ errorMessage }}，当前展示上次加载的数据。</div>

        <div class="records-table-wrap">
          <table class="records-table">
            <thead>
              <tr><th>服装图片</th><th>识别类别</th><th>识别模式</th><th>置信度</th><th>识别时间</th><th><span class="sr-only">操作</span></th></tr>
            </thead>
            <tbody>
              <tr v-for="record in records.items" :key="record.id">
                <td>
                  <RouterLink :to="{ name: 'record-detail', params: { id: record.id } }" class="record-thumbnail" tabindex="-1">
                    <RecordImage :src="record.image_url" :alt="`${record.category}识别图片`" />
                  </RouterLink>
                </td>
                <td><div class="record-category"><strong>{{ record.category }}</strong><small>{{ record.category_en || 'WARDROBE ITEM' }}</small></div></td>
                <td><span class="badge"><Layers3 />{{ modeLabel(record.mode) }}</span></td>
                <td><span class="confidence-pill" :class="`confidence-pill--${confidenceLevel(record.confidence)}`">{{ formatConfidence(record.confidence) }}</span></td>
                <td><time class="record-time"><Clock3 />{{ formatDateTime(record.created_at) }}</time></td>
                <td><RouterLink class="detail-link" :to="{ name: 'record-detail', params: { id: record.id } }"><Eye />详情</RouterLink></td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="record-cards">
          <article v-for="record in records.items" :key="record.id" class="record-card">
            <RouterLink :to="{ name: 'record-detail', params: { id: record.id } }" class="record-card__image">
              <RecordImage :src="record.image_url" :alt="`${record.category}识别图片`" />
            </RouterLink>
            <div class="record-card__body">
              <div class="record-card__heading"><div><strong>{{ record.category }}</strong><small>{{ record.category_en || 'WARDROBE ITEM' }}</small></div><span class="confidence-pill" :class="`confidence-pill--${confidenceLevel(record.confidence)}`">{{ formatConfidence(record.confidence) }}</span></div>
              <div class="record-card__meta"><span><Layers3 />{{ modeLabel(record.mode) }}</span><span><Clock3 />{{ formatDateTime(record.created_at) }}</span></div>
              <RouterLink :to="{ name: 'record-detail', params: { id: record.id } }" class="record-card__link">查看识别详情<ArrowRight /></RouterLink>
            </div>
          </article>
        </div>

        <nav v-if="totalPages > 1" class="pagination" aria-label="识别记录分页">
          <span class="pagination__summary">第 {{ currentPage }} / {{ totalPages }} 页</span>
          <div class="pagination__controls">
            <button class="pagination__arrow" type="button" aria-label="上一页" :disabled="currentPage <= 1" @click="changePage(currentPage - 1)"><ChevronLeft /></button>
            <template v-for="item in pageItems" :key="item">
              <span v-if="typeof item === 'string'" class="pagination__ellipsis">…</span>
              <button v-else class="pagination__number" :class="{ 'pagination__number--active': item === currentPage }" type="button" :aria-current="item === currentPage ? 'page' : undefined" @click="changePage(item)">{{ item }}</button>
            </template>
            <button class="pagination__arrow" type="button" aria-label="下一页" :disabled="currentPage >= totalPages" @click="changePage(currentPage + 1)"><ChevronRight /></button>
          </div>
        </nav>
      </template>
    </section>
  </div>
</template>

<style scoped>
.records-header__actions {
  display: flex;
  align-items: center;
  gap: 9px;
}

.records-panel {
  min-height: 480px;
  padding: 0 22px 20px;
}

.records-toolbar,
.records-toolbar > div {
  display: flex;
  align-items: center;
}

.records-toolbar {
  min-height: 76px;
  justify-content: space-between;
  gap: 16px;
  border-bottom: 1px solid #e9ede6;
}

.records-toolbar > div {
  gap: 11px;
}

.records-toolbar__icon {
  display: inline-flex;
  width: 36px;
  height: 36px;
  align-items: center;
  justify-content: center;
  color: #6e8274;
  background: #edf1ea;
  border-radius: 10px;
}

.records-toolbar__icon svg {
  width: 17px;
}

.records-toolbar > div > div {
  display: grid;
  gap: 4px;
}

.records-toolbar strong {
  color: #435047;
  font-size: 13px;
  font-weight: 600;
}

.records-toolbar small {
  color: #9aa199;
  font-size: 9px;
}

.records-table-wrap {
  overflow-x: auto;
}

.records-table {
  width: 100%;
  border-collapse: collapse;
  table-layout: auto;
}

.records-table th {
  padding: 16px 12px;
  color: #979f97;
  font-size: 9px;
  font-weight: 550;
  text-align: left;
  letter-spacing: 0.06em;
  background: #fafbf8;
  border-bottom: 1px solid #e8ece5;
}

.records-table th:first-child,
.records-table td:first-child {
  padding-left: 15px;
}

.records-table th:last-child,
.records-table td:last-child {
  padding-right: 15px;
  text-align: right;
}

.records-table td {
  padding: 14px 12px;
  border-bottom: 1px solid #edf0ea;
  transition: background 150ms ease;
}

.records-table tbody tr:hover td {
  background: #fafbf8;
}

.records-table tbody tr:last-child td {
  border-bottom: 0;
}

.record-thumbnail {
  display: block;
  width: 52px;
  height: 62px;
  overflow: hidden;
  border: 1px solid #e1e6de;
  border-radius: 9px;
}

.record-thumbnail :deep(.record-image img) {
  transition: transform 180ms ease;
}

.record-thumbnail:hover :deep(.record-image img) {
  transform: scale(1.05);
}

.record-category {
  display: grid;
  min-width: 100px;
  gap: 5px;
}

.record-category strong {
  color: #405047;
  font-family: "Songti SC", "STSong", serif;
  font-size: 14px;
  font-weight: 600;
}

.record-category small {
  max-width: 160px;
  overflow: hidden;
  color: #a0a79f;
  font-size: 8px;
  letter-spacing: 0.08em;
  text-overflow: ellipsis;
  text-transform: uppercase;
  white-space: nowrap;
}

.record-time {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #818b83;
  font-size: 10px;
  white-space: nowrap;
}

.record-time svg {
  width: 13px;
  color: #9aa39b;
}

.detail-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 7px 10px;
  color: #64796a;
  font-size: 10px;
  font-weight: 600;
  border-radius: 8px;
}

.detail-link:hover {
  background: #edf2ea;
}

.detail-link svg {
  width: 14px;
}

.record-cards {
  display: none;
}

.records-error {
  margin-top: 15px;
}

.records-loading {
  padding: 5px 0;
}

.record-skeleton {
  display: grid;
  grid-template-columns: 54px minmax(120px, 1.2fr) minmax(90px, 0.8fr) 70px minmax(140px, 1fr);
  align-items: center;
  gap: 24px;
  padding: 14px 15px;
  border-bottom: 1px solid #edf0ea;
}

.record-skeleton__image {
  width: 52px;
  height: 62px;
}

.record-skeleton__time {
  width: 100%;
  max-width: 145px;
}

.pagination {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  padding: 20px 4px 0;
  border-top: 1px solid #e9ede6;
}

.pagination__summary {
  color: #969e96;
  font-size: 10px;
}

.pagination__controls {
  display: flex;
  align-items: center;
  gap: 5px;
}

.pagination__arrow,
.pagination__number {
  display: inline-flex;
  width: 33px;
  height: 33px;
  align-items: center;
  justify-content: center;
  padding: 0;
  color: #748078;
  font-size: 10px;
  background: #fff;
  border: 1px solid #e2e7df;
  border-radius: 8px;
}

.pagination__arrow:hover:not(:disabled),
.pagination__number:hover {
  background: #f0f3ed;
  border-color: #cbd5c9;
}

.pagination__arrow:disabled {
  opacity: 0.35;
}

.pagination__arrow svg {
  width: 15px;
}

.pagination__number--active {
  color: #fff;
  background: var(--forest);
  border-color: var(--forest);
}

.pagination__number--active:hover {
  background: var(--forest);
  border-color: var(--forest);
}

.pagination__ellipsis {
  width: 22px;
  color: #9da49d;
  font-size: 11px;
  text-align: center;
}

@media (max-width: 1000px) {
  .records-table-wrap { display: none; }
  .record-cards { display: grid; gap: 12px; padding-top: 16px; }
  .record-card { display: grid; grid-template-columns: 76px minmax(0, 1fr); gap: 15px; padding: 13px; background: #fafbf8; border: 1px solid #e7ebe4; border-radius: 13px; }
  .record-card__image { width: 76px; height: 102px; overflow: hidden; border: 1px solid #e0e5dd; border-radius: 9px; }
  .record-card__body { display: flex; min-width: 0; flex-direction: column; }
  .record-card__heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
  .record-card__heading > div { display: grid; min-width: 0; gap: 4px; }
  .record-card__heading strong { color: #3f5045; font-family: "Songti SC", "STSong", serif; font-size: 16px; font-weight: 600; }
  .record-card__heading small { overflow: hidden; color: #9ca59d; font-size: 8px; letter-spacing: 0.08em; text-overflow: ellipsis; text-transform: uppercase; white-space: nowrap; }
  .record-card__meta { display: flex; flex-wrap: wrap; gap: 7px 13px; margin-top: 12px; color: #89948b; font-size: 9px; }
  .record-card__meta span { display: inline-flex; align-items: center; gap: 4px; }
  .record-card__meta svg { width: 11px; height: 11px; }
  .record-card__link { display: inline-flex; align-items: center; gap: 4px; align-self: flex-end; margin-top: auto; padding-top: 9px; color: #607768; font-size: 9px; font-weight: 600; }
  .record-card__link svg { width: 12px; }
  .record-skeleton { grid-template-columns: 54px 1fr 70px; gap: 16px; }
  .record-skeleton > :nth-child(3),
  .record-skeleton > :nth-child(5) { display: none; }
}

@media (max-width: 640px) {
  .records-header__actions { width: 100%; }
  .records-header__actions .button { flex: 1; }
  .records-panel { padding: 0 14px 16px; }
  .records-toolbar { min-height: 70px; }
  .pagination { align-items: flex-start; flex-direction: column; gap: 12px; }
  .pagination__controls { width: 100%; justify-content: space-between; }
  .pagination__number { width: 31px; height: 31px; }
  .record-skeleton { padding-inline: 4px; }
}

@media (max-width: 390px) {
  .record-card { grid-template-columns: 65px minmax(0, 1fr); gap: 11px; padding: 11px; }
  .record-card__image { width: 65px; height: 96px; }
  .record-card__heading { gap: 6px; }
  .record-card__heading .confidence-pill { flex: 0 0 auto; }
  .pagination__ellipsis { display: none; }
  .pagination__number { width: 29px; }
}
</style>
