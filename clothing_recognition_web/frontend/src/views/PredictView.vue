<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  ArrowRight,
  BookOpen,
  Check,
  CheckCircle2,
  CircleAlert,
  CloudUpload,
  FileImage,
  GraduationCap,
  Layers3,
  LoaderCircle,
  RefreshCw,
  ScanLine,
  ScanSearch,
  ShieldCheck,
  Sparkles,
  Trash2,
  X,
  Zap,
} from 'lucide-vue-next'
import { adminApi, getApiError, predictApi } from '../api'
import EmptyState from '../components/EmptyState.vue'
import RecordImage from '../components/RecordImage.vue'
import { isAdmin } from '../stores/auth'
import { formatConfidence, formatFileSize, modeLabel } from '../utils/format'

const router = useRouter()
const mode = ref('ensemble')
const file = ref(null)
const previewUrl = ref('')
const result = ref(null)
const uploading = ref(false)
const uploadProgress = ref(0)
const errorMessage = ref('')
const dragging = ref(false)
const fileInput = ref(null)
const modelStatus = ref(null)
const modelStatusLoading = ref(false)
const modelStatusError = ref('')

const modeOptions = [
  { key: 'teacher', label: '教师模型', en: 'TEACHER', description: '完整模型，稳健精准判断', icon: GraduationCap },
  { key: 'student', label: '学生模型', en: 'STUDENT', description: '轻量架构，快速高效响应', icon: Zap },
  { key: 'ensemble', label: '集成预测', en: 'ENSEMBLE', description: '融合双模型，综合决策', icon: Layers3, recommended: true },
]

const probabilities = computed(() =>
  [...(result.value?.probabilities || [])].sort((a, b) => Number(b.confidence) - Number(a.confidence)),
)

const confidenceRingStyle = computed(() => {
  const score = Math.max(0, Math.min(1, Number(result.value?.confidence || 0)))
  return { background: `conic-gradient(#73877a ${score * 360}deg, #e8ece5 ${score * 360}deg)` }
})

const selectedModel = computed(() =>
  modelStatus.value?.models?.find((item) => item.key === mode.value),
)

function modelFor(key) {
  return modelStatus.value?.models?.find((item) => item.key === key)
}

function formatParameters(value) {
  const number = Number(value)
  if (!Number.isFinite(number)) return String(value)
  if (number >= 1000000) return `${(number / 1000000).toFixed(1)} M`
  if (number >= 1000) return `${(number / 1000).toFixed(1)} K`
  return number.toLocaleString('zh-CN')
}

async function loadModelStatus() {
  modelStatusLoading.value = true
  modelStatusError.value = ''
  try {
    const { data } = await adminApi.modelStatus()
    modelStatus.value = data
  } catch (error) {
    modelStatusError.value = getApiError(error, '模型状态暂时不可用，不影响提交识别')
  } finally {
    modelStatusLoading.value = false
  }
}

function selectMode(key) {
  if (uploading.value || mode.value === key) return
  mode.value = key
  result.value = null
  errorMessage.value = ''
}

function clearPreview() {
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = ''
}

function setFile(selectedFile) {
  if (!selectedFile) return
  const allowedTypes = ['image/jpeg', 'image/png', 'image/webp', 'image/bmp']
  if (!allowedTypes.includes(selectedFile.type)) {
    errorMessage.value = '仅支持 JPG、PNG、WEBP、BMP 图片'
    return
  }
  if (selectedFile.size > 5 * 1024 * 1024) {
    errorMessage.value = '图片大小不能超过 5MB'
    return
  }
  clearPreview()
  file.value = selectedFile
  previewUrl.value = URL.createObjectURL(selectedFile)
  result.value = null
  errorMessage.value = ''
  uploadProgress.value = 0
}

function handleFileChange(event) {
  setFile(event.target.files?.[0])
  event.target.value = ''
}

function handleDrop(event) {
  dragging.value = false
  if (!uploading.value) setFile(event.dataTransfer.files?.[0])
}

