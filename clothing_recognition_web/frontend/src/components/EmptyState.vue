<script setup>
import { PackageOpen } from 'lucide-vue-next'

defineProps({
  title: { type: String, default: '暂无内容' },
  description: { type: String, default: '这里还没有可展示的数据。' },
  icon: { type: [Object, Function], default: () => PackageOpen },
  compact: Boolean,
})
</script>

<template>
  <div class="empty-state" :class="{ 'empty-state--compact': compact }">
    <span class="state-icon"><component :is="icon" :stroke-width="1.5" /></span>
    <h3>{{ title }}</h3>
    <p>{{ description }}</p>
    <slot />
  </div>
</template>

<style scoped>
.empty-state--compact {
  min-height: 190px;
  padding: 26px 18px;
}
</style>
