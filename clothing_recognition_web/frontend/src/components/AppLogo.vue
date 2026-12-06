<script setup>
defineProps({
  inverse: Boolean,
  compact: Boolean,
})
</script>

<template>
  <div class="brand" :class="{ 'brand--inverse': inverse, 'brand--compact': compact }">
    <span class="brand__mark"><span class="emoji-icon">👗</span></span>
    <span class="brand__text">
      <strong>Q弹衣衣小侦探</strong>
      <small>Q-TAN WARDROBE DETECTIVE</small>
    </span>
  </div>
</template>

<style scoped>
.brand {
  display: inline-flex;
  align-items: center;
  gap: 11px;
  color: var(--ink);
}

.brand__mark {
  display: inline-flex;
  width: 44px;
  height: 44px;
  align-items: center;
  justify-content: center;
  font-size: 23px;
  background: linear-gradient(135deg, #ffe4ef, #fff3d6);
  border: 2px dashed #ffb3ce;
  border-radius: 16px 20px 16px 20px;
  box-shadow: 0 4px 10px rgba(255, 143, 184, 0.16);
  transform: rotate(-3deg);
}

.brand__text {
  display: grid;
  gap: 3px;
}

.brand__text strong {
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-size: 19px;
  font-weight: 800;
  letter-spacing: 0.03em;
  white-space: nowrap;
}

.brand__text small {
  color: #b08e9c;
  font-size: 7px;
  font-weight: 700;
  letter-spacing: 0.14em;
  white-space: nowrap;
}

.brand--inverse {
  color: #5f4d58;
}

.brand--inverse .brand__mark {
  background: #fffdf9;
  border-color: #f3b7ce;
}

.brand--inverse .brand__text small {
  color: #b08e9c;
}

.brand--compact .brand__mark {
  width: 38px;
  height: 38px;
  font-size: 20px;
}

.brand--compact .brand__text strong {
  font-size: 17px;
}
</style>
