<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  BookOpen,
  CircleAlert,
  Eye,
  EyeOff,
  Layers3,
  LoaderCircle,
  LockKeyhole,
  LogIn,
  ScanLine,
  ShieldCheck,
  Shirt,
  Sparkles,
  UserRound,
} from 'lucide-vue-next'
import AppLogo from '../components/AppLogo.vue'
import { getApiError } from '../api'
import { login } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const credentials = reactive({ username: '', password: '' })
const showPassword = ref(false)
const loading = ref(false)
const errorMessage = ref('')

async function handleSubmit() {
  errorMessage.value = ''
  if (!credentials.username.trim() || !credentials.password) {
    errorMessage.value = '请输入账号和密码'
    return
  }

  loading.value = true
  try {
    const user = await login({ username: credentials.username.trim(), password: credentials.password })
    if (user.role !== 'admin') {
      await router.replace({ name: 'predict' })
      return
    }
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
    const safeRedirect = redirect.startsWith('/') && !redirect.startsWith('//') ? redirect : '/'
    await router.replace(safeRedirect)
  } catch (error) {
    errorMessage.value = getApiError(error, '登录失败，请检查账号和密码')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="login-page">
    <section class="login-story">
      <div class="login-story__top"><AppLogo inverse /></div>

      <div class="login-story__content">
        <span class="story-kicker"><Sparkles /> INTELLIGENT WARDROBE</span>
        <h1>以智能识别，<br /><em>整理衣着秩序。</em></h1>
        <p>从一张图片到一份清晰的服装档案，<br />让品类、数据与穿搭灵感彼此连接。</p>

        <div class="story-visual" aria-hidden="true">
          <div class="wardrobe-lines"><span /><span /><span /><span /></div>
          <div class="garment-card garment-card--main">
            <span class="garment-card__index">NO. 001</span>
            <Shirt :stroke-width="1.05" />
            <div><strong>衣橱图鉴</strong><small>WARDROBE COLLECTION</small></div>
          </div>
          <div class="garment-card garment-card--tag">
            <ScanLine :stroke-width="1.5" />
            <div><small>AI RECOGNITION</small><strong>识别 · 归档 · 探索</strong></div>
          </div>
          <span class="story-seal">YP<br /><small>EST. 2026</small></span>
        </div>
      </div>

      <div class="story-features">
        <div><ScanLine /><span><strong>多模型识别</strong><small>精准感知服装品类</small></span></div>
        <div><Layers3 /><span><strong>识别台账</strong><small>每一次判断清晰可溯</small></span></div>
        <div><BookOpen /><span><strong>品类图鉴</strong><small>逐步解锁衣橱全貌</small></span></div>
      </div>
    </section>

    <section class="login-area">
      <div class="login-area__accent" aria-hidden="true" />
      <div class="login-box">
        <div class="login-box__mobile-brand"><AppLogo /></div>
        <div class="login-box__heading">
          <span class="eyebrow">SECURE ACCESS</span>
          <h2>欢迎回来</h2>
          <p>登录账号，继续整理您的衣品台账。</p>
        </div>

        <form class="login-form" @submit.prevent="handleSubmit">
          <div v-if="errorMessage" class="inline-alert" role="alert">
            <CircleAlert /> <span>{{ errorMessage }}</span>
          </div>

          <label class="form-field">
            <span class="form-field__label">登录账号</span>
            <span class="form-field__control">
              <UserRound :stroke-width="1.6" />
              <input
                v-model="credentials.username"
                name="username"
                type="text"
                autocomplete="username"
                placeholder="请输入管理员或普通用户账号"
                :disabled="loading"
                required
              />
            </span>
          </label>

          <label class="form-field">
            <span class="form-field__label">登录密码</span>
            <span class="form-field__control">
              <LockKeyhole :stroke-width="1.6" />
              <input
                v-model="credentials.password"
                name="password"
                :type="showPassword ? 'text' : 'password'"
                autocomplete="current-password"
                placeholder="请输入登录密码"
                :disabled="loading"
                required
              />
              <button
                class="password-toggle"
                type="button"
                :aria-label="showPassword ? '隐藏密码' : '显示密码'"
                :title="showPassword ? '隐藏密码' : '显示密码'"
                @click="showPassword = !showPassword"
              >
                <EyeOff v-if="showPassword" />
                <Eye v-else />
              </button>
            </span>
          </label>

          <button class="button button--primary login-submit" type="submit" :disabled="loading">
            <LoaderCircle v-if="loading" class="loading-spinner" />
            <LogIn v-else />
            {{ loading ? '正在验证身份…' : '进入衣品台账' }}
          </button>
        </form>

        <div class="login-notice"><ShieldCheck /><span>管理员与普通用户共用登录入口 · 系统未开放注册</span></div>
        <p class="login-box__footnote">YIPIN LEDGER <span>·</span> PRIVATE WARDROBE SYSTEM</p>
      </div>
    </section>
  </main>
</template>

<style scoped>
.login-page {
  display: grid;
  min-height: 100vh;
  grid-template-columns: minmax(480px, 1.08fr) minmax(440px, 0.92fr);
  background: #f8f9f5;
}

.login-story {
  position: relative;
  display: flex;
  min-height: 720px;
  flex-direction: column;
  overflow: hidden;
  padding: 38px clamp(38px, 5vw, 78px) 34px;
  color: #f4f3ed;
  background:
    radial-gradient(circle at 85% 28%, rgba(169, 188, 164, 0.14), transparent 28%),
    radial-gradient(circle at 10% 95%, rgba(188, 144, 111, 0.1), transparent 33%),
    #24362d;
}

.login-story::after {
  position: absolute;
  right: -140px;
  bottom: -160px;
  width: 390px;
  height: 390px;
  border: 1px solid rgba(223, 231, 219, 0.06);
  border-radius: 50%;
  box-shadow: 0 0 0 45px rgba(223, 231, 219, 0.018), 0 0 0 90px rgba(223, 231, 219, 0.012);
  content: "";
}

.login-story__top {
  position: relative;
  z-index: 1;
}

.login-story__content {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 600px;
  margin: auto 0;
  padding: 45px 0 25px;
}

.story-kicker {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  color: #c5a78e;
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.2em;
}

.story-kicker svg {
  width: 15px;
}

.login-story h1 {
  margin: 20px 0 19px;
  font-family: "Songti SC", "STSong", serif;
  font-size: clamp(37px, 4vw, 54px);
  font-weight: 500;
  line-height: 1.4;
  letter-spacing: 0.06em;
}

.login-story h1 em {
  color: #d8c3ad;
  font-style: normal;
}

.login-story__content > p {
  margin: 0;
  color: #a9b7ac;
  font-size: 13px;
  line-height: 2;
  letter-spacing: 0.04em;
}

.story-visual {
  position: relative;
  height: 240px;
  max-width: 500px;
  margin-top: 38px;
}

.wardrobe-lines {
  position: absolute;
  inset: 0;
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  border: 1px solid rgba(223, 231, 219, 0.07);
  border-radius: 18px;
}

.wardrobe-lines span {
  border-right: 1px solid rgba(223, 231, 219, 0.06);
}

.garment-card {
  position: absolute;
  background: rgba(242, 244, 236, 0.065);
  border: 1px solid rgba(223, 231, 219, 0.12);
  box-shadow: 0 20px 50px rgba(10, 20, 14, 0.12);
  backdrop-filter: blur(8px);
}

.garment-card--main {
  top: 18px;
  left: 32px;
  display: flex;
  width: 205px;
  height: 205px;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  border-radius: 70px 18px 18px 18px;
  transform: rotate(-3deg);
}

.garment-card--main > svg {
  width: 78px;
  height: 78px;
  margin: 9px 0 16px;
  color: #d8c2a9;
}

.garment-card__index {
  align-self: flex-start;
  margin-left: 26px;
  color: #7f9586;
  font-size: 8px;
  letter-spacing: 0.18em;
}

.garment-card--main div {
  display: grid;
  gap: 5px;
  text-align: center;
}

.garment-card--main strong {
  font-family: "Songti SC", serif;
  font-size: 14px;
  font-weight: 500;
  letter-spacing: 0.12em;
}

.garment-card--main small {
  color: #819286;
  font-size: 7px;
  letter-spacing: 0.13em;
}

.garment-card--tag {
  right: 13px;
  bottom: 30px;
  display: flex;
  align-items: center;
  gap: 13px;
  padding: 17px 20px;
  border-radius: 13px;
  transform: rotate(3deg);
}

.garment-card--tag > svg {
  width: 24px;
  color: #caaa8c;
}

.garment-card--tag div {
  display: grid;
  gap: 6px;
}

.garment-card--tag small {
  color: #8ca091;
  font-size: 7px;
  letter-spacing: 0.15em;
}

.garment-card--tag strong {
  color: #d9e0d8;
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.06em;
}

.story-seal {
  position: absolute;
  top: 17px;
  right: 42px;
  display: inline-flex;
  width: 52px;
  height: 52px;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  color: #b4957b;
  font-family: Georgia, serif;
  font-size: 16px;
  line-height: 0.9;
  text-align: center;
  border: 1px solid rgba(197, 167, 142, 0.35);
  border-radius: 50%;
}

.story-seal small {
  margin-top: 6px;
  font-size: 5px;
  letter-spacing: 0.08em;
}

.story-features {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  padding-top: 25px;
  border-top: 1px solid rgba(223, 231, 219, 0.09);
}

.story-features > div {
  display: flex;
  align-items: center;
  gap: 10px;
}

.story-features svg {
  width: 19px;
  flex: 0 0 auto;
  color: #a28d79;
}

.story-features span {
  display: grid;
  gap: 4px;
}

.story-features strong {
  color: #c7d0c7;
  font-size: 10px;
  font-weight: 500;
}

.story-features small {
  color: #718579;
  font-size: 8px;
}

.login-area {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  padding: 50px clamp(35px, 6vw, 90px);
}

.login-area__accent {
  position: absolute;
  top: -100px;
  right: -100px;
  width: 310px;
  height: 310px;
  border: 1px solid #e8ebe4;
  border-radius: 50%;
  box-shadow: 0 0 0 38px rgba(232, 235, 228, 0.35), 0 0 0 76px rgba(232, 235, 228, 0.18);
}

.login-box {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 400px;
}

.login-box__mobile-brand {
  display: none;
  margin-bottom: 50px;
}

.login-box__heading h2 {
  margin: 13px 0 10px;
  color: var(--ink);
  font-family: "Songti SC", "STSong", serif;
  font-size: 34px;
  font-weight: 600;
  letter-spacing: 0.04em;
}

.login-box__heading p {
  margin: 0;
  color: #858d85;
  font-size: 13px;
}

.login-form {
  display: grid;
  gap: 22px;
  margin-top: 38px;
}

.form-field {
  display: grid;
  gap: 10px;
}

.form-field__label {
  color: #4c5850;
  font-size: 12px;
  font-weight: 600;
}

.form-field__control {
  display: flex;
  height: 52px;
  align-items: center;
  gap: 11px;
  padding: 0 15px;
  background: #fff;
  border: 1px solid #dfe4dc;
  border-radius: 12px;
  transition: border-color 160ms ease, box-shadow 160ms ease;
}

.form-field__control:focus-within {
  border-color: #8da091;
  box-shadow: 0 0 0 4px rgba(115, 135, 122, 0.09);
}

.form-field__control > svg {
  width: 18px;
  flex: 0 0 auto;
  color: #8d978f;
}

.form-field__control input {
  width: 100%;
  min-width: 0;
  height: 100%;
  padding: 0;
  color: var(--ink);
  font-size: 13px;
  background: transparent;
  border: 0;
}

.form-field__control input::placeholder {
  color: #a6aca5;
}

.password-toggle {
  display: inline-flex;
  flex: 0 0 auto;
  padding: 5px;
  color: #8b958d;
  background: none;
  border: 0;
}

.password-toggle svg {
  width: 17px;
  height: 17px;
}

.login-submit {
  width: 100%;
  min-height: 51px;
  margin-top: 3px;
  font-size: 13px;
  letter-spacing: 0.05em;
}

.login-notice {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  margin-top: 23px;
  color: #8c948d;
  font-size: 10px;
}

.login-notice svg {
  width: 14px;
}

.login-box__footnote {
  margin: 54px 0 0;
  color: #a9afa8;
  font-size: 8px;
  letter-spacing: 0.14em;
  text-align: center;
}

.login-box__footnote span {
  margin: 0 6px;
  color: #c0a488;
}

@media (max-width: 1100px) {
  .login-page { grid-template-columns: minmax(430px, 1fr) minmax(400px, 0.9fr); }
  .story-features { gap: 10px; }
  .story-features small { display: none; }
  .garment-card--tag { right: 0; }
}

@media (max-width: 820px) {
  .login-page { display: block; }
  .login-story { display: none; }
  .login-area { min-height: 100vh; padding: 42px 24px; }
  .login-box { max-width: 420px; }
  .login-box__mobile-brand { display: block; }
}

@media (max-width: 480px) {
  .login-area { align-items: flex-start; padding: 30px 21px; }
  .login-box__mobile-brand { margin-bottom: 52px; }
  .login-box__heading h2 { font-size: 30px; }
  .login-form { margin-top: 31px; }
  .login-box__footnote { margin-top: 44px; }
}
</style>