function triggerFileSelect() {
  if (!uploading.value) fileInput.value?.click()
}

function removeFile() {
  if (uploading.value) return
  clearPreview()
  file.value = null
  result.value = null
  errorMessage.value = ''
  uploadProgress.value = 0
}

async function submitPrediction() {
  if (!file.value) {
    errorMessage.value = '请先选择一张需要识别的服装图片'
    return
  }

  uploading.value = true
  errorMessage.value = ''
  result.value = null
  uploadProgress.value = 0

  try {
    const { data } = await predictApi.predict(file.value, mode.value, (event) => {
      if (event.total) uploadProgress.value = Math.min(100, Math.round((event.loaded / event.total) * 100))
    })
    result.value = data
    uploadProgress.value = 100
  } catch (error) {
    errorMessage.value = getApiError(error, '识别失败，请更换图片或稍后重试')
  } finally {
    uploading.value = false
  }
}

function viewRecord() {
  if (!result.value?.record_id) return
  router.push({ name: 'record-detail', params: { id: result.value.record_id } })
}

onMounted(loadModelStatus)
onBeforeUnmount(clearPreview)
</script>

<template>
  <div class="page predict-page">
    <header class="page-header">
      <div>
        <span class="eyebrow">DISCOVER YOUR WARDROBE</span>
        <h1>图片识别</h1>
        <p>上传一张服装图片，让 AI 识别品类、评估置信度，并自动归档至你的衣品台账。</p>
      </div>
      <div class="service-state" :class="{ 'service-state--ready': modelStatus?.ready }">
        <span class="status-dot" :class="{ 'status-dot--ready': modelStatus?.ready, 'status-dot--error': modelStatusError }" />
        <div>
          <strong>{{ modelStatusLoading ? '正在检测模型服务' : modelStatus?.ready ? '模型服务已就绪' : modelStatusError ? '模型状态未知' : '模型服务准备中' }}</strong>
          <small v-if="modelStatus?.categories?.length">支持 {{ modelStatus.categories.length }} 个服装类别</small>
          <small v-else>AI RECOGNITION SERVICE</small>
        </div>
      </div>
    </header>

    <section class="mode-panel panel">
      <div class="mode-panel__heading">
        <div><span>01</span><div><strong>选择识别引擎</strong><small>根据精度与速度需求选择合适的模型</small></div></div>
        <button class="icon-button" type="button" title="刷新模型状态" aria-label="刷新模型状态" :disabled="modelStatusLoading" @click="loadModelStatus">
          <RefreshCw :class="{ 'loading-spinner': modelStatusLoading }" />
        </button>
      </div>

      <div class="mode-grid">
        <button
          v-for="option in modeOptions"
          :key="option.key"
          class="mode-card"
          :class="{ 'mode-card--selected': mode === option.key }"
          type="button"
          :aria-pressed="mode === option.key"
          :disabled="uploading"
          @click="selectMode(option.key)"
        >
          <span class="mode-card__icon"><component :is="option.icon" :stroke-width="1.55" /></span>
          <span class="mode-card__content">
            <span class="mode-card__title"><strong>{{ option.label }}</strong><small>{{ option.en }}</small><em v-if="option.recommended">推荐</em></span>
            <span class="mode-card__description">{{ option.description }}</span>
            <span class="mode-card__loaded">
              <i :class="{ ready: modelFor(option.key)?.loaded }" />
              {{ modelFor(option.key)?.loaded ? '模型已加载' : modelStatus ? '模型未加载' : '状态检测中' }}
            </span>
          </span>
          <span class="mode-card__check"><Check /></span>
        </button>
      </div>

      <div v-if="modelStatusError" class="model-status-error" role="status">
        <CircleAlert /><span>{{ modelStatusError }}</span><button type="button" @click="loadModelStatus">重试</button>
      </div>
      <div v-else-if="selectedModel" class="active-model-meta">
        <span><ShieldCheck />当前引擎：{{ selectedModel.label }}</span>
        <span v-if="selectedModel.val_acc !== null && selectedModel.val_acc !== undefined">验证准确率 <strong>{{ formatConfidence(selectedModel.val_acc) }}</strong></span>
        <span v-if="selectedModel.parameters !== null && selectedModel.parameters !== undefined">参数量 <strong>{{ formatParameters(selectedModel.parameters) }}</strong></span>
      </div>
    </section>

    <div class="recognition-grid">
      <section class="upload-panel panel">
        <div class="workspace-heading">
          <div><span>02</span><div><strong>上传服装图片</strong><small>清晰、完整的单品图片有助于精准识别</small></div></div>
          <FileImage />
        </div>

        <input ref="fileInput" class="sr-only" type="file" accept="image/jpeg,image/png,image/webp,image/bmp" @change="handleFileChange" />

        <div
          v-if="!previewUrl"
          class="dropzone"
          :class="{ 'dropzone--dragging': dragging, 'dropzone--disabled': uploading }"
          role="button"
          tabindex="0"
          aria-label="选择或拖放服装图片"
          @click="triggerFileSelect"
          @keydown.enter.prevent="triggerFileSelect"
          @keydown.space.prevent="triggerFileSelect"
          @dragenter.prevent="dragging = true"
          @dragover.prevent="dragging = true"
          @dragleave.prevent="dragging = false"
          @drop.prevent="handleDrop"
        >
          <span class="dropzone__illustration"><CloudUpload :stroke-width="1.25" /><i /><i /></span>
          <h3>将服装图片拖放到这里</h3>
          <p>或从本地文件中选择一张图片</p>
          <span class="button button--secondary"><ScanLine />选择图片</span>
          <small>支持 JPG、PNG、WEBP、BMP，单张不超过 5MB</small>
        </div>

        <div v-else class="upload-preview">
          <div class="upload-preview__image">
            <img :src="previewUrl" alt="待识别服装本地预览" />
            <span class="upload-preview__tag">本地预览 · 尚未归档</span>
          </div>
          <div class="upload-preview__meta">
            <span><FileImage /></span>
            <div><strong :title="file?.name">{{ file?.name }}</strong><small>{{ formatFileSize(file?.size) }} · 图片已准备就绪</small></div>
            <button class="icon-button" type="button" title="移除图片" aria-label="移除图片" :disabled="uploading" @click="removeFile">
              <X />
            </button>
          </div>
        </div>

        <div v-if="uploading" class="upload-progress" role="progressbar" aria-label="图片上传与识别进度" aria-valuemin="0" aria-valuemax="100" :aria-valuenow="uploadProgress">
          <div><span>{{ uploadProgress >= 100 ? '上传完成，模型正在分析…' : '正在上传并分析图片…' }}</span><strong>{{ uploadProgress }}%</strong></div>
          <span class="upload-progress__track"><i :style="{ width: `${Math.max(uploadProgress, 3)}%` }" /></span>
        </div>

        <div v-if="errorMessage" class="inline-alert prediction-error" role="alert">
          <CircleAlert /><span>{{ errorMessage }}</span>
        </div>

        <div class="upload-actions">
          <button class="button button--ghost" type="button" :disabled="!file || uploading" @click="removeFile"><Trash2 />清除图片</button>
          <button class="button button--primary predict-button" type="button" :disabled="!file || uploading" @click="submitPrediction">
            <LoaderCircle v-if="uploading" class="loading-spinner" />
            <Sparkles v-else />
            {{ uploading ? '正在识别…' : '开始智能识别' }}
          </button>
        </div>
      </section>

      <section class="result-panel panel" :class="{ 'result-panel--filled': result }">
        <div class="workspace-heading">
          <div><span>03</span><div><strong>识别结果</strong><small>模型判断与各类别概率分布</small></div></div>
          <span v-if="result" class="badge"><CheckCircle2 />已完成</span>
          <ScanSearch v-else />
        </div>

        <div v-if="uploading" class="analyzing-state">
          <div class="analyzing-state__visual">
            <span /><span /><ScanSearch :stroke-width="1.15" />
          </div>
          <h3>正在解读这件单品</h3>
          <p>{{ modeLabel(mode) }}正在分析服装轮廓与特征，<br />识别结果很快就会呈现。</p>
          <div class="analyzing-dots"><i /><i /><i /></div>
        </div>

        <EmptyState
          v-else-if="!result"
          :icon="ScanSearch"
          title="等待一次新的发现"
          description="上传图片并选择模型后，识别类别、置信度与概率分布将在这里呈现。"
        >
          <div class="result-tips"><span><Check />清晰展示服装主体</span><span><Check />避免复杂背景遮挡</span></div>
        </EmptyState>

        <div v-else class="recognition-result">
          <div class="result-hero">
            <RecordImage :src="result.image_url" :alt="`${result.category}识别图片`" contain eager class="result-hero__image" />
            <div class="result-hero__category">
              <span class="result-hero__eyebrow">RECOGNIZED AS</span>
              <h2>{{ result.category }}</h2>
              <p>{{ result.category_en || 'WARDROBE ITEM' }}</p>
              <span class="badge"><Layers3 />{{ modeLabel(result.mode || mode) }}</span>
            </div>
            <div class="confidence-ring" :style="confidenceRingStyle">
              <div><strong>{{ formatConfidence(result.confidence) }}</strong><span>置信度</span></div>
            </div>
          </div>

          <div v-if="result.introduce" class="result-introduce">
            <span class="result-introduce__icon"><BookOpen :stroke-width="1.5" /></span>
            <div>
              <div class="result-introduce__heading"><strong>品类介绍</strong><small>CATEGORY NOTES</small></div>
              <p>{{ result.introduce }}</p>
            </div>
          </div>

          <div v-if="result.message" class="result-message"><Sparkles /><p>{{ result.message }}</p></div>

          <div v-if="probabilities.length" class="result-probabilities">
            <div class="result-probabilities__heading"><strong>各类别概率</strong><span>PROBABILITY DISTRIBUTION</span></div>
            <div class="probability-list">
              <div v-for="item in probabilities" :key="item.category" class="probability-item">
                <div class="probability-item__head"><span>{{ item.category }}</span><strong>{{ formatConfidence(item.confidence, 2) }}</strong></div>
                <div class="probability-track"><span :style="{ width: `${Math.max(0, Math.min(100, Number(item.confidence || 0) * 100))}%` }" /></div>
              </div>
            </div>
          </div>

          <div v-if="isAdmin" class="result-actions">
            <button class="button button--secondary" type="button" @click="router.push({ name: 'records' })">查看全部记录</button>
            <button class="button button--primary" type="button" :disabled="!result.record_id" @click="viewRecord">查看识别详情<ArrowRight /></button>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.service-state {
  display: flex;
  min-width: 205px;
  align-items: center;
  gap: 12px;
  padding: 13px 16px;
  background: rgba(255, 255, 255, 0.7);
  border: 1px solid var(--line);
  border-radius: 13px;
}

