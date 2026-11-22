<script setup>
import { CircleAlert, RefreshCw } from 'lucide-vue-next'

defineProps({
  title: { type: String, default: '数据加载失败' },
  description: { type: String, default: '请检查网络连接后重试。' },
  retryText: { type: String, default: '重新加载' },
  compact: Boolean,
})

const emit = defineEmits(['retry'])
</script>

<template>
  <div class="error-state" :class="{ 'error-state--compact': compact }" role="alert">
    <span class="state-icon"><CircleAlert :stroke-width="1.5" /></span>
    <h3>{{ title }}</h3>
    <p>{{ description }}</p>
    <button class="button button--secondary" type="button" @click="emit('retry')">
      <RefreshCw />{{ retryText }}
    </button>
  </div>
</template>

<style scoped>
.error-state--compact {
  min-height: 190px;
  padding: 26px 18px;
}
</style>
