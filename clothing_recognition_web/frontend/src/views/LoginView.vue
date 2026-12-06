<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  CircleAlert,
  Eye,
  EyeOff,
  LoaderCircle,
  LockKeyhole,
  LogIn,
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
      <span class="login-doodle login-doodle--1" aria-hidden="true">👗</span>
      <span class="login-doodle login-doodle--2" aria-hidden="true">🧢</span>
      <span class="login-doodle login-doodle--3" aria-hidden="true">👟</span>
      <span class="login-doodle login-doodle--4" aria-hidden="true">👜</span>

      <div class="login-story__content">
        <span class="story-kicker"><span class="emoji-icon">✨</span> CUTE WARDROBE DETECTIVE</span>
        <h1>Q弹衣衣<br /><em>小侦探</em></h1>
        <p>上传一张衣服图片，<br />和小侦探一起认识它、记住它。</p>

        <div class="story-visual" aria-hidden="true">
          <div class="wardrobe-lines"><span /><span /><span /><span /></div>
          <div class="garment-card garment-card--main">
            <span class="garment-card__index">NO. 001</span>
            <span class="emoji-icon garment-emoji">👗</span>
            <div><strong>衣橱图鉴</strong><small>CUTE CLOSET</small></div>
          </div>
          <div class="garment-card garment-card--tag">
            <span class="emoji-icon">🔍</span>
            <div><small>FIND & TELL</small><strong>识别 · 归档 · 玩耍</strong></div>
          </div>
          <span class="story-seal">Q<br /><small>EST. 2026</small></span>
        </div>
      </div>

      <div class="story-features">
        <div><span class="emoji-icon">👕</span><span><strong>多模型识别</strong><small>一眼认出衣服品类</small></span></div>
        <div><span class="emoji-icon">🧢</span><span><strong>识别档案</strong><small>每次判断都记得住</small></span></div>
        <div><span class="emoji-icon">👜</span><span><strong>品类图鉴</strong><small>慢慢集齐衣橱图鉴</small></span></div>
      </div>
    </section>

    <section class="login-area">
      <div class="login-area__accent" aria-hidden="true" />
      <div class="login-box">
        <div class="login-box__mobile-brand"><AppLogo /></div>
        <div class="login-box__heading">
          <span class="eyebrow">HELLO, LITTLE DETECTIVE</span>
          <h2>欢迎回来</h2>
          <p>登录账号，和小侦探一起整理衣橱吧！</p>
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
            {{ loading ? '正在验证身份…' : '进入Q弹衣衣小侦探' }}
          </button>
        </form>

        <div class="login-notice"><span class="emoji-icon">🎀</span><span>管理员与普通用户共用登录入口 · 系统未开放注册</span></div>
        <p class="login-box__footnote">Q-TAN WARDROBE <span>·</span> CUTE DETECTIVE SYSTEM</p>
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

/* Monochrome editorial theme */
.login-page {
  background: #0a0a0b;
}

.login-story {
  color: #f1f0ec;
  background:
    linear-gradient(180deg, rgba(10, 10, 11, 0.18), rgba(8, 9, 10, 0.9)),
    repeating-linear-gradient(90deg, rgba(255, 255, 255, 0.035) 0 1px, transparent 1px 118px),
    repeating-linear-gradient(0deg, rgba(255, 255, 255, 0.018) 0 1px, transparent 1px 118px),
    radial-gradient(circle at 82% 20%, rgba(255, 255, 255, 0.06), transparent 32%),
    #0d0e10;
}

.login-story::before {
  position: absolute;
  left: -12px;
  bottom: 78px;
  color: transparent;
  font-family: Georgia, "Times New Roman", serif;
  font-size: clamp(120px, 15vw, 220px);
  font-weight: 400;
  letter-spacing: -0.06em;
  line-height: 1;
  content: "Q-TAN";
  -webkit-text-stroke: 1px rgba(255, 255, 255, 0.055);
  pointer-events: none;
}

.login-story::after {
  border-color: rgba(255, 255, 255, 0.06);
  box-shadow: 0 0 0 45px rgba(255, 255, 255, 0.012), 0 0 0 90px rgba(255, 255, 255, 0.008);
}

.story-kicker {
  color: #c7bfb2;
}

.login-story h1 {
  color: #f1f0ec;
  font-weight: 400;
  letter-spacing: 0.08em;
}

.login-story h1 em {
  color: #c7bfb2;
}

.login-story__content > p {
  color: #8e9095;
}

.wardrobe-lines {
  border-color: rgba(255, 255, 255, 0.07);
}

.wardrobe-lines span {
  border-right-color: rgba(255, 255, 255, 0.05);
}

.garment-card {
  background: rgba(255, 255, 255, 0.025);
  border-color: rgba(255, 255, 255, 0.1);
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.3);
}

.garment-card--main > svg {
  color: #c7bfb2;
}