.service-state > div {
  display: grid;
  gap: 4px;
}

.service-state strong {
  color: #5e6961;
  font-size: 11px;
  font-weight: 600;
}

.service-state small {
  color: #969e96;
  font-size: 8px;
  letter-spacing: 0.06em;
}

.service-state--ready {
  background: #f0f4ed;
  border-color: #dfe8dc;
}

.mode-panel {
  padding: 21px 22px 17px;
}

.mode-panel__heading,
.mode-panel__heading > div,
.workspace-heading,
.workspace-heading > div {
  display: flex;
  align-items: center;
}

.mode-panel__heading {
  justify-content: space-between;
  margin-bottom: 18px;
}

.mode-panel__heading > div,
.workspace-heading > div {
  gap: 12px;
}

.mode-panel__heading > div > span,
.workspace-heading > div > span {
  display: inline-flex;
  width: 31px;
  height: 31px;
  align-items: center;
  justify-content: center;
  color: #8c9a8f;
  font-family: Georgia, serif;
  font-size: 11px;
  background: #eff2ec;
  border-radius: 9px;
}

.mode-panel__heading > div > div,
.workspace-heading > div > div {
  display: grid;
  gap: 4px;
}

.mode-panel__heading strong,
.workspace-heading strong {
  color: #3e4b42;
  font-size: 13px;
  font-weight: 600;
}

