<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ChevronRight, LoaderCircle, LogOut, Menu, X } from 'lucide-vue-next'
import AppLogo from './AppLogo.vue'
import { authState, isAdmin, logout } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const sidebarOpen = ref(false)
const loggingOut = ref(false)

const navigationItems = [
  { name: 'dashboard', label: '衣橱总览', caption: 'DRESSING ROOM', emoji: '👗', to: { name: 'dashboard' }, adminOnly: true },
  { name: 'predict', label: '图片识别', caption: 'FIND & TELL', emoji: '👕', to: { name: 'predict' } },
  { name: 'wardrobe', label: '我的衣橱', caption: 'MY WARDROBE', emoji: '🧺', to: { name: 'wardrobe' } },
  { name: 'records', label: '识别记录', caption: 'STORY BOOK', emoji: '👟', to: { name: 'records' }, adminOnly: true },
  { name: 'models', label: '模型管理', caption: 'MAGIC BRAIN', emoji: '🧢', to: { name: 'models' }, adminOnly: true },
]

const navigation = computed(() =>
  navigationItems.filter((item) => !item.adminOnly || isAdmin.value),
)

const pageTitle = computed(() => route.meta.title || 'Q弹衣衣小侦探')
const displayName = computed(() => authState.user?.display_name || authState.user?.username || '小朋友')
const roleLabel = computed(() => (isAdmin.value ? '衣橱小管家' : '小小侦探'))
const avatarText = computed(() => displayName.value.slice(0, 1).toUpperCase())
const today = new Intl.DateTimeFormat('zh-CN', {
  month: 'long',
  day: 'numeric',
  weekday: 'long',
}).format(new Date())

const themeClass = computed(() => {
  const name = route.name === 'record-detail' ? 'records' : route.name
  return ['dashboard', 'predict', 'wardrobe', 'records', 'models'].includes(name) ? `theme-${name}` : ''
})

function isActive(name) {
  if (name === 'records') return route.path.startsWith('/records')
  return route.name === name
}

watch(() => route.fullPath, () => { sidebarOpen.value = false })
watch(sidebarOpen, (open) => {
  if (window.innerWidth <= 1024) document.body.style.overflow = open ? 'hidden' : ''
})

onBeforeUnmount(() => { document.body.style.overflow = '' })

async function handleLogout() {
  if (loggingOut.value) return
  loggingOut.value = true
  try {
    await logout()
  } catch {
    // 退出接口异常时仍清理本地状态并返回登录页。
  } finally {
    loggingOut.value = false
    router.replace({ name: 'login' })
  }
}
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar" :class="{ 'sidebar--open': sidebarOpen }">
      <div class="sidebar__brand">
        <AppLogo inverse />
        <button class="sidebar__close" type="button" aria-label="关闭导航" @click="sidebarOpen = false">
          <X />
        </button>
      </div>

      <div class="sidebar__edition"><span>CUTE WARDROBE</span><span>DAY 01</span></div>

      <nav class="sidebar__nav" aria-label="主导航">
        <p class="sidebar__label">小侦探的工作台</p>
        <RouterLink
          v-for="item in navigation"
          :key="item.name"
          :to="item.to"
          class="nav-item"
          :class="{ 'nav-item--active': isActive(item.name) }"
        >
          <span class="nav-item__icon"><span class="emoji-icon">{{ item.emoji }}</span></span>
          <span class="nav-item__text"><strong>{{ item.label }}</strong><small>{{ item.caption }}</small></span>
          <ChevronRight class="nav-item__arrow" />
        </RouterLink>
      </nav>

      <div class="sidebar__note">
        <span class="sidebar__note-icon"><span class="emoji-icon">✨</span></span>
        <p>和小侦探一起，<br />把每件衣服都收好～</p>
        <small>KEEP YOUR WARDROBE CUTE</small>
      </div>

      <div class="sidebar__account">
        <div class="sidebar__avatar">{{ avatarText }}</div>
        <div class="sidebar__user">
          <strong>{{ displayName }}</strong>
          <span><span class="emoji-icon">🎀</span>{{ roleLabel }}</span>
        </div>
        <button
          class="sidebar__logout"
          type="button"
          title="退出登录"
          aria-label="退出登录"
          :disabled="loggingOut"
          @click="handleLogout"
        >
          <LoaderCircle v-if="loggingOut" class="loading-spinner" />
          <LogOut v-else />
        </button>
      </div>
    </aside>

    <button
      v-if="sidebarOpen"
      class="sidebar-overlay"
      type="button"
      aria-label="关闭导航"
      @click="sidebarOpen = false"
    />

    <div class="app-main">
      <header class="topbar">
        <div class="topbar__left">
          <button class="menu-button" type="button" aria-label="打开导航" @click="sidebarOpen = true">
            <Menu />
          </button>
          <div class="topbar__heading">
            <span>Q-TAN WARDROBE</span>
            <strong>{{ pageTitle }}</strong>
          </div>
        </div>
        <div class="topbar__right">
          <time>{{ today }}</time>
          <span class="topbar__divider" />
          <div class="topbar__profile">
            <span class="topbar__profile-avatar">{{ avatarText }}</span>
            <div><strong>{{ displayName }}</strong><small>{{ roleLabel }}</small></div>
          </div>
        </div>
      </header>

      <main class="app-content" :class="themeClass">
        <router-view v-slot="{ Component }">
          <transition name="page" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>

      <footer class="app-footer">
        <span>Q弹衣衣小侦探 · 让每件衣服都有小档案</span>
        <span>Q-TAN DETECTIVE / CUTE WARDROBE</span>
      </footer>
    </div>
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
}

