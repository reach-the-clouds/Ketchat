<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="auth-tabs">
        <router-link to="/login" class="auth-tab">登录</router-link>
        <router-link to="/register" class="auth-tab active">注册</router-link>
      </div>
      <div class="auth-body">
        <div class="auth-illustration"></div>
        <div class="auth-form">
          <div class="auth-title">加入 Ketchat</div>
          <RegisterFlow @skip="onSkip" @activated="onActivated" />
          <div class="auth-links">
            <router-link to="/login" class="link">已经有账号？立即登录</router-link>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import RegisterFlow from '@/modules/auth/components/Register/RegisterFlow.vue'
const router = useRouter()
const onSkip = () => { router.push('/user/discover') }
const onActivated = () => { router.push('/user') }
</script>

<style scoped>
.auth-page { min-height: 100vh; display: flex; align-items: center; justify-content: center; background: #eef2f7; padding: 40px; }
.auth-card { width: 100%; max-width: 980px; background: #fff; border-radius: 16px; box-shadow: 0 10px 30px rgba(17, 24, 39, 0.08); overflow: hidden; }
.auth-tabs { display: flex; gap: 0; background: #f7f9fc; padding: 0 20px; border-bottom: 1px solid #e6eaf0; }
.auth-tab { flex: 0 0 auto; padding: 16px 24px; color: #6b7280; text-decoration: none; font-weight: 600; }
.auth-tab.active { color: #3b82f6; border-bottom: 2px solid #3b82f6; }
.auth-body { display: grid; grid-template-columns: 1.2fr 1.8fr; height: 560px; }
.auth-illustration { background: #f3f6fb; position: relative; }
.auth-illustration::before { content: ''; position: absolute; inset: 0; background-image: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="600" height="560"><rect width="100%" height="100%" fill="%23f3f6fb"/><circle cx="180" cy="180" r="110" fill="%23e5edf8"/><circle cx="320" cy="360" r="140" fill="%23eaf0f9"/></svg>'); background-size: cover; background-position: center; }
.auth-form { padding: 32px; display: flex; flex-direction: column; gap: 14px; }
.auth-title { font-size: 20px; font-weight: 700; color: #111827; margin-bottom: 10px; }
.auth-links { display: flex; justify-content: flex-end; }
.link { color: #3b82f6; text-decoration: none; font-weight: 700; transition: all 0.3s; position: relative; margin-left: 6px; }
.link::after { content: ''; position: absolute; bottom: -2px; left: 0; width: 0; height: 2px; background: #3b82f6; transition: width 0.3s; }
.link:hover::after { width: 100%; }
</style>
