<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowLeft,
  ArrowRight,
  CalendarDays,
  CheckCircle2,
  Clock3,
  FileImage,
  Hash,
  ScanLine,
} from 'lucide-vue-next'
import { getApiError, recordsApi } from '../api'
import ErrorState from '../components/ErrorState.vue'
import RecordImage from '../components/RecordImage.vue'
import { confidenceLevel, formatConfidence, formatDateTime, modeLabel } from '../utils/format'

const route = useRoute()
const router = useRouter()
const record = ref(null)
const loading = ref(true)
const errorMessage = ref('')

const probabilities = computed(() =>
  [...(record.value?.probabilities || [])].sort((a, b) => Number(b.confidence) - Number(a.confidence)),
)

async function loadDetail() {
  if (!route.params.id) return
  loading.value = true
  errorMessage.value = ''
  record.value = null
  try {
    const { data } = await recordsApi.detail(route.params.id)
    record.value = data
  } catch (error) {
    errorMessage.value = getApiError(error, '识别详情加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

watch(() => route.params.id, loadDetail, { immediate: true })
</script>

<template>
  <div class="page detail-page">
    <header class="page-header detail-header">
      <div>
        <button class="back-link" type="button" @click="router.push({ name: 'records' })"><ArrowLeft />返回识别记录</button>
        <span class="eyebrow">MY LITTLE ARCHIVE</span>
        <h1><span class="emoji-icon title-emoji">👜</span>识别详情</h1>
        <p>翻开小侦探的档案，看看这次认出了什么衣服吧！</p>
      </div>
      <RouterLink class="button button--primary" :to="{ name: 'predict' }"><ScanLine />再次识别</RouterLink>
    </header>

    <section v-if="loading" class="detail-skeleton panel" aria-label="详情加载中">
      <div class="skeleton detail-skeleton__image" />
      <div class="detail-skeleton__content">
        <div class="skeleton" style="width: 90px; height: 12px" />
        <div class="skeleton" style="width: 55%; height: 38px; margin-top: 18px" />
        <div class="skeleton" style="width: 35%; height: 12px; margin-top: 13px" />
        <div v-for="index in 4" :key="index" class="skeleton" style="width: 100%; height: 46px; margin-top: 20px" />
      </div>
    </section>

    <section v-else-if="errorMessage" class="panel">
      <ErrorState title="无法打开这条识别档案" :description="errorMessage" @retry="loadDetail">
      </ErrorState>
      <div class="detail-error__back"><button class="button button--ghost" type="button" @click="router.push({ name: 'records' })"><ArrowLeft />返回记录列表</button></div>
    </section>

    <article v-else-if="record" class="detail-panel panel">
      <header class="detail-panel__header">
        <div><span class="detail-panel__icon"><span class="emoji-icon">📖</span></span><div><strong>识别小档案 #{{ record.id }}</strong><small>本次识别已自动归入小侦探档案</small></div></div>
        <span class="badge"><span class="emoji-icon">🎀</span>{{ modeLabel(record.mode) }}</span>
      </header>

      <div class="detail-layout">
        <div class="detail-image-column">
          <div class="detail-image"><RecordImage :src="record.image_url" :alt="`${record.category}识别原图`" contain eager /></div>
          <div class="detail-image-caption"><FileImage /><span>识别原图</span><small>ARCHIVED IMAGE</small></div>
        </div>

        <div class="detail-content">
          <section class="detail-result">
            <div class="detail-result__main">
              <span class="detail-result__eyebrow">RECOGNIZED CATEGORY</span>
              <h2>{{ record.category }}</h2>
              <p>{{ record.category_en || 'WARDROBE ITEM' }}</p>
            </div>
            <div class="detail-confidence">
              <span>模型置信度</span>
              <strong :class="`confidence-text--${confidenceLevel(record.confidence)}`">{{ formatConfidence(record.confidence) }}</strong>
              <small>CONFIDENCE SCORE</small>
            </div>
          </section>

          <dl class="detail-meta">
            <div><dt><Hash />记录编号</dt><dd>#{{ record.id }}</dd></div>
            <div><dt><span class="emoji-icon">🎀</span>识别模式</dt><dd>{{ modeLabel(record.mode) }}</dd></div>
            <div><dt><CalendarDays />识别时间</dt><dd>{{ formatDateTime(record.created_at) }}</dd></div>
            <div><dt><span class="emoji-icon">✅</span>归档状态</dt><dd class="archived-text"><CheckCircle2 />已归档</dd></div>
          </dl>

          <div v-if="record.message" class="detail-message"><span class="emoji-icon">✨</span><div><strong>小侦探的悄悄话</strong><p>{{ record.message }}</p></div></div>

          <section v-if="probabilities.length" class="detail-probabilities">
            <div class="detail-section-heading"><div><strong>各类别概率</strong><small>模型对各个服装类别的判断分布</small></div><span>{{ probabilities.length }} 类</span></div>
            <div class="probability-list">
              <div v-for="(item, index) in probabilities" :key="item.category" class="probability-item">
                <div class="probability-item__head"><span><i>{{ String(index + 1).padStart(2, '0') }}</i>{{ item.category }}</span><strong>{{ formatConfidence(item.confidence, 2) }}</strong></div>
                <div class="probability-track"><span :style="{ width: `${Math.max(0, Math.min(100, Number(item.confidence || 0) * 100))}%` }" /></div>
              </div>
            </div>
          </section>

          <div class="detail-actions">
            <button class="button button--ghost" type="button" @click="router.push({ name: 'records' })"><ArrowLeft />返回台账</button>
            <RouterLink class="button button--secondary" :to="{ name: 'predict' }">识别下一件<ArrowRight /></RouterLink>
          </div>
        </div>
      </div>

      <footer class="detail-panel__footer"><Clock3 /><span>记录创建于 {{ formatDateTime(record.created_at) }}</span><span>Q-TAN DETECTIVE · CUTE ARCHIVE</span></footer>
    </article>
  </div>
</template>

<style scoped>
.detail-header > div:first-child {
  position: relative;
}

.back-link {
  display: flex;
  align-items: center;
  gap: 5px;
  margin: 0 0 18px;
  padding: 0;
  color: #7f8a81;
  font-size: 10px;
  background: none;
  border: 0;
}

.back-link:hover {
  color: var(--forest);
}

.back-link svg {
  width: 14px;
}

.detail-skeleton {
  display: grid;
  grid-template-columns: minmax(300px, 0.9fr) minmax(380px, 1.1fr);
  gap: 35px;
  padding: 28px;
}

.detail-skeleton__image {
  height: 570px;
  border-radius: 15px;
}

.detail-skeleton__content {
  padding: 25px 0;
}

.detail-error__back {
  padding: 0 20px 24px;
  text-align: center;
}

.detail-panel {
  overflow: hidden;
}

.detail-panel__header,
.detail-panel__header > div {
  display: flex;
  align-items: center;
}

.detail-panel__header {
  min-height: 75px;
  justify-content: space-between;
  gap: 15px;
  padding: 15px 25px;
  border-bottom: 1px solid #e8ece5;
}

.detail-panel__header > div {
  gap: 11px;
}

.detail-panel__icon {
  display: inline-flex;
  width: 36px;
  height: 36px;
  align-items: center;
  justify-content: center;
  color: #5f7a68;
  background: #ebf2e9;
  border-radius: 10px;
}

.detail-panel__icon svg {
  width: 18px;
}

.detail-panel__header > div > div {
  display: grid;
  gap: 4px;
}

.detail-panel__header strong {
  color: #425047;
  font-size: 12px;
  font-weight: 600;
}

.detail-panel__header small {
  color: #98a098;
  font-size: 9px;
}

.detail-layout {
  display: grid;
  grid-template-columns: minmax(300px, 0.88fr) minmax(390px, 1.12fr);
  gap: 34px;
  padding: 27px;
}

.detail-image-column {
  min-width: 0;
}

.detail-image {
  height: 545px;
  overflow: hidden;
  background: #f0f2ed;
  border: 1px solid #e1e6de;
  border-radius: 15px;
}

.detail-image-caption {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 12px 4px 0;
  color: #7d8980;
  font-size: 9px;
}

.detail-image-caption svg {
  width: 13px;
}

.detail-image-caption small {
  margin-left: auto;
  color: #a5aca5;
  font-size: 7px;
  letter-spacing: 0.13em;
}

.detail-content {
  min-width: 0;
  padding: 5px 4px 0 0;
}

.detail-result {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding-bottom: 22px;
  border-bottom: 1px solid #e7ebe4;
}

.detail-result__main {
  min-width: 0;
}

.detail-result__eyebrow {
  color: #9ba49c;
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.14em;
}

.detail-result h2 {
  overflow: hidden;
  margin: 9px 0 6px;
  color: #33463a;
  font-family: "Songti SC", "STSong", serif;
  font-size: 34px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.detail-result p {
  overflow: hidden;
  margin: 0;
  color: #929d94;
  font-size: 9px;
  letter-spacing: 0.12em;
  text-overflow: ellipsis;
  text-transform: uppercase;
  white-space: nowrap;
}

.detail-confidence {
  display: flex;
  min-width: 120px;
  align-items: flex-end;
  flex-direction: column;
  gap: 5px;
}

.detail-confidence > span {
  color: #8b958d;
  font-size: 9px;
}

.detail-confidence strong {
  font-family: Georgia, serif;
  font-size: 32px;
  font-weight: 500;
}

.confidence-text--high { color: #52745d; }
.confidence-text--medium { color: #a37842; }
.confidence-text--low { color: #aa5d54; }

.detail-confidence small {
  color: #a5aca5;
  font-size: 7px;
  letter-spacing: 0.09em;
}

.detail-meta {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 22px;
  margin: 0;
  padding: 12px 0;
  border-bottom: 1px solid #e7ebe4;
}

.detail-meta > div {
  display: flex;
  min-width: 0;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 0;
}

.detail-meta dt {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: #8b958d;
  font-size: 9px;
  white-space: nowrap;
}

.detail-meta dt svg {
  width: 13px;
}

.detail-meta dd {
  overflow: hidden;
  margin: 0;
  color: #56645a;
  font-size: 10px;
  font-weight: 550;
  text-align: right;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.archived-text {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #5b7a65 !important;
}

.archived-text svg {
  width: 12px;
}

.detail-message {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin-top: 18px;
  padding: 14px;
  color: #a37b5e;
  background: #f8f4ee;
  border: 1px solid #eee6dc;
  border-radius: 11px;
}

.detail-message > svg {
  width: 17px;
  flex: 0 0 auto;
  margin-top: 1px;
}

.detail-message strong {
  color: #796754;
  font-size: 10px;
  font-weight: 600;
}

.detail-message p {
  margin: 5px 0 0;
  color: #8c7b68;
  font-size: 10px;
  line-height: 1.7;
}

.detail-probabilities {
  margin-top: 22px;
}

.detail-section-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 18px;
}

.detail-section-heading > div {
  display: grid;
  gap: 4px;
}

.detail-section-heading strong {
  color: #4b5a50;
  font-size: 12px;
  font-weight: 600;
}

.detail-section-heading small {
  color: #9aa29a;
  font-size: 8px;
}

.detail-section-heading > span {
  color: #9da59e;
  font-size: 9px;
}

.probability-item__head i {
  margin-right: 8px;
  color: #a4aca5;
  font-family: Georgia, serif;
  font-size: 8px;
  font-style: normal;
}

.detail-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 25px;
  padding-top: 18px;
  border-top: 1px solid #e8ece5;
}

.detail-panel__footer {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 14px 26px;
  color: #99a199;
  font-size: 8px;
  background: #fafbf8;
  border-top: 1px solid #e8ece5;
}

.detail-panel__footer svg {
  width: 12px;
}

.detail-panel__footer span:last-child {
  margin-left: auto;
  font-size: 7px;
  letter-spacing: 0.1em;
}

@media (max-width: 1100px) {
  .detail-layout { grid-template-columns: minmax(260px, 0.75fr) minmax(350px, 1.25fr); gap: 24px; }
  .detail-image { height: 510px; }
}

@media (max-width: 900px) {
  .detail-skeleton,
  .detail-layout { grid-template-columns: 1fr; }
  .detail-skeleton__image { height: 450px; }
  .detail-image { height: min(65vh, 520px); }
  .detail-content { padding: 0; }
}

@media (max-width: 640px) {
  .detail-header .back-link { margin-bottom: 16px; }
  .detail-panel__header { padding: 14px 16px; }
  .detail-panel__header small { display: none; }
  .detail-layout { gap: 23px; padding: 16px; }
  .detail-image { height: 390px; }
  .detail-result h2 { font-size: 30px; }
  .detail-confidence { min-width: 95px; }
  .detail-confidence strong { font-size: 28px; }
  .detail-meta { grid-template-columns: 1fr; }
  .detail-meta > div { padding: 10px 0; }
  .detail-actions { align-items: stretch; flex-direction: column; }
  .detail-actions .button { width: 100%; }
  .detail-panel__footer { padding: 13px 16px; }
  .detail-panel__footer span:last-child { display: none; }
  .detail-skeleton { padding: 16px; }
  .detail-skeleton__image { height: 360px; }
}

@media (max-width: 380px) {
  .detail-result { align-items: flex-start; flex-direction: column; }
  .detail-confidence { align-items: flex-start; }
  .detail-image { height: 330px; }
}

/* Monochrome editorial theme */
.back-link {
  color: #8e9095;
}

.back-link:hover {
  color: #f1f0ec;
}

.detail-panel__header {
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

.detail-panel__icon {
  color: #c7bfb2;
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 50%;
}

.detail-panel__header strong {
  color: #f1f0ec;
  font-weight: 500;
}

.detail-panel__header small {
  color: #7f8186;
}

.detail-image {
  background: #101113;
  border-color: rgba(255, 255, 255, 0.1);
  border-radius: 2px;
}

.detail-skeleton__image {
  border-radius: 2px;
}

.detail-image-caption {
  color: #8e9095;
}

.detail-image-caption small {
  color: #6f7176;
}

.detail-result {
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

.detail-result__eyebrow {
  color: #6f7176;
}

.detail-result h2 {
  color: #f1f0ec;
  font-weight: 400;
}

.detail-result p {
  color: #7f8186;
}

.detail-confidence > span {
  color: #7f8186;
}

.detail-confidence small {
  color: #6f7176;
}

.confidence-text--high { color: #f1f0ec; }
.confidence-text--medium { color: #c7bfb2; }
.confidence-text--low { color: #c98b84; }

.detail-meta {
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

.detail-meta dt {
  color: #7f8186;
}

.detail-meta dd {
  color: #d8d7d2;
  font-weight: 400;
}

.archived-text {
  color: #c7bfb2 !important;
}

.detail-message {
  color: #c7bfb2;
  background: #101113;
  border-color: rgba(255, 255, 255, 0.08);
  border-radius: 2px;
}

.detail-message strong {
  color: #e6e5e0;
  font-weight: 500;
}

.detail-message p {
  color: #a8a9ad;
}

.detail-section-heading strong {
  color: #f1f0ec;
  font-weight: 500;
}

.detail-section-heading small,
.detail-section-heading > span {
  color: #7f8186;
}

.detail-actions {
  border-top-color: rgba(255, 255, 255, 0.08);
}

.detail-panel__footer {
  color: #7f8186;
  background: #101113;
  border-top-color: rgba(255, 255, 255, 0.08);
}

.probability-item__head i {
  color: #6f7176;
}

/* Q版卡通涂鸦主题 */
.title-emoji {
  margin-right: 8px;
  font-size: 0.82em;
  vertical-align: -0.06em;
}

.back-link {
  color: #a58694;
}

.back-link:hover {
  color: #c16f92;
}

.detail-panel {
  background:
    radial-gradient(circle at 100% 0, rgba(255, 228, 239, 0.4), transparent 35%),
    #fffdf9;
  border-color: #f0cede;
}

.detail-panel__header {
  border-bottom: 2px dashed #f2d2e1;
}

.detail-panel__icon {
  width: 42px;
  height: 42px;
  font-size: 22px;
  background: #fff0f6;
  border: 1.5px dashed #f2bed4;
  border-radius: 15px;
}

.detail-panel__header strong {
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-weight: 800;
}

.detail-panel__header small {
  color: #b08e9c;
}

.detail-image {
  background: #fff7fb;
  border: 2px dashed #f0cede;
  border-radius: 22px;
}

.detail-skeleton__image {
  border-radius: 22px;
}

.detail-image-caption {
  color: #a58694;
}

.detail-image-caption small {
  color: #c2a6b1;
}

.detail-result {
  border-bottom: 1.5px dashed #f2d2e1;
}

.detail-result__eyebrow {
  color: #b08e9c;
}

.detail-result h2 {
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-weight: 800;
}

.detail-result p {
  color: #b08e9c;
}

.detail-confidence > span {
  color: #a58694;
}

.detail-confidence strong {
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-weight: 800;
}

.detail-confidence small {
  color: #c2a6b1;
}

.confidence-text--high { color: #e2789f; }
.confidence-text--medium { color: #c9974d; }
.confidence-text--low { color: #d56b6b; }

.detail-meta {
  border-bottom: 1.5px dashed #f2d2e1;
}

.detail-meta dt {
  color: #a58694;
}

.detail-meta dd {
  color: #6d5764;
  font-weight: 700;
}

.archived-text {
  color: #3f8f72 !important;
}

.detail-message {
  color: #c98c45;
  background: #fff4d9;
  border: 1.5px dashed #f1d79d;
  border-radius: 18px;
}

.detail-message > .emoji-icon {
  font-size: 16px;
}

.detail-message strong {
  color: #8a6a35;
  font-weight: 800;
}

.detail-message p {
  color: #8f7850;
}

.detail-section-heading strong {
  color: #5f4d58;
  font-weight: 800;
}

.detail-section-heading small,
.detail-section-heading > span {
  color: #b08e9c;
}

.detail-actions {
  border-top: 1.5px dashed #f2d2e1;
}

.detail-panel__footer {
  color: #b08e9c;
  background: #fff7fb;
  border-top: 1.5px dashed #f2d2e1;
}

.probability-item__head i {
  color: #c2a6b1;
}
</style>