.garment-card__index {
  color: #6f7176;
}

.garment-card--main strong {
  color: #f1f0ec;
  font-weight: 400;
}

.garment-card--main small,
.garment-card--tag small {
  color: #7f8186;
}

.garment-card--tag > svg {
  color: #c7bfb2;
}

.garment-card--tag strong {
  color: #deddd8;
  font-weight: 400;
}

.story-seal {
  color: #c7bfb2;
  border-color: rgba(199, 191, 178, 0.3);
}

.story-features {
  border-top-color: rgba(255, 255, 255, 0.08);
}

.story-features svg {
  color: #c7bfb2;
}

.story-features strong {
  color: #d8d7d2;
  font-weight: 400;
}

.story-features small {
  color: #6f7176;
}

.login-area {
  background:
    radial-gradient(circle at 100% 0, rgba(255, 255, 255, 0.035), transparent 26%),
    #0a0a0b;
}

.login-area__accent {
  border-color: rgba(255, 255, 255, 0.06);
  box-shadow: 0 0 0 38px rgba(255, 255, 255, 0.012), 0 0 0 76px rgba(255, 255, 255, 0.006);
}

.login-box__heading h2 {
  color: #f1f0ec;
  font-weight: 400;
}

.login-box__heading p {
  color: #8e9095;
}

.form-field__label {
  color: #b8b9bd;
  font-weight: 500;
}

.form-field__control {
  background: #121316;
  border-color: rgba(255, 255, 255, 0.12);
  border-radius: 2px;
}

.form-field__control:focus-within {
  border-color: rgba(255, 255, 255, 0.48);
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.12);
}

.form-field__control > svg {
  color: #7f8186;
}

.form-field__control input {
  color: #f1f0ec;
}

.form-field__control input::placeholder {
  color: #6f7178;
}

.password-toggle {
  color: #8e9095;
}

.login-submit {
  min-height: 51px;
  letter-spacing: 0.1em;
}

.login-notice {
  color: #7f8186;
}

.login-box__footnote {
  color: #63656a;
}

.login-box__footnote span {
  color: #c7bfb2;
}

/* Q版卡通涂鸦主题 */
.login-page {
  position: relative;
  overflow: hidden;
  background-color: #fffaf4;
  background-image: url("../assets/cartoon-clothes-pattern.svg");
  background-size: 420px 420px;
}

.login-story {
  overflow: hidden;
  color: #5f4d58;
  background:
    linear-gradient(150deg, rgba(255, 228, 239, 0.92), rgba(238, 231, 255, 0.88) 55%, rgba(226, 248, 238, 0.92)),
    url("../assets/cartoon-clothes-pattern.svg");
  background-size: cover, 420px 420px;
  border-right: 2px dashed #f0c3d7;
}

.login-story::before {
  left: -10px;
  bottom: 64px;
  color: transparent;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-size: clamp(110px, 14vw, 190px);
  font-weight: 800;
  letter-spacing: -0.02em;
  content: "Q-TAN";
  -webkit-text-stroke: 2px rgba(255, 158, 199, 0.16);
  opacity: 1;
}

.login-story::after {
  border-color: rgba(255, 255, 255, 0.6);
  box-shadow: 0 0 0 40px rgba(255, 255, 255, 0.16), 0 0 0 80px rgba(255, 255, 255, 0.09);
}

.login-story__top,
.login-story__content,
.story-features {
  position: relative;
  z-index: 2;
}

.story-kicker {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 7px 13px;
  color: #c06991;
  font-size: 8px;
  font-weight: 800;
  letter-spacing: 0.12em;
  background: rgba(255, 253, 249, 0.72);
  border: 1.5px dashed #f3b7ce;
  border-radius: 99px;
}

.story-kicker svg {
  display: none;
}

.login-story h1 {
  margin: 24px 0 18px;
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-size: clamp(46px, 5vw, 68px);
  font-weight: 800;
  line-height: 1.16;
  letter-spacing: 0.02em;
  text-shadow: 3px 4px 0 rgba(255, 255, 255, 0.55);
}

.login-story h1 em {
  color: #ff7fb0;
  font-style: normal;
  text-shadow: 3px 4px 0 rgba(255, 255, 255, 0.72);
}

.login-story__content > p {
  color: #8f7683;
  font-size: 13px;
  line-height: 1.9;
}

.wardrobe-lines {
  border-color: rgba(255, 255, 255, 0.5);
}

.wardrobe-lines span {
  border-right-color: rgba(255, 255, 255, 0.42);
}

.garment-card {
  background: rgba(255, 253, 249, 0.86);
  border: 2px dashed #f0bdd2;
  border-radius: 24px;
  box-shadow: 0 16px 32px rgba(214, 145, 174, 0.16);
}

.garment-card--main {
  transform: rotate(-2.5deg);
}