.mode-panel__heading small,
.workspace-heading small {
  color: #989f98;
  font-size: 9px;
}

.mode-panel__heading .icon-button {
  width: 34px;
  height: 34px;
}

.mode-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.mode-card {
  position: relative;
  display: flex;
  min-width: 0;
  align-items: flex-start;
  gap: 12px;
  padding: 16px;
  text-align: left;
  background: #fafbf8;
  border: 1px solid #e5e9e2;
  border-radius: 13px;
  transition: border-color 160ms ease, background 160ms ease, box-shadow 160ms ease;
}

.mode-card:hover:not(:disabled) {
  background: #f5f7f2;
  border-color: #bac8bb;
}

.mode-card--selected {
  background: #f0f4ed;
  border-color: #819686;
  box-shadow: inset 0 0 0 1px rgba(115, 135, 122, 0.12);
}

.mode-card__icon {
  display: inline-flex;
  width: 38px;
  height: 38px;
  flex: 0 0 auto;
  align-items: center;
  justify-content: center;
  color: #768a79;
  background: #edf1ea;
  border-radius: 10px;
}

.mode-card--selected .mode-card__icon {
  color: #fff;
  background: #6e8374;
}

.mode-card__icon svg {
  width: 19px;
}

.mode-card__content {
  display: grid;
  min-width: 0;
  flex: 1;
  gap: 6px;
}

