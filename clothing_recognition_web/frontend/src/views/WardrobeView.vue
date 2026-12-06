<script setup>
import { computed, ref } from 'vue'
import {
  Check,
  ChevronLeft,
  ChevronRight,
  Clock3,
  LoaderCircle,
  Pencil,
  Plus,
  RefreshCw,
  Star,
  Trash2,
  X,
} from 'lucide-vue-next'
import { getApiError, wardrobeApi } from '../api'
import EmptyState from '../components/EmptyState.vue'
import ErrorState from '../components/ErrorState.vue'
import RecordImage from '../components/RecordImage.vue'
import { formatDateTime } from '../utils/format'

const categories = ['棉服', '短袖', '衬衫', '鞋子', '包']

const loading = ref(true)
const loaded = ref(false)
const errorMessage = ref('')
const actionMessage = ref('')
const actionError = ref('')
const wardrobe = ref({ items: [], total: 0, page: 1, page_size: 12, pages: 1, favorite_count: 0 })
const page = ref(1)
const category = ref('')
const favorite = ref('')
const editingId = ref(null)
const editingNote = ref('')
const savingId = ref(null)
const removingId = ref(null)

const totalPages = computed(() => Math.max(1, Number(wardrobe.value.pages) || 1))
const pageItems = computed(() => {
  const current = page.value
  const total = totalPages.value
  const wanted = new Set([1, total, current - 1, current, current + 1])
  const pages = [...wanted].filter((item) => item >= 1 && item <= total).sort((a, b) => a - b)
  const items = []
  pages.forEach((item, index) => {
    if (index > 0 && item - pages[index - 1] > 1) items.push(`ellipsis-${item}`)
    items.push(item)
  })
  return items
})