.sidebar {
  position: fixed;
  z-index: 90;
  inset: 0 auto 0 0;
  display: flex;
  width: 248px;
  flex-direction: column;
  padding: 26px 18px 20px;
  color: #6a5260;
  background:
    radial-gradient(circle at 0 100%, rgba(255, 255, 255, 0.7), transparent 36%),
    linear-gradient(165deg, #ffe8f1 0%, #f3e9ff 58%, #e6f9f0 100%);
  border-right: 2px dashed #f1bfd3;
  box-shadow: 8px 0 28px rgba(255, 143, 184, 0.08);
}

.sidebar::before,
.sidebar::after {
  position: absolute;
  color: #f3aac6;
  font-size: 26px;
  opacity: 0.55;
  pointer-events: none;
  content: "👗";
  animation: float-soft 4.6s ease-in-out infinite;
}

.sidebar::before {
  top: 112px;
  right: 14px;
  transform: rotate(10deg);
}

.sidebar::after {
  bottom: 142px;
  left: 11px;
  font-size: 22px;
  content: "👟";
  animation-delay: 1.2s;
}

.sidebar__brand {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.sidebar__close {
  display: none;
  width: 34px;
  height: 34px;
  align-items: center;
  justify-content: center;
  color: #9b7b8a;
  background: #fffafd;
  border: 1.5px dashed #f2c6d8;
  border-radius: 50%;
}

.sidebar__close svg {
  width: 17px;
}

.sidebar__edition {
  display: flex;
  min-height: 45px;
  align-items: center;
  justify-content: space-between;
  margin: 19px 2px 9px;
  padding-top: 14px;
  color: #b08e9c;
  font-size: 7px;
  font-weight: 700;
  letter-spacing: 0.12em;
  border-top: 1.5px dashed #f0cbdc;
}

.sidebar__label {
  margin: 18px 0 10px;
  padding-left: 4px;
  color: #b08e9c;
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.16em;
}

.sidebar__nav {
  display: grid;
  gap: 7px;
}

.nav-item {
  position: relative;
  display: flex;
  min-height: 58px;
  align-items: center;
  gap: 10px;
  padding: 9px 10px;
  color: #8f7281;
  background: rgba(255, 255, 255, 0.34);
  border: 2px solid transparent;
  border-radius: 18px;
  transition: background 180ms ease, border-color 180ms ease, color 180ms ease, box-shadow 180ms ease;
}

.nav-item:hover {
  color: #6b4e5d;
  background: rgba(255, 255, 255, 0.68);
  border-color: #f5c6d8;
  box-shadow: 0 6px 14px rgba(255, 143, 184, 0.13);
  animation: wiggle 380ms ease-in-out;
}

.nav-item--active {
  color: #5f4d58;
  background: #fffdf9;
  border-color: #ff9ec7;
  box-shadow: 0 8px 18px rgba(255, 143, 184, 0.18);
}

.nav-item--active::after {
  position: absolute;
  right: 12px;
  width: 7px;
  height: 7px;
  background: #ff9ec7;
  border-radius: 50%;
  content: "";
  box-shadow: 0 0 0 3px rgba(255, 158, 199, 0.2);
}

.nav-item__icon {
  display: inline-flex;
  width: 39px;
  height: 39px;
  flex: 0 0 auto;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  background: #fff7fb;
  border: 1.5px solid #f4cddd;
  border-radius: 14px;
  transition: transform 220ms var(--spring);
}

.nav-item:hover .nav-item__icon {
  animation: emoji-bounce 520ms var(--spring);
}

.nav-item--active .nav-item__icon {
  background: linear-gradient(135deg, #ffe0ed, #fff4d6);
  border-color: #ffb3ce;
  transform: rotate(-5deg) scale(1.04);
}

.nav-item__text {
  display: grid;
  min-width: 0;
  flex: 1;
  gap: 3px;
}

.nav-item__text strong {
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.02em;
}

.nav-item__text small {
  color: #b18f9d;
  font-size: 7px;
  font-weight: 600;
  letter-spacing: 0.09em;
}

.nav-item__arrow {
  width: 13px;
  flex: 0 0 auto;
  color: #cfa7b7;
  opacity: 0;
  transform: translateX(-3px);
  transition: opacity 180ms ease, transform 180ms ease;
}

.nav-item:hover .nav-item__arrow,
.nav-item--active .nav-item__arrow {
  opacity: 1;
  transform: translateX(0);
}

.nav-item--active .nav-item__arrow {
  display: none;
}

.sidebar__note {
  display: grid;
  gap: 8px;
  margin-top: auto;
  padding: 14px 13px;
  background: rgba(255, 253, 249, 0.72);
  border: 1.5px dashed #f0c5d8;
  border-radius: 18px;
  transform: rotate(-1deg);
}

.sidebar__note-icon {
  display: inline-flex;
  width: 30px;
  height: 30px;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  background: #fff0f6;
  border-radius: 50%;
}

.sidebar__note p {
  margin: 0;
  color: #80626f;
  font-size: 10px;
  line-height: 1.7;
}

.sidebar__note small {
  color: #b695a3;
  font-size: 6px;
  letter-spacing: 0.1em;
}

.sidebar__account {
  display: flex;
  align-items: center;
  gap: 9px;
  margin-top: 14px;
  padding-top: 15px;
  border-top: 1.5px dashed #efc8da;
}

.sidebar__avatar,
.topbar__profile-avatar {
  display: inline-flex;
  width: 37px;
  height: 37px;
  flex: 0 0 auto;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 12px;
  font-weight: 800;
  background: linear-gradient(135deg, #ff9ec7, #c9b8ff);
  border: 2px solid #fff;
  border-radius: 50%;
  box-shadow: 0 4px 10px rgba(255, 143, 184, 0.2);
}

.sidebar__user {
  display: grid;
  min-width: 0;
  flex: 1;
  gap: 3px;
}

.sidebar__user strong {
  overflow: hidden;
  color: #6a5260;
  font-size: 11px;
  font-weight: 700;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sidebar__user span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #a98997;
  font-size: 8px;
}

.sidebar__user .emoji-icon {
  font-size: 10px;
}

.sidebar__logout {
  display: inline-flex;
  width: 31px;
  height: 31px;
  flex: 0 0 auto;
  align-items: center;
  justify-content: center;
  color: #b18f9d;
  background: transparent;
  border: 0;
  border-radius: 50%;
  transition: color 160ms ease, background 160ms ease, transform 160ms ease;
}

.sidebar__logout:hover {
  color: #d16a96;
  background: #fff0f6;
  transform: rotate(-8deg);
}

.sidebar__logout svg {
  width: 16px;
}

.sidebar-overlay {
  display: none;
}

.app-main {
  min-height: 100vh;
  margin-left: 248px;
}

.topbar {
  position: sticky;
  z-index: 40;
  top: 0;
  display: flex;
  min-height: 76px;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 0 32px;
  background: rgba(255, 250, 244, 0.86);
  border-bottom: 2px dashed #f1d2e0;
  backdrop-filter: blur(16px);
}

.topbar__left,
.topbar__right,
.topbar__profile {
  display: flex;
  align-items: center;
}

.topbar__left {
  gap: 14px;
}

.topbar__right {
  gap: 18px;
}

.topbar__heading {
  display: grid;
  gap: 4px;
}

.topbar__heading span {
  color: #b08e9c;
  font-size: 7px;
  font-weight: 700;
  letter-spacing: 0.15em;
}

.topbar__heading strong {
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-size: 17px;
  font-weight: 800;
  letter-spacing: 0.02em;
}

.topbar__right time {
  color: #a58694;
  font-size: 10px;
}

.topbar__divider {
  width: 1px;
  height: 22px;
  background: #f0d2df;
}

.topbar__profile {
  gap: 9px;
}

.topbar__profile-avatar {
  width: 33px;
  height: 33px;
  font-size: 11px;
}

.topbar__profile strong {
  display: block;
  color: #6a5260;
  font-size: 10px;
  font-weight: 700;
}

.topbar__profile small {
  display: block;
  margin-top: 2px;
  color: #b08e9c;
  font-size: 8px;
}

.menu-button {
  display: none;
  width: 39px;
  height: 39px;
  align-items: center;
  justify-content: center;
  margin-right: 2px;
  color: #8f7281;
  background: #fffafd;
  border: 1.5px dashed #f2c6d8;
  border-radius: 50%;
}

.menu-button svg {
  width: 19px;
}

.app-content {
  width: 100%;
  min-height: calc(100vh - 76px - 61px);
  padding: 34px 32px 42px;
  background-color: transparent;
  background-repeat: no-repeat;
  background-size: cover;
}

.app-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 18px 32px;
  color: #b08e9c;
  font-size: 8px;
  letter-spacing: 0.04em;
  border-top: 2px dashed #f1d2e0;
}

.app-footer span:last-child {
  font-size: 7px;
  letter-spacing: 0.1em;
}

@keyframes wiggle {
  0%, 100% { transform: rotate(0) translateY(0); }
  30% { transform: rotate(-1.2deg) translateY(-1px); }
  70% { transform: rotate(1.2deg) translateY(-1px); }
}

@keyframes emoji-bounce {
  0%, 100% { transform: translateY(0) rotate(0); }
  45% { transform: translateY(-3px) rotate(-6deg) scale(1.06); }
}

@keyframes float-soft {
  0%, 100% { transform: translateY(0) rotate(8deg); }
  50% { transform: translateY(-7px) rotate(12deg); }
}

@media (max-width: 1180px) {
  .sidebar { width: 232px; }
  .app-main { margin-left: 232px; }
  .app-content { padding-inline: 26px; }
  .topbar { padding-inline: 26px; }
}

@media (max-width: 1024px) {
  .sidebar {
    width: 264px;
    transform: translateX(-104%);
    transition: transform 240ms var(--spring);
  }

  .sidebar--open { transform: translateX(0); }
  .sidebar__close { display: inline-flex; }
  .app-main { margin-left: 0; }
  .menu-button { display: inline-flex; }

  .sidebar-overlay {
    position: fixed;
    z-index: 80;
    inset: 0;
    display: block;
    background: rgba(120, 84, 100, 0.22);
    border: 0;
    backdrop-filter: blur(4px);
  }
}

@media (max-width: 640px) {
  .topbar {
    min-height: 68px;
    padding: 0 16px;
  }

  .topbar__right { gap: 10px; }
  .topbar__right time,
  .topbar__divider,
  .topbar__profile div { display: none; }
  .topbar__profile-avatar { width: 32px; height: 32px; }
  .topbar__heading span { font-size: 6px; }
  .topbar__heading strong { font-size: 15px; }
  .menu-button { width: 36px; height: 36px; }
  .app-content { padding: 23px 16px 30px; }

  .app-footer {
    align-items: flex-start;
    flex-direction: column;
    gap: 7px;
    padding: 17px 16px;
  }
}
</style>
