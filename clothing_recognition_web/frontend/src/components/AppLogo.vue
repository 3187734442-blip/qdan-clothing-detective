<script setup>
import { Shirt } from 'lucide-vue-next'

defineProps({
  inverse: Boolean,
  compact: Boolean,
})
</script>

<template>
  <div class="brand" :class="{ 'brand--inverse': inverse, 'brand--compact': compact }">
    <span class="brand__mark"><Shirt :stroke-width="1.7" /></span>
    <span class="brand__text">
      <strong>衣品台账</strong>
      <small>YIPIN LEDGER</small>
    </span>
  </div>
</template>

<style scoped>
.brand {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  color: var(--ink);
}

.brand__mark {
  display: inline-flex;
  width: 42px;
  height: 42px;
  align-items: center;
  justify-content: center;
  color: #fff;
  background: var(--forest);
  border-radius: 12px 12px 12px 4px;
}

.brand__mark svg {
  width: 23px;
  height: 23px;
}

.brand__text {
  display: grid;
  gap: 3px;
}

.brand__text strong {
  font-family: "Songti SC", "STSong", serif;
  font-size: 21px;
  font-weight: 600;
  letter-spacing: 0.12em;
}

.brand__text small {
  color: #8a918b;
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.25em;
}

.brand--inverse {
  color: #f7f4ee;
}

.brand--inverse .brand__mark {
  color: #26382f;
  background: #d9c2a8;
}

.brand--inverse .brand__text small {
  color: #8fa095;
}

.brand--compact .brand__mark {
  width: 38px;
  height: 38px;
}

.brand--compact .brand__text strong {
  font-size: 19px;
}
</style>