async function loadWardrobe() {
  loading.value = true
  errorMessage.value = ''
  try {
    const params = { page: page.value, page_size: 12 }
    if (category.value) params.category = category.value
    if (favorite.value) params.favorite = favorite.value
    const { data } = await wardrobeApi.list(params)
    wardrobe.value = data
    loaded.value = true
  } catch (error) {
    errorMessage.value = getApiError(error, '衣橱加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

// 切换筛选条件时回到第一页，避免停留在不存在的页码。
function applyFilters() {
  page.value = 1
  loadWardrobe()
}

function changePage(target) {
  if (target < 1 || target > totalPages.value || target === page.value) return
  page.value = target
  loadWardrobe()
}

function startEdit(item) {
  actionMessage.value = ''
  actionError.value = ''
  editingId.value = item.id
  editingNote.value = item.note || ''
}

function cancelEdit() {
  editingId.value = null
  editingNote.value = ''
}

async function saveNote(item) {
  savingId.value = item.id
  actionMessage.value = ''
  actionError.value = ''
  try {
    // 空备注传空字符串，由后端统一转换为 null。
    const { data } = await wardrobeApi.update(item.id, { note: editingNote.value })
    item.note = data.note
    editingId.value = null
    editingNote.value = ''
    actionMessage.value = '备注已保存'
  } catch (error) {
    actionError.value = getApiError(error, '备注保存失败，请稍后重试')
  } finally {
    savingId.value = null
  }
}

async function toggleFavorite(item) {
  actionMessage.value = ''
  actionError.value = ''
  try {
    const { data } = await wardrobeApi.update(item.id, { is_favorite: !item.is_favorite })
    const wasFavorite = item.is_favorite
    item.is_favorite = data.is_favorite
    // 同步收藏数量，避免整页重新加载。
    wardrobe.value.favorite_count = Math.max(
      0,
      Number(wardrobe.value.favorite_count || 0) + (data.is_favorite ? 1 : 0) - (wasFavorite ? 1 : 0),
    )
    actionMessage.value = data.is_favorite ? '已收藏这件衣服' : '已取消收藏'
  } catch (error) {
    actionError.value = getApiError(error, '收藏状态修改失败，请稍后重试')
  }
}

async function removeItem(item) {
  if (!window.confirm(`确定要把【${item.category}】从我的衣橱移除吗？`)) return
  removingId.value = item.id
  actionMessage.value = ''
  actionError.value = ''
  try {
    await wardrobeApi.remove(item.id)
    actionMessage.value = '已从我的衣橱移除'
    // 删除后如果当前页没有数据，自动回到上一页。
    if (wardrobe.value.items.length === 1 && page.value > 1) page.value -= 1
    await loadWardrobe()
  } catch (error) {
    actionError.value = getApiError(error, '移除失败，请稍后重试')
  } finally {
    removingId.value = null
  }
}

loadWardrobe()
</script>

<template>
  <div class="page wardrobe-page">
    <header class="page-header">
      <div>
        <span class="eyebrow">MY LITTLE WARDROBE</span>
        <h1><span class="emoji-icon title-emoji">🧺</span>我的衣橱</h1>
        <p>把小侦探认出来的衣服一件件收好，就是你的专属小台账啦！</p>
      </div>
      <div class="wardrobe-header__actions">
        <button class="button button--ghost" type="button" :disabled="loading" @click="loadWardrobe">
          <RefreshCw :class="{ 'loading-spinner': loading }" />刷新
        </button>
        <RouterLink class="button button--primary" :to="{ name: 'predict' }"><Plus />去识别衣服</RouterLink>
      </div>
    </header>

    <section class="wardrobe-panel panel">
      <div class="wardrobe-toolbar">
        <div class="wardrobe-toolbar__info">
          <span class="wardrobe-toolbar__icon"><span class="emoji-icon">🧺</span></span>
          <div>
            <strong>我的衣物小台账</strong>
            <small>共 {{ wardrobe.total || 0 }} 件 · 收藏 {{ wardrobe.favorite_count || 0 }} 件</small>
          </div>
        </div>
        <span class="badge">每页 {{ wardrobe.page_size || 12 }} 件</span>
      </div>

      <div class="wardrobe-filters">
        <label>品类
          <select v-model="category" @change="applyFilters">
            <option value="">全部品类</option>
            <option v-for="item in categories" :key="item" :value="item">{{ item }}</option>
          </select>
        </label>
        <label>收藏状态
          <select v-model="favorite" @change="applyFilters">
            <option value="">全部</option>
            <option value="true">只看收藏</option>
            <option value="false">只看未收藏</option>
          </select>
        </label>
      </div>

      <p v-if="actionMessage" class="wardrobe-action-message">{{ actionMessage }}</p>
      <p v-if="actionError" class="inline-alert wardrobe-action-error" role="alert">{{ actionError }}</p>

      <div v-if="loading" class="wardrobe-grid" aria-label="衣橱加载中">
        <div v-for="index in 6" :key="index" class="wardrobe-card wardrobe-card--skeleton">
          <div class="skeleton wardrobe-card__skeleton-image" />
          <div class="skeleton" style="width: 55%; height: 14px; margin-top: 14px" />
          <div class="skeleton" style="width: 82%; height: 11px; margin-top: 10px" />
        </div>
      </div>

      <ErrorState v-else-if="errorMessage && !loaded" :description="errorMessage" @retry="loadWardrobe" />

      <EmptyState
        v-else-if="!wardrobe.items?.length"
        :icon="Star"
        title="衣橱里还空空的"
        description="去识别一张衣服图片，或者在图鉴里点「加入衣橱」，把喜欢的衣服收进来吧！"
      >
        <RouterLink class="button button--primary" :to="{ name: 'predict' }"><Plus />去识别衣服</RouterLink>
      </EmptyState>

      <template v-else>
        <div v-if="errorMessage" class="inline-alert wardrobe-error" role="alert">{{ errorMessage }}，当前展示上次加载的数据。</div>

        <div class="wardrobe-grid">
          <article v-for="item in wardrobe.items" :key="item.id" class="wardrobe-card">
            <div class="wardrobe-card__image">
              <RecordImage :src="item.image_url" :alt="`${item.category}衣橱图片`" />
              <button
                class="wardrobe-favorite"
                :class="{ 'wardrobe-favorite--active': item.is_favorite }"
                type="button"
                :title="item.is_favorite ? '取消收藏' : '收藏'"
                :aria-label="item.is_favorite ? '取消收藏' : '收藏'"
                @click="toggleFavorite(item)"
              >
                <Star :fill="item.is_favorite ? 'currentColor' : 'none'" />
              </button>
              <span class="wardrobe-card__category">{{ item.category }}</span>
            </div>

            <div class="wardrobe-card__body">
              <div class="wardrobe-card__note">
                <template v-if="editingId === item.id">
                  <input
                    v-model="editingNote"
                    class="wardrobe-note-input"
                    type="text"
                    maxlength="255"
                    placeholder="写一句小备注，例如：最喜欢的蓝衬衫"
                    @keydown.enter.prevent="saveNote(item)"
                  />
                  <div class="wardrobe-note-actions">
                    <button class="wardrobe-icon-button wardrobe-icon-button--ok" type="button" :disabled="savingId === item.id" @click="saveNote(item)">
                      <LoaderCircle v-if="savingId === item.id" class="loading-spinner" />
                      <Check v-else />保存
                    </button>
                    <button class="wardrobe-icon-button" type="button" @click="cancelEdit"><X />取消</button>
                  </div>
                </template>
                <template v-else>
                  <p :class="{ 'wardrobe-card__note-empty': !item.note }">{{ item.note || '还没有备注，点下面的「编辑备注」写一句吧～' }}</p>
                </template>
              </div>

              <div class="wardrobe-card__meta">
                <Clock3 />
                <span>{{ formatDateTime(item.created_at) }} 加入</span>
              </div>

              <div v-if="editingId !== item.id" class="wardrobe-card__actions">
                <button class="wardrobe-action-button" type="button" @click="startEdit(item)">
                  <Pencil />编辑备注
                </button>
                <button
                  class="wardrobe-action-button wardrobe-action-button--danger"
                  type="button"
                  :disabled="removingId === item.id"
                  @click="removeItem(item)"
                >
                  <LoaderCircle v-if="removingId === item.id" class="loading-spinner" />
                  <Trash2 v-else />移除
                </button>
              </div>
            </div>
          </article>
        </div>

        <nav v-if="totalPages > 1" class="pagination" aria-label="衣橱分页">
          <span class="pagination__summary">第 {{ page }} / {{ totalPages }} 页</span>
          <div class="pagination__controls">
            <button class="pagination__arrow" type="button" aria-label="上一页" :disabled="page <= 1" @click="changePage(page - 1)"><ChevronLeft /></button>
            <template v-for="item in pageItems" :key="item">
              <span v-if="typeof item === 'string'" class="pagination__ellipsis">…</span>
              <button v-else class="pagination__number" :class="{ 'pagination__number--active': item === page }" type="button" :aria-current="item === page ? 'page' : undefined" @click="changePage(item)">{{ item }}</button>
            </template>
            <button class="pagination__arrow" type="button" aria-label="下一页" :disabled="page >= totalPages" @click="changePage(page + 1)"><ChevronRight /></button>
          </div>
        </nav>
      </template>
    </section>
  </div>
</template>

<style scoped>
.wardrobe-header__actions {
  display: flex;
  align-items: center;
  gap: 9px;
}

.title-emoji {
  margin-right: 8px;
  font-size: 0.82em;
  vertical-align: -0.06em;
}

.wardrobe-panel {
  min-height: 480px;
  padding: 0 22px 20px;
  background:
    radial-gradient(circle at 100% 0, rgba(255, 243, 205, 0.45), transparent 34%),
    #fffdf9;
  border-color: #f0cede;
}

.wardrobe-toolbar {
  display: flex;
  min-height: 76px;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  border-bottom: 2px dashed #f2d2e1;
}

.wardrobe-toolbar__info {
  display: flex;
  align-items: center;
  gap: 11px;
}

.wardrobe-toolbar__icon {
  display: inline-flex;
  width: 42px;
  height: 42px;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  background: #fff7e2;
  border: 1.5px dashed #f4d9a2;
  border-radius: 15px;
}

.wardrobe-toolbar__info > div {
  display: grid;
  gap: 4px;
}

.wardrobe-toolbar strong {
  color: #5f4d58;
  font-size: 14px;
  font-weight: 800;
}

.wardrobe-toolbar small {
  color: #b08e9c;
  font-size: 10px;
}

.wardrobe-filters {
  display: flex;
  flex-wrap: wrap;
  gap: 9px;
  padding: 14px 0;
  border-bottom: 1.5px dashed #f2d2e1;
}

.wardrobe-filters label {
  display: grid;
  gap: 4px;
  color: #a58694;
  font-size: 9px;
  font-weight: 700;
}

.wardrobe-filters select {
  min-height: 36px;
  padding: 0 10px;
  color: #6d5764;
  font-size: 11px;
  background: #fffdf9;
  border: 1.5px solid #f3cede;
  border-radius: 12px;
}

.wardrobe-filters select:focus {
  border-color: #ff9ec7;
  outline: none;
}

.wardrobe-action-message {
  margin: 10px 0 0;
  padding: 9px 12px;
  color: #3f8f72;
  font-size: 11px;
  background: #e9fbf2;
  border: 1.5px dashed #b9e9d5;
  border-radius: 12px;
}

.wardrobe-action-error,
.wardrobe-error {
  margin-top: 10px;
}

.wardrobe-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  padding-top: 18px;
}

.wardrobe-card {
  display: flex;
  min-width: 0;
  flex-direction: column;
  padding: 12px;
  background: #fffdf9;
  border: 2px dashed #f0cede;
  border-radius: 22px;
  transition: transform 220ms var(--spring), box-shadow 220ms ease;
}

.wardrobe-card:hover {
  transform: translateY(-4px) scale(1.01);
  box-shadow: 0 14px 26px rgba(255, 143, 184, 0.16);
}

.wardrobe-card--skeleton {
  min-height: 260px;
}

.wardrobe-card__skeleton-image {
  width: 100%;
  height: 150px;
  border-radius: 16px;
}

.wardrobe-card__image {
  position: relative;
  width: 100%;
  height: 160px;
  overflow: hidden;
  background: #fff7fb;
  border: 2px solid #fff;
  border-radius: 16px;
  box-shadow: 0 5px 12px rgba(255, 143, 184, 0.12);
}

.wardrobe-favorite {
  position: absolute;
  top: 8px;
  right: 8px;
  display: inline-flex;
  width: 30px;
  height: 30px;
  align-items: center;
  justify-content: center;
  color: #b08e9c;
  background: rgba(255, 253, 249, 0.9);
  border: 1.5px solid #f3cede;
  border-radius: 50%;
  transition: transform 160ms var(--spring), color 160ms ease;
}

.wardrobe-favorite:hover {
  transform: scale(1.08);
}

.wardrobe-favorite--active {
  color: #ffb52e;
  border-color: #ffd98e;
}

.wardrobe-favorite svg {
  width: 16px;
  height: 16px;
}

.wardrobe-card__category {
  position: absolute;
  left: 8px;
  bottom: 8px;
  padding: 3px 10px;
  color: #a95780;
  font-size: 10px;
  font-weight: 800;
  background: rgba(255, 240, 246, 0.94);
  border: 1.5px dashed #f2b3cc;
  border-radius: 99px;
}

.wardrobe-card__body {
  display: flex;
  flex: 1;
  min-width: 0;
  flex-direction: column;
  padding-top: 11px;
}

.wardrobe-card__note {
  min-height: 40px;
}

.wardrobe-card__note p {
  margin: 0;
  color: #6d5764;
  font-size: 12px;
  line-height: 1.65;
  word-break: break-word;
}

.wardrobe-card__note-empty {
  color: #bba4af !important;
  font-size: 11px !important;
}

.wardrobe-note-input {
  width: 100%;
  padding: 8px 10px;
  color: #5f4d58;
  font-size: 12px;
  background: #fffdf9;
  border: 1.5px solid #f3cede;
  border-radius: 10px;
}

.wardrobe-note-input:focus {
  border-color: #ff9ec7;
  outline: none;
}

.wardrobe-note-actions {
  display: flex;
  gap: 7px;
  margin-top: 7px;
}

.wardrobe-icon-button {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 5px 10px;
  color: #9a808d;
  font-size: 10px;
  font-weight: 700;
  background: #fff7fb;
  border: 1.5px dashed #f2b3cc;
  border-radius: 99px;
}

.wardrobe-icon-button svg {
  width: 12px;
  height: 12px;
}

.wardrobe-icon-button--ok {
  color: #3f8f72;
  background: #e9fbf2;
  border-color: #b9e9d5;
}

.wardrobe-card__meta {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-top: 9px;
  color: #b08e9c;
  font-size: 10px;
}

.wardrobe-card__meta svg {
  width: 12px;
  height: 12px;
  color: #d69ab0;
}

.wardrobe-card__actions {
  display: flex;
  gap: 7px;
  margin-top: auto;
  padding-top: 11px;
}

.wardrobe-action-button {
  display: inline-flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  gap: 4px;
  padding: 6px 8px;
  color: #b06b8c;
  font-size: 10px;
  font-weight: 700;
  white-space: nowrap;
  background: #fff0f6;
  border: 1.5px dashed #f2b3cc;
  border-radius: 99px;
  transition: background 160ms ease, transform 160ms var(--spring);
}

.wardrobe-action-button:hover:not(:disabled) {
  background: #ffe4ef;
  transform: translateY(-1px);
}

.wardrobe-action-button svg {
  width: 13px;
  height: 13px;
}

.wardrobe-action-button--danger {
  color: #c0506e;
  background: #fff0f4;
  border-color: #f3b7ce;
}

.wardrobe-action-button:disabled {
  opacity: 0.6;
}

/* 分页样式与识别记录页保持一致 */
.pagination {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  padding: 20px 4px 0;
  border-top: 1.5px dashed #f2d2e1;
}

.pagination__summary {
  color: #a58694;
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
  color: #9a808d;
  font-size: 10px;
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

.pagination__arrow:disabled {
  opacity: 0.35;
}

.pagination__arrow svg {
  width: 15px;
}

.pagination__number--active,
.pagination__number--active:hover {
  color: #fff;
  background: linear-gradient(135deg, #ff9ec7, #ffb98a);
  border-color: #ff9ec7;
  box-shadow: 0 5px 12px rgba(255, 143, 184, 0.25);
}

.pagination__ellipsis {
  width: 22px;
  color: #b08e9c;
  font-size: 11px;
  text-align: center;
}

@media (max-width: 1180px) {
  .wardrobe-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 860px) {
  .wardrobe-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .wardrobe-header__actions {
    width: 100%;
  }

  .wardrobe-header__actions .button {
    flex: 1;
  }

  .wardrobe-panel {
    padding: 0 14px 16px;
  }

  .wardrobe-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 11px;
  }

  .wardrobe-card {
    padding: 9px;
  }

  .wardrobe-card__image {
    height: 130px;
  }

  .pagination {
    align-items: flex-start;
    flex-direction: column;
    gap: 12px;
  }

  .pagination__controls {
    width: 100%;
    justify-content: space-between;
  }
}

@media (max-width: 390px) {
  .wardrobe-grid {
    grid-template-columns: 1fr;
  }

  .wardrobe-card__image {
    height: 180px;
  }
}
</style>