.garment-card--tag {
  transform: rotate(2deg);
}

.garment-emoji {
  display: block;
  margin: 17px 0 13px;
  font-size: 52px;
  filter: drop-shadow(0 6px 6px rgba(214, 145, 174, 0.16));
}

.garment-card__index {
  color: #c59cac;
  font-size: 7px;
  letter-spacing: 0.18em;
}

.garment-card--main strong {
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-size: 14px;
  font-weight: 800;
}

.garment-card--main small,
.garment-card--tag small {
  color: #b08e9c;
  font-size: 6px;
  letter-spacing: 0.1em;
}

.garment-card--tag > .emoji-icon {
  font-size: 25px;
}

.garment-card--tag strong {
  color: #6e5563;
  font-size: 10px;
  font-weight: 700;
}

.story-seal {
  color: #e2789f;
  background: #fff8fc;
  border: 2px dashed #f0b7cd;
  border-radius: 50%;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-size: 20px;
  font-weight: 800;
  transform: rotate(8deg);
}

.story-features {
  position: relative;
  z-index: 2;
  border-top: 2px dashed rgba(255, 255, 255, 0.7);
}

.story-features > div {
  padding: 10px 12px;
  background: rgba(255, 253, 249, 0.42);
  border: 1.5px dashed rgba(240, 183, 205, 0.72);
  border-radius: 16px;
}

.story-features .emoji-icon {
  font-size: 19px;
}

.story-features svg {
  display: none;
}

.story-features strong {
  color: #6b5260;
  font-size: 10px;
  font-weight: 800;
}

.story-features small {
  color: #a88a97;
}

.login-area {
  background:
    radial-gradient(circle at 100% 0, rgba(255, 228, 239, 0.52), transparent 32%),
    radial-gradient(circle at 0 100%, rgba(255, 244, 214, 0.5), transparent 36%),
    transparent;
}

.login-area__accent {
  border-color: rgba(255, 158, 199, 0.18);
  box-shadow: 0 0 0 38px rgba(255, 158, 199, 0.06), 0 0 0 76px rgba(201, 184, 255, 0.04);
}

.login-box__heading h2 {
  color: #5f4d58;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-size: 34px;
  font-weight: 800;
  text-shadow: 2px 3px 0 rgba(255, 255, 255, 0.7);
}

.login-box__heading p {
  color: #9a808d;
}

.form-field__label {
  color: #8d6f7d;
  font-weight: 700;
}

.form-field__control {
  background: #fffdf9;
  border: 2px solid #f2cede;
  border-radius: 18px;
  box-shadow: 0 5px 14px rgba(255, 143, 184, 0.06);
}

.form-field__control:focus-within {
  background: #fff;
  border-color: #ff9ec7;
  box-shadow: 0 0 0 4px rgba(255, 158, 199, 0.14);
}

.form-field__control > svg {
  color: #df8bab;
}

.form-field__control input {
  color: #5f4d58;
}

.form-field__control input::placeholder {
  color: #c2aab4;
}

.password-toggle {
  color: #c59cac;
}

.login-submit {
  min-height: 53px;
  font-family: "YouYuan", "幼圆", "Yuanti SC", "Microsoft YaHei", sans-serif;
  font-size: 14px;
  font-weight: 800;
  border-radius: 999px;
}

.login-notice {
  color: #ad8f9b;
}

.login-notice .emoji-icon {
  font-size: 13px;
}

.login-box__footnote {
  color: #b8a0aa;
}

.login-box__footnote span {
  color: #e88cb0;
}

.login-doodle {
  position: absolute;
  z-index: 1;
  font-size: 34px;
  opacity: 0.42;
  pointer-events: none;
  animation: doodle-float 5.2s ease-in-out infinite;
}

.login-doodle--1 {
  top: 17%;
  right: 10%;
}

.login-doodle--2 {
  top: 36%;
  right: 5%;
  font-size: 26px;
  animation-delay: 1.1s;
}

.login-doodle--3 {
  bottom: 23%;
  right: 12%;
  font-size: 29px;
  animation-delay: 2s;
}

.login-doodle--4 {
  top: 11%;
  left: 34%;
  font-size: 24px;
  animation-delay: 0.6s;
}

@keyframes doodle-float {
  0%, 100% { transform: translateY(0) rotate(-6deg); }
  50% { transform: translateY(-10px) rotate(7deg); }
}

@media (max-width: 1100px) {
  .login-doodle--4 { display: none; }
}

@media (max-width: 820px) {
  .login-page {
    background-image:
      radial-gradient(circle at 12% 8%, rgba(255, 228, 239, 0.8), transparent 40%),
      radial-gradient(circle at 88% 92%, rgba(226, 248, 238, 0.8), transparent 42%);
  }

  .login-doodle { display: none; }
}

@media (max-width: 480px) {
  .login-box__heading h2 { font-size: 30px; }
}
</style>