.mode-card__title {
  display: flex;
  align-items: center;
  gap: 7px;
}

.mode-card__title strong {
  color: #405047;
  font-size: 12px;
  font-weight: 600;
}

.mode-card__title small {
  color: #a1a9a1;
  font-size: 7px;
  letter-spacing: 0.08em;
}

.mode-card__title em {
  padding: 3px 5px;
  color: #a36e50;
  font-size: 7px;
  font-style: normal;
  background: #f2e5dc;
  border-radius: 4px;
}

.mode-card__description {
  overflow: hidden;
  color: #8b948c;
  font-size: 9px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mode-card__loaded {
  display: flex;
  align-items: center;
  gap: 5px;
  color: #9aa29b;
  font-size: 8px;
}

.mode-card__loaded i {
  width: 5px;
  height: 5px;
  background: #b6bcb5;
  border-radius: 50%;
}

.mode-card__loaded i.ready {
  background: #72a17c;
}

.mode-card__check {
  position: absolute;
  top: 10px;
  right: 10px;
  display: none;
  width: 17px;
  height: 17px;
  align-items: center;
  justify-content: center;
  color: #fff;
  background: #718777;
  border-radius: 50%;
}

.mode-card__check svg {
  width: 11px;
}

.mode-card--selected .mode-card__check {
  display: inline-flex;
}

.model-status-error,
.active-model-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 13px;
  padding-top: 13px;
  color: #8e968e;
  font-size: 9px;
  border-top: 1px solid #edf0ea;
}

.model-status-error {
  color: #a87556;
}

.model-status-error svg,
.active-model-meta svg {
  width: 13px;
  height: 13px;
}

.model-status-error button {
  margin-left: auto;
  padding: 0;
  color: #8a654d;
  font-size: 9px;
  background: none;
  border: 0;
  text-decoration: underline;
}

.active-model-meta {
  gap: 22px;
}

.active-model-meta span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.active-model-meta strong {
  color: #627469;
  font-weight: 600;
}

