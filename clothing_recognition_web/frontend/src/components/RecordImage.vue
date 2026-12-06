<script setup>
import { ref, watch } from 'vue'
import { ImageOff } from 'lucide-vue-next'

const props = defineProps({
  src: { type: String, default: '' },
  alt: { type: String, default: '服装识别图片' },
  contain: Boolean,
  eager: Boolean,
})

const failed = ref(false)
watch(() => props.src, () => { failed.value = false })
</script>

<template>
  <div class="record-image" :class="{ 'record-image--contain': contain }">
    <img
      v-if="src && !failed"
      :src="src"
      :alt="alt"
      :loading="eager ? 'eager' : 'lazy'"
      @error="failed = true"
    />
    <div v-else class="record-image__fallback">
      <ImageOff :stroke-width="1.5" />
      <span>图片暂不可用</span>
    </div>
  </div>
</template>

<style scoped>
.record-image {
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: #fff7fb;
}

.record-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.record-image--contain img {
  object-fit: contain;
}

.record-image__fallback {
  display: flex;
  width: 100%;
  height: 100%;
  min-height: 72px;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  gap: 7px;
  color: #b08e9c;
  font-size: 10px;
  background: linear-gradient(135deg, #fff0f6, #fffdf9);
}

.record-image__fallback svg {
  width: 22px;
  height: 22px;
}
</style>
