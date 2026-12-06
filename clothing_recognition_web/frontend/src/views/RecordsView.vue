<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Download,
  Eye,
  FileImage,
  FolderPlus,
  Plus,
  RefreshCw,
} from 'lucide-vue-next'
import { getApiError, recordsApi, wardrobeApi } from '../api'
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
const exportCategory = ref('')
const exportStart = ref('')
const exportEnd = ref('')
const exporting = ref(false)
const actionMessage = ref('')
const actionError = ref('')
const addedRecords = ref({})

const categories = ['棉服', '短袖', '衬衫', '鞋子', '包']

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

async function exportCsv() {
  exporting.value = true
  actionError.value = ''
  actionMessage.value = ''
  try {
    const params = {}
    if (exportCategory.value) params.category = exportCategory.value
    if (exportStart.value) params.start = exportStart.value
    if (exportEnd.value) params.end = exportEnd.value
    const response = await recordsApi.exportCsv(params)
    const blob = new Blob([response.data], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `识别记录_${new Date().toISOString().slice(0, 10)}.csv`
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
    actionMessage.value = 'CSV 已开始下载'
  } catch (error) {
    actionError.value = getApiError(error, '导出失败，请稍后重试')
  } finally {
    exporting.value = false
  }
}

async function addToWardrobe(record) {
  actionMessage.value = ''
  actionError.value = ''
  try {
    await wardrobeApi.create({ recordId: record.id })
    addedRecords.value = { ...addedRecords.value, [record.id]: true }
    actionMessage.value = `【${record.category}】已加入我的衣橱`
  } catch (error) {
    actionError.value = getApiError(error, '加入衣橱失败，请稍后重试')
  }
}

watch(() => route.query.page, loadRecords, { immediate: true })
</script>

<template>
  <div class="page records-page">
    <header class="page-header">
      <div>
        <span class="eyebrow">MY LITTLE STORY BOOK</span>
        <h1><span class="emoji-icon title-emoji">👟</span>识别记录</h1>
        <p>小侦探的每一次发现都记在这里，随时回来看看吧！</p>
      </div>
      <div class="records-header__actions">
        <button class="button button--ghost" type="button" :disabled="loading" @click="loadRecords"><RefreshCw :class="{ 'loading-spinner': loading }" />刷新</button>
        <RouterLink class="button button--primary" :to="{ name: 'predict' }"><Plus />新建识别</RouterLink>
      </div>
    </header>

    <section class="records-panel panel">
      <div class="records-toolbar">
        <div><span class="records-toolbar__icon"><span class="emoji-icon">📚</span></span><div><strong>识别小档案</strong><small>共 {{ records.total || 0 }} 条记录</small></div></div>
        <span class="badge">每页 {{ records.page_size || 10 }} 条</span>
      </div>

      <div class="records-export-bar">
        <div class="records-export-filters">
          <label>品类
            <select v-model="exportCategory">
              <option value="">全部品类</option>
              <option v-for="category in categories" :key="category" :value="category">{{ category }}</option>
            </select>
          </label>
          <label>开始日期<input v-model="exportStart" type="date" /></label>
          <label>结束日期<input v-model="exportEnd" type="date" /></label>
        </div>
        <button class="button button--secondary" type="button" :disabled="exporting" @click="exportCsv">
          <Download :class="{ 'loading-spinner': exporting }" />
          {{ exporting ? '正在导出…' : '导出 CSV' }}
        </button>
      </div>

      <p v-if="actionMessage" class="records-action-message">{{ actionMessage }}</p>
      <p v-if="actionError" class="inline-alert records-action-error" role="alert">{{ actionError }}</p>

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
        title="小侦探的档案本还是空的"
        description="完成第一次服装识别后，图片、类别、置信度和时间都会乖乖记在这里。"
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
                <td><span class="badge"><span class="emoji-icon">🎀</span>{{ modeLabel(record.mode) }}</span></td>
                <td><span class="confidence-pill" :class="`confidence-pill--${confidenceLevel(record.confidence)}`">{{ formatConfidence(record.confidence) }}</span></td>
                <td><time class="record-time"><Clock3 />{{ formatDateTime(record.created_at) }}</time></td>
                <td>
                  <div class="record-row-actions">
                    <button class="wardrobe-add-button" type="button" :disabled="addedRecords[record.id]" @click="addToWardrobe(record)">
                      <FolderPlus />{{ addedRecords[record.id] ? '已加入' : '加入衣橱' }}
                    </button>
                    <RouterLink class="detail-link" :to="{ name: 'record-detail', params: { id: record.id } }"><Eye />详情</RouterLink>
                  </div>
                </td>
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
              <div class="record-card__meta"><span><span class="emoji-icon">🎀</span>{{ modeLabel(record.mode) }}</span><span><Clock3 />{{ formatDateTime(record.created_at) }}</span></div>
              <div class="record-card__actions">
                <button class="wardrobe-add-button" type="button" :disabled="addedRecords[record.id]" @click="addToWardrobe(record)">
                  <FolderPlus />{{ addedRecords[record.id] ? '已加入' : '加入衣橱' }}
                </button>
                <RouterLink :to="{ name: 'record-detail', params: { id: record.id } }" class="record-card__link">查看识别详情<ArrowRight /></RouterLink>
              </div>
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

/* Monochrome editorial theme */
.records-toolbar {
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

.records-toolbar__icon {
  color: #c7bfb2;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 50%;
}

.records-toolbar strong {
  color: #f1f0ec;
  font-weight: 500;
}

.records-toolbar small {
  color: #7f8186;
}

.records-table th {
  color: #7f8186;
  background: #101113;
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

.records-table td {
  border-bottom-color: rgba(255, 255, 255, 0.06);
}

.records-table tbody tr:hover td {
  background: rgba(255, 255, 255, 0.025);
}

.record-thumbnail,
.record-card__image {
  border-color: rgba(255, 255, 255, 0.1);
  border-radius: 2px;
}

.record-category strong {
  color: #f1f0ec;
  font-weight: 400;
}

.record-category small {
  color: #6f7176;
}

.record-time {
  color: #8e9095;
}

.record-time svg {
  color: #6f7176;
}

.detail-link {
  color: #c7bfb2;
  border: 1px solid transparent;
  border-radius: 2px;
}

.detail-link:hover {
  color: #f1f0ec;
  background: rgba(255, 255, 255, 0.05);
  border-color: rgba(255, 255, 255, 0.08);
}

.record-skeleton {
  border-bottom-color: rgba(255, 255, 255, 0.06);
}

.pagination {
  border-top-color: rgba(255, 255, 255, 0.08);
}

.pagination__summary {
  color: #7f8186;
}

.pagination__arrow,
.pagination__number {
  color: #b8b9bd;
  background: transparent;
  border-color: rgba(255, 255, 255, 0.1);
  border-radius: 2px;
}

.pagination__arrow:hover:not(:disabled),
.pagination__number:hover {
  background: rgba(255, 255, 255, 0.05);
  border-color: rgba(255, 255, 255, 0.26);
}

.pagination__number--active,
.pagination__number--active:hover {
  color: #0a0a0b;
  background: #f1f0ec;
  border-color: #f1f0ec;
}

.pagination__ellipsis {
  color: #6f7176;
}

.record-card {
  background: #151619;
  border-color: rgba(255, 255, 255, 0.08);
  border-radius: 3px;
}

.record-card__heading strong {
  color: #f1f0ec;
  font-weight: 400;
}

.record-card__heading small {
  color: #6f7176;
}

.record-card__meta {
  color: #8e9095;
}

.record-card__link {
  color: #c7bfb2;
}

.record-cards-loading {
  color: #7f8186;
}

/* Q版卡通涂鸦主题 */
.title-emoji {
  margin-right: 8px;
  font-size: 0.82em;
  vertical-align: -0.06em;
}

.records-panel {
  background:
    radial-gradient(circle at 100% 0, rgba(238, 231, 255, 0.4), transparent 34%),
    #fffdf9;
  border-color: #f0cede;
}

.records-toolbar {
  border-bottom: 2px dashed #f2d2e1;
}

.records-toolbar__icon {
  width: 42px;
  height: 42px;
  font-size: 22px;
  background: #fff0f6;
  border: 1.5px dashed #f2bed4;
  border-radius: 15px;
}

.records-toolbar strong {
  color: #5f4d58;
  font-weight: 800;
}

.records-toolbar small {
  color: #b08e9c;
}

.records-table th {
  color: #a58694;
  background: #fff7fb;
  border-bottom: 1.5px dashed #f2d2e1;
}

.records-table td {
  border-bottom: 1.5px dashed #f8e4ee;
}

.records-table tbody tr {
  transition: background 180ms ease;
}

.records-table tbody tr:hover td {
  background: #fff7fb;
}

.record-thumbnail,
.record-card__image {
  border: 2px solid #fff;
  border-radius: 16px;
  box-shadow: 0 5px 12px rgba(255, 143, 184, 0.12);
}

.record-category strong {
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-weight: 800;
}

.record-category small {
  color: #b08e9c;
}

.record-time {
  color: #9a808d;
}

.record-time svg {
  color: #d69ab0;
}

.detail-link {
  color: #c16f92;
  background: #fff0f6;
  border: 1.5px dashed #f2b3cc;
  border-radius: 99px;
}

.detail-link:hover {
  color: #a95780;
  background: #ffe4ef;
  border-color: #ff9ec7;
}

.pagination {
  border-top: 1.5px dashed #f2d2e1;
}

.pagination__summary {
  color: #a58694;
}

.pagination__arrow,
.pagination__number {
  color: #9a808d;
  background: #fffdf9;
  border: 1.5px solid #f3cede;
  border-radius: 50%;
}

.pagination__arrow:hover:not(:disabled),
.pagination__number:hover {
  color: #c16f92;
  background: #fff0f6;
  border-color: #ffb3ce;
}

.pagination__number--active,
.pagination__number--active:hover {
  color: #fff;
  background: linear-gradient(135deg, #ff9ec7, #ffb98a);
  border-color: #ff9ec7;
  box-shadow: 0 5px 12px rgba(255, 143, 184, 0.25);
}

.pagination__ellipsis {
  color: #b08e9c;
}

.record-card {
  background: #fffdf9;
  border: 2px dashed #f0cede;
  border-radius: 22px;
}

.record-card__heading strong {
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-weight: 800;
}

.record-card__heading small {
  color: #b08e9c;
}

.record-card__meta {
  color: #9a808d;
}

.record-card__link {
  color: #c16f92;
  background: #fff0f6;
  border: 1.5px dashed #f2b3cc;
  border-radius: 99px;
  padding-inline: 10px;
}

.record-skeleton {
  border-bottom-color: #f8e4ee;
}

/* 导出筛选与加入衣橱 */
.records-export-bar {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 0;
  border-bottom: 1.5px dashed #f2d2e1;
}

.records-export-filters {
  display: flex;
  flex-wrap: wrap;
  gap: 9px;
}

.records-export-filters label {
  display: grid;
  gap: 4px;
  color: #a58694;
  font-size: 9px;
  font-weight: 700;
}

.records-export-filters select,
.records-export-filters input {
  min-height: 36px;
  padding: 0 10px;
  color: #6d5764;
  font-size: 11px;
  background: #fffdf9;
  border: 1.5px solid #f3cede;
  border-radius: 12px;
}

.records-export-filters select:focus,
.records-export-filters input:focus {
  border-color: #ff9ec7;
  outline: none;
}

.records-action-message {
  margin: 10px 0 0;
  padding: 9px 12px;
  color: #3f8f72;
  font-size: 11px;
  background: #e9fbf2;
  border: 1.5px dashed #b9e9d5;
  border-radius: 12px;
}

.records-action-error {
  margin-top: 10px;
}

.record-row-actions,
.record-card__actions {
  display: flex;
  align-items: center;
  gap: 7px;
}

.record-card__actions {
  justify-content: space-between;
  margin-top: 9px;
}

.wardrobe-add-button {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 5px 9px;
  color: #b06b8c;
  font-size: 10px;
  font-weight: 700;
  white-space: nowrap;
  background: #fff0f6;
  border: 1.5px dashed #f2b3cc;
  border-radius: 99px;
  transition: transform 180ms var(--spring), background 160ms ease;
}

.wardrobe-add-button:hover:not(:disabled) {
  background: #ffe4ef;
  transform: translateY(-1px) scale(1.02);
}

.wardrobe-add-button:disabled {
  color: #7aa992;
  background: #e9fbf2;
  border-color: #b9e9d5;
}

.wardrobe-add-button svg {
  width: 13px;
  height: 13px;
}

@media (max-width: 760px) {
  .records-export-bar {
    align-items: stretch;
    flex-direction: column;
  }

  .records-export-filters {
    display: grid;
    grid-template-columns: 1fr 1fr;
  }

  .records-export-filters label:first-child {
    grid-column: 1 / -1;
  }
}
</style>