.recognition-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  align-items: start;
  gap: 17px;
  margin-top: 17px;
}

.upload-panel,
.result-panel {
  min-width: 0;
  padding: 21px 22px;
}

.workspace-heading {
  justify-content: space-between;
  margin-bottom: 20px;
}

.workspace-heading > svg {
  width: 20px;
  color: #9aa79c;
}

.workspace-heading .badge {
  color: #53715c;
  background: #ebf2e9;
}

.dropzone {
  display: flex;
  min-height: 365px;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  padding: 32px 20px;
  text-align: center;
  background: #fafbf8;
  border: 1px dashed #cbd4c8;
  border-radius: 15px;
  transition: background 160ms ease, border-color 160ms ease;
}

.dropzone:hover,
.dropzone--dragging {
  background: #f0f5ed;
  border-color: #758c7b;
}

.dropzone--disabled {
  pointer-events: none;
}

.dropzone__illustration {
  position: relative;
  display: inline-flex;
  width: 82px;
  height: 82px;
  align-items: center;
  justify-content: center;
  margin-bottom: 21px;
  color: #748b79;
  background: #eaf0e7;
  border: 1px solid #dde6da;
  border-radius: 27px 18px 27px 18px;
}

.dropzone__illustration svg {
  width: 36px;
  height: 36px;
}

.dropzone__illustration i {
  position: absolute;
  width: 8px;
  height: 8px;
  background: #c7a88d;
  border-radius: 50%;
}

.dropzone__illustration i:first-of-type { top: 4px; right: -12px; }
.dropzone__illustration i:last-of-type { bottom: 5px; left: -13px; width: 5px; height: 5px; }

.dropzone h3 {
  margin: 0 0 8px;
  color: #4b5a50;
  font-family: "Songti SC", "STSong", serif;
  font-size: 17px;
  font-weight: 600;
}

.dropzone p {
  margin: 0 0 20px;
  color: #949d95;
  font-size: 11px;
}

.dropzone > small {
  margin-top: 17px;
  color: #a2aaa3;
  font-size: 9px;
}

