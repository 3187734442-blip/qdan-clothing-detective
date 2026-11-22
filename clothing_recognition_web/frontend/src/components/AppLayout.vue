<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ChevronRight,
  History,
  LayoutDashboard,
  LoaderCircle,
  LogOut,
  Menu,
  ScanLine,
  ShieldCheck,
  Sparkles,
  X,
} from 'lucide-vue-next'
import AppLogo from './AppLogo.vue'
import { authState, isAdmin, logout } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const sidebarOpen = ref(false)
const loggingOut = ref(false)

const navigationItems = [
  { name: 'dashboard', label: '衣橱总览', caption: 'OVERVIEW', icon: LayoutDashboard, to: { name: 'dashboard' }, adminOnly: true },
  { name: 'predict', label: '图片识别', caption: 'RECOGNITION', icon: ScanLine, to: { name: 'predict' } },
  { name: 'records', label: '识别记录', caption: 'ARCHIVE', icon: History, to: { name: 'records' }, adminOnly: true },
]

const navigation = computed(() =>
  navigationItems.filter((item) => !item.adminOnly || isAdmin.value),
)

const pageTitle = computed(() => route.meta.title || '衣品台账')
const displayName = computed(() => authState.user?.display_name || authState.user?.username || '用户')
const roleLabel = computed(() => (isAdmin.value ? '授权管理员' : '普通用户'))
const avatarText = computed(() => displayName.value.slice(0, 1).toUpperCase())
const today = new Intl.DateTimeFormat('zh-CN', {
  month: 'long',
  day: 'numeric',
  weekday: 'long',
}).format(new Date())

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

      <div class="sidebar__edition"><span>INTELLIGENT WARDROBE</span><span>01</span></div>

      <nav class="sidebar__nav" aria-label="主导航">
        <p class="sidebar__label">工作空间</p>
        <RouterLink
          v-for="item in navigation"
          :key="item.name"
          :to="item.to"
          class="nav-item"
          :class="{ 'nav-item--active': isActive(item.name) }"
        >
          <span class="nav-item__icon"><component :is="item.icon" :stroke-width="1.7" /></span>
          <span class="nav-item__text"><strong>{{ item.label }}</strong><small>{{ item.caption }}</small></span>
          <ChevronRight class="nav-item__arrow" />
        </RouterLink>
      </nav>

      <div class="sidebar__note">
        <span class="sidebar__note-icon"><Sparkles :stroke-width="1.5" /></span>
        <p>让每一次识别，<br />都成为衣橱的清晰注脚。</p>
        <small>CURATED BY INTELLIGENCE</small>
      </div>

      <div class="sidebar__account">
        <div class="sidebar__avatar">{{ avatarText }}</div>
        <div class="sidebar__user">
          <strong>{{ displayName }}</strong>
          <span><ShieldCheck />{{ roleLabel }}</span>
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
            <span>WARDROBE INTELLIGENCE</span>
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

      <main class="app-content">
        <router-view v-slot="{ Component }">
          <transition name="page" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>

      <footer class="app-footer">
        <span>衣品台账 · 让每一件衣服都有迹可循</span>
        <span>YIPIN LEDGER / AI WARDROBE</span>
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
  width: 252px;
  flex-direction: column;
  padding: 29px 20px 20px;
  color: #e9ede8;
  background:
    radial-gradient(circle at 0 100%, rgba(157, 179, 157, 0.1), transparent 35%),
    linear-gradient(165deg, #293b32, #1e2d26 72%);
}

.sidebar__brand {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 6px;
}

.sidebar__close {
  display: none;
  padding: 5px;
  color: #cad4cc;
  background: none;
  border: 0;
}

.sidebar__close svg {
  width: 21px;
}

.sidebar__edition {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 28px 6px 35px;
  padding-top: 15px;
  color: #74877b;
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.16em;
  border-top: 1px solid rgba(219, 230, 219, 0.09);
}

.sidebar__label {
  margin: 0 0 13px 13px;
  color: #829389;
  font-size: 10px;
  letter-spacing: 0.16em;
}

.sidebar__nav {
  display: grid;
  gap: 8px;
}

.nav-item {
  position: relative;
  display: flex;
  min-height: 64px;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  color: #aab8ae;
  border: 1px solid transparent;
  border-radius: 13px;
  transition: color 160ms ease, background 160ms ease, border-color 160ms ease;
}

.nav-item:hover {
  color: #eff3ed;
  background: rgba(255, 255, 255, 0.045);
}

.nav-item--active {
  color: #fff;
  background: rgba(230, 238, 227, 0.09);
  border-color: rgba(222, 233, 220, 0.09);
}

.nav-item--active::before {
  position: absolute;
  left: -20px;
  width: 3px;
  height: 28px;
  background: #d1ad8e;
  border-radius: 0 3px 3px 0;
  content: "";
}

.nav-item__icon {
  display: inline-flex;
  width: 36px;
  height: 36px;
  align-items: center;
  justify-content: center;
  color: #9cafa1;
  background: rgba(255, 255, 255, 0.045);
  border-radius: 10px;
}

.nav-item--active .nav-item__icon {
  color: #e2c3a9;
  background: rgba(214, 181, 151, 0.1);
}

.nav-item__icon svg {
  width: 19px;
  height: 19px;
}

.nav-item__text {
  display: grid;
  flex: 1;
  gap: 4px;
}

.nav-item__text strong {
  font-size: 13px;
  font-weight: 550;
  letter-spacing: 0.05em;
}

.nav-item__text small {
  color: #6f8476;
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.12em;
}