.upload-preview__image {
  position: relative;
  display: flex;
  height: 310px;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background:
    linear-gradient(45deg, #f0f2ed 25%, transparent 25%, transparent 75%, #f0f2ed 75%),
    linear-gradient(45deg, #f0f2ed 25%, #f7f8f5 25%, #f7f8f5 75%, #f0f2ed 75%);
  background-position: 0 0, 12px 12px;
  background-size: 24px 24px;
  border: 1px solid #e3e8df;
  border-radius: 14px;
}

.upload-preview__image img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.upload-preview__tag {
  position: absolute;
  bottom: 12px;
  left: 12px;
  padding: 6px 9px;
  color: #5e6f63;
  font-size: 8px;
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid rgba(220, 226, 217, 0.8);
  border-radius: 7px;
  backdrop-filter: blur(7px);
}

.upload-preview__meta {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 4px 0;
}

.upload-preview__meta > span {
  display: inline-flex;
  width: 34px;
  height: 34px;
  flex: 0 0 auto;
  align-items: center;
  justify-content: center;
  color: #778b7c;
  background: #edf1ea;
  border-radius: 9px;
}

.upload-preview__meta > span svg {
  width: 16px;
}

.upload-preview__meta > div {
  display: grid;
  min-width: 0;
  flex: 1;
  gap: 4px;
}

.upload-preview__meta strong {
  overflow: hidden;
  color: #59665d;
  font-size: 10px;
  font-weight: 550;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.upload-preview__meta small {
  color: #9ba39b;
  font-size: 8px;
}

.upload-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 18px;
}

.predict-button {
  min-width: 160px;
}

.upload-progress {
  margin-top: 16px;
  padding: 13px 14px;
  background: #f3f6f0;
  border-radius: 10px;
}

.upload-progress > div {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 9px;
  color: #758178;
  font-size: 9px;
}

.upload-progress > div strong {
  color: #5d7264;
  font-size: 10px;
  font-variant-numeric: tabular-nums;
}

.upload-progress__track {
  display: block;
  height: 5px;
  overflow: hidden;
  background: #dfe6dc;
  border-radius: 99px;
}

.upload-progress__track i {
  display: block;
  height: 100%;
  background: linear-gradient(90deg, #758c7a, #b7c5b5);
  border-radius: inherit;
  transition: width 200ms ease;
}

.prediction-error {
  margin-top: 15px;
}

.result-panel {
  min-height: 527px;
}

.analyzing-state {
  display: flex;
  min-height: 395px;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  text-align: center;
}

.analyzing-state__visual {
  position: relative;
  display: flex;
  width: 118px;
  height: 118px;
  align-items: center;
  justify-content: center;
  margin-bottom: 25px;
  color: #6e8474;
  background: #eef3eb;
  border-radius: 50%;
}

.analyzing-state__visual > span {
  position: absolute;
  inset: -10px;
  border: 1px solid #dfe7dc;
  border-radius: 50%;
  animation: breathe 2s ease-in-out infinite;
}

.analyzing-state__visual > span:nth-child(2) {
  inset: -22px;
  border-color: #ebeee7;
  animation-delay: 400ms;
}

.analyzing-state__visual svg {
  width: 48px;
  height: 48px;
}

.analyzing-state h3 {
  margin: 0 0 10px;
  color: #435248;
  font-family: "Songti SC", "STSong", serif;
  font-size: 19px;
  font-weight: 600;
}

.analyzing-state p {
  margin: 0;
  color: #939c94;
  font-size: 11px;
  line-height: 1.9;
}

.analyzing-dots {
  display: flex;
  gap: 6px;
  margin-top: 22px;
}

.analyzing-dots i {
  width: 5px;
  height: 5px;
  background: #8da091;
  border-radius: 50%;
  animation: dot 1.2s ease-in-out infinite;
}

.analyzing-dots i:nth-child(2) { animation-delay: 160ms; }
.analyzing-dots i:nth-child(3) { animation-delay: 320ms; }

.result-tips {
  display: flex;
  gap: 15px;
  margin-top: 20px;
  color: #7e8d82;
  font-size: 9px;
}

.result-tips span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.result-tips svg {
  width: 11px;
}

.result-hero {
  display: grid;
  grid-template-columns: 104px minmax(0, 1fr) 96px;
  align-items: center;
  gap: 18px;
  padding: 16px;
  background: linear-gradient(135deg, #f1f4ed, #f8f8f4);
  border: 1px solid #e4e9e0;
  border-radius: 15px;
}

.result-hero__image {
  width: 104px;
  height: 126px;
  border: 1px solid #e0e5dd;
  border-radius: 11px;
}

.result-hero__category {
  min-width: 0;
}

.result-hero__eyebrow {
  color: #9ba59c;
  font-size: 7px;
  font-weight: 700;
  letter-spacing: 0.15em;
}

.result-hero__category h2 {
  overflow: hidden;
  margin: 7px 0 5px;
  color: #33453a;
  font-family: "Songti SC", "STSong", serif;
  font-size: 27px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.result-hero__category p {
  overflow: hidden;
  margin: 0 0 13px;
  color: #909b92;
  font-size: 8px;
  letter-spacing: 0.12em;
  text-overflow: ellipsis;
  text-transform: uppercase;
  white-space: nowrap;
}

.confidence-ring {
  display: flex;
  width: 91px;
  height: 91px;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
}

.confidence-ring > div {
  display: flex;
  width: 75px;
  height: 75px;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  gap: 4px;
  background: #f7f8f4;
  border-radius: 50%;
}

.confidence-ring strong {
  color: #42564a;
  font-family: Georgia, serif;
  font-size: 17px;
  font-weight: 500;
}

.confidence-ring span {
  color: #919c92;
  font-size: 8px;
}

.result-introduce {
  display: flex;
  align-items: flex-start;
  gap: 11px;
  margin-top: 14px;
  padding: 13px 14px;
  background: #f4f7f1;
  border: 1px solid #e4eae0;
  border-radius: 11px;
}

.result-introduce__icon {
  display: inline-flex;
  width: 31px;
  height: 31px;
  flex: 0 0 auto;
  align-items: center;
  justify-content: center;
  color: #5d7665;
  background: #e7efe4;
  border-radius: 9px;
}

.result-introduce__icon svg {
  width: 16px;
}

.result-introduce > div {
  min-width: 0;
}

.result-introduce__heading {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin-bottom: 5px;
}

.result-introduce__heading strong {
  color: #4b594f;
  font-size: 11px;
  font-weight: 600;
}

.result-introduce__heading small {
  color: #a3aaa3;
  font-size: 7px;
  letter-spacing: 0.11em;
}

.result-introduce p {
  margin: 0;
  color: #66766b;
  font-size: 10px;
  line-height: 1.8;
}

.result-message {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  margin-top: 14px;
  padding: 12px 13px;
  color: #66766b;
  background: #f6f3ed;
  border: 1px solid #ece5da;
  border-radius: 10px;
}

.result-message svg {
  width: 15px;
  flex: 0 0 auto;
  margin-top: 2px;
  color: #ac8263;
}

.result-message p {
  margin: 0;
  font-size: 10px;
  line-height: 1.7;
}

.result-probabilities {
  margin-top: 21px;
}

.result-probabilities__heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 17px;
}

.result-probabilities__heading strong {
  color: #4b594f;
  font-size: 12px;
  font-weight: 600;
}

.result-probabilities__heading span {
  color: #a3aaa3;
  font-size: 7px;
  letter-spacing: 0.11em;
}

.result-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 24px;
  padding-top: 17px;
  border-top: 1px solid #edf0ea;
}

@keyframes breathe {
  0%, 100% { opacity: 0.45; transform: scale(0.96); }
  50% { opacity: 1; transform: scale(1.04); }
}

@keyframes dot {
  0%, 100% { opacity: 0.3; transform: translateY(0); }
  50% { opacity: 1; transform: translateY(-4px); }
}

@media (max-width: 1180px) {
  .recognition-grid { grid-template-columns: 1fr; }
  .result-panel { min-height: auto; }
  .dropzone { min-height: 320px; }
}

@media (max-width: 760px) {
  .service-state { width: 100%; }
  .mode-grid { grid-template-columns: 1fr; }
  .mode-card { align-items: center; }
  .mode-card__description { white-space: normal; }
  .active-model-meta { flex-wrap: wrap; gap: 10px 18px; }
}

@media (max-width: 640px) {
  .mode-panel,
  .upload-panel,
  .result-panel { padding: 17px 15px; }
  .mode-panel__heading small,
  .workspace-heading small { line-height: 1.5; }
  .dropzone { min-height: 300px; padding-inline: 15px; }
  .upload-preview__image { height: 280px; }
  .upload-actions { align-items: stretch; flex-direction: column-reverse; }
  .upload-actions .button { width: 100%; }
  .result-hero { grid-template-columns: 82px minmax(0, 1fr); gap: 13px; padding: 13px; }
  .result-hero__image { width: 82px; height: 105px; }
  .confidence-ring { grid-column: 1 / -1; width: 100%; height: auto; padding: 12px; background: none !important; border-top: 1px solid #e1e7de; border-radius: 0; }
  .confidence-ring > div { width: 100%; height: auto; flex-direction: row; justify-content: space-between; padding: 0 3px; background: none; border-radius: 0; }
  .confidence-ring strong { font-size: 21px; }
  .result-actions { align-items: stretch; flex-direction: column; }
  .result-actions .button { width: 100%; }
  .result-probabilities__heading span { display: none; }
  .result-tips { align-items: center; flex-direction: column; gap: 8px; }
}
</style>