.nav-item__arrow {
  width: 14px;
  color: #62776a;
}

.nav-item--active .nav-item__arrow {
  color: #c5d0c7;
}

.sidebar__note {
  margin: auto 5px 25px;
  padding: 20px 17px;
  background: rgba(255, 255, 255, 0.035);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 15px;
}

.sidebar__note-icon {
  display: inline-flex;
  color: #d0ad90;
}

.sidebar__note-icon svg {
  width: 18px;
}

.sidebar__note p {
  margin: 13px 0 14px;
  color: #b9c5bb;
  font-family: "Songti SC", "STSong", serif;
  font-size: 13px;
  line-height: 1.85;
}

.sidebar__note small {
  color: #687c6e;
  font-size: 7px;
  letter-spacing: 0.12em;
}

.sidebar__account {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 17px 5px 0;
  border-top: 1px solid rgba(219, 230, 219, 0.09);
}

.sidebar__avatar,
.topbar__profile-avatar {
  display: inline-flex;
  width: 37px;
  height: 37px;
  flex: 0 0 auto;
  align-items: center;
  justify-content: center;
  color: #27392f;
  font-family: Georgia, serif;
  font-size: 15px;
  background: #d8c3ac;
  border-radius: 11px;
}

.sidebar__user {
  display: grid;
  min-width: 0;
  flex: 1;
  gap: 5px;
}

.sidebar__user strong {
  overflow: hidden;
  font-size: 12px;
  font-weight: 550;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sidebar__user span {
  display: flex;
  align-items: center;
  gap: 4px;
  color: #7f9285;
  font-size: 9px;
}

.sidebar__user svg {
  width: 11px;
  height: 11px;
}

.sidebar__logout {
  display: inline-flex;
  width: 32px;
  height: 32px;
  align-items: center;
  justify-content: center;
  color: #8da093;
  background: none;
  border: 0;
  border-radius: 8px;
}

.sidebar__logout:hover {
  color: #fff;
  background: rgba(255, 255, 255, 0.06);
}

.sidebar__logout svg {
  width: 17px;
}

.app-main {
  display: flex;
  min-height: 100vh;
  flex-direction: column;
  margin-left: 252px;
}

.topbar {
  position: sticky;
  z-index: 50;
  top: 0;
  display: flex;
  height: 76px;
  flex: 0 0 auto;
  align-items: center;
  justify-content: space-between;
  padding: 0 34px;
  background: rgba(250, 251, 248, 0.9);
  border-bottom: 1px solid rgba(218, 224, 215, 0.8);
  backdrop-filter: blur(15px);
}

.topbar__left,
.topbar__right,
.topbar__profile {
  display: flex;
  align-items: center;
}

.topbar__heading {
  display: grid;
  gap: 4px;
}

.topbar__heading span {
  color: #9a9f98;
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.18em;
}

.topbar__heading strong {
  color: #3c493f;
  font-size: 14px;
  font-weight: 600;
  letter-spacing: 0.04em;
}

.topbar__right {
  gap: 20px;
}

.topbar__right time {
  color: #818a82;
  font-size: 11px;
}

.topbar__divider {
  width: 1px;
  height: 28px;
  background: var(--line);
}

.topbar__profile {
  gap: 10px;
}

.topbar__profile-avatar {
  width: 34px;
  height: 34px;
  font-size: 13px;
  border-radius: 10px;
}

.topbar__profile div {
  display: grid;
  gap: 3px;
}

.topbar__profile strong {
  color: #47534b;
  font-size: 11px;
  font-weight: 600;
}

.topbar__profile small {
  color: #969e96;
  font-size: 9px;
}

.menu-button {
  display: none;
  width: 38px;
  height: 38px;
  align-items: center;
  justify-content: center;
  margin-right: 12px;
  color: var(--ink);
  background: #fff;
  border: 1px solid var(--line);
  border-radius: 10px;
}

.menu-button svg {
  width: 20px;
}

.app-content {
  width: 100%;
  flex: 1;
  padding: 31px 34px 38px;
  background:
    radial-gradient(circle at 100% 0, rgba(209, 220, 206, 0.23), transparent 24%),
    var(--canvas);
}

.app-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 18px 34px;
  color: #9ba19a;
  font-size: 9px;
  letter-spacing: 0.04em;
  border-top: 1px solid #e5e8e1;
}

.app-footer span:last-child {
  font-size: 8px;
  letter-spacing: 0.12em;
}

.sidebar-overlay {
  display: none;
}

@media (max-width: 1180px) {
  .sidebar { width: 230px; }
  .app-main { margin-left: 230px; }
  .app-content { padding-inline: 26px; }
  .topbar { padding-inline: 26px; }
}

@media (max-width: 1024px) {
  .sidebar {
    width: 262px;
    transform: translateX(-102%);
    transition: transform 220ms ease;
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
    background: rgba(20, 29, 24, 0.45);
    border: 0;
    backdrop-filter: blur(3px);
  }
}

@media (max-width: 640px) {
  .topbar {
    height: 66px;
    padding: 0 16px;
  }

  .topbar__right { gap: 10px; }
  .topbar__right time,
  .topbar__divider,
  .topbar__profile div { display: none; }
  .topbar__profile-avatar { width: 32px; height: 32px; }
  .topbar__heading span { font-size: 7px; }
  .topbar__heading strong { font-size: 13px; }
  .menu-button { width: 36px; height: 36px; margin-right: 10px; }
  .app-content { padding: 23px 16px 30px; }

  .app-footer {
    align-items: flex-start;
    flex-direction: column;
    gap: 7px;
    padding: 17px 16px;
  }
}
</style>
