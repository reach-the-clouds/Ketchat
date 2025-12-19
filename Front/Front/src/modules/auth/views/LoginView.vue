<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="auth-tabs">
        <router-link to="/login" class="auth-tab active">登录</router-link>
        <router-link to="/register" class="auth-tab">注册</router-link>
      </div>
      <div class="auth-body">
        <div class="auth-illustration"></div>
        <div class="auth-form">
          <div class="auth-title">登录 Ketchat</div>
          <div class="login-tabs">
            <button 
              class="tab-button" 
              :class="{ active: activeTab === 'password' }"
              @click="switchTab('password')"
              type="button"
            >
              密码登录
            </button>
            <button 
              class="tab-button" 
              :class="{ active: activeTab === 'face' }"
              @click="switchTab('face')"
              type="button"
            >
              人脸登录
            </button>
          </div>
          <PasswordLogin v-if="activeTab === 'password'" @success="onAuthSuccess" />
          <FaceLogin v-if="activeTab === 'face'" @success="onAuthSuccess" />
          <div class="auth-links">
            <router-link to="/register" class="link">还没有账号？立即注册</router-link>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import PasswordLogin from '@/modules/auth/components/Login/PasswordLogin.vue'
import FaceLogin from '@/modules/auth/components/Login/FaceLogin.vue'

const router = useRouter()
const activeTab = ref<'password' | 'face'>('password')

const switchTab = (tab: 'password' | 'face') => {
  activeTab.value = tab
}

const onAuthSuccess = (response: any) => {
  localStorage.setItem('access_token', response.tokens.access)
  localStorage.setItem('refresh_token', response.tokens.refresh)
  localStorage.setItem('user', JSON.stringify(response.user))
  if (response.user.role === 'admin') {
    router.push('/admin')
  } else {
    router.push('/user')
  }
}
</script>

<style scoped>
.auth-page { min-height: 100vh; display: flex; align-items: center; justify-content: center; background: #eef2f7; padding: 40px; }
.auth-card { width: 100%; max-width: 980px; background: #fff; border-radius: 16px; box-shadow: 0 10px 30px rgba(17, 24, 39, 0.08); overflow: hidden; }
.auth-tabs { display: flex; gap: 0; background: #f7f9fc; padding: 0 20px; border-bottom: 1px solid #e6eaf0; }
.auth-tab { flex: 0 0 auto; padding: 16px 24px; color: #6b7280; text-decoration: none; font-weight: 600; }
.auth-tab.active { color: #3b82f6; border-bottom: 2px solid #3b82f6; }
.auth-body { display: grid; grid-template-columns: 1fr 1fr; }
.auth-illustration { background: #f3f6fb; position: relative; min-height: 460px; }
.auth-illustration::before { content: ''; position: absolute; inset: 0; background-image: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="600" height="460"><rect width="100%" height="100%" fill="%23f3f6fb"/><circle cx="160" cy="140" r="90" fill="%23e5edf8"/><circle cx="300" cy="260" r="120" fill="%23eaf0f9"/><rect x="120" y="170" width="360" height="220" rx="16" fill="%23dbe6f5"/></svg>'); background-size: cover; background-position: center; }
.auth-form { padding: 40px; display: flex; flex-direction: column; gap: 18px; }
.auth-title { font-size: 20px; font-weight: 700; color: #111827; margin-bottom: 6px; }
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px;
  position: relative;
  overflow: hidden;
}

/* 标签页样式 */
.login-tabs {
  display: flex;
  gap: 10px;
  margin-bottom: 18px;
  background: #f3f6fb;
  padding: 6px;
  border-radius: 8px;
}

.tab-button {
  flex: 0 0 auto;
  padding: 12px 20px;
  border: none;
  background: transparent;
  color: #666;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  border-radius: 8px;
  transition: all 0.3s;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.tab-button:hover {
  color: #667eea;
  background: rgba(102, 126, 234, 0.1);
}

.tab-button.active {
  background: white;
  color: #667eea;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}


/* 人脸登录样式 */
.face-login-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.camera-container {
  width: 100%;
  aspect-ratio: 4/3;
  border-radius: 16px;
  overflow: hidden;
  background: #f5f5f5;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  border: 2px solid #e0e0e0;
}

.camera-video {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.circle-guide {
  position: absolute;
  inset: 0;
  display: flex;
  justify-content: center;
  align-items: center;
  pointer-events: none;
}
.circle-guide::after {
  content: '';
  width: 70%;
  aspect-ratio: 1 / 1;
  border-radius: 50%;
  border: 3px solid rgba(255, 255, 255, 0.8);
  box-shadow: 0 0 20px rgba(0,0,0,0.3) inset;
}

.captured-image-container {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #000;
}

.captured-image {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.camera-placeholder {
  text-align: center;
  color: #999;
}


.camera-placeholder p {
  margin: 0;
  font-size: 14px;
  color: #666;
}

.face-login-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.face-login-actions button {
  flex: 1;
  min-width: 140px;
}

.btn-secondary {
  padding: 14px 20px;
  background: #f5f5f5;
  color: #667eea;
  border: 2px solid #e0e0e0;
  border-radius: 10px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.btn-secondary:hover:not(:disabled) {
  background: #eeeeee;
  border-color: #667eea;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.2);
}

.btn-secondary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}


.background-decoration {
  position: absolute;
  width: 100%;
  height: 100%;
  top: 0;
  left: 0;
  pointer-events: none;
  overflow: hidden;
}

.circle {
  position: absolute;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.1);
  animation: float 20s infinite;
}

.circle-1 {
  width: 300px;
  height: 300px;
  top: -150px;
  right: -150px;
  animation-delay: 0s;
}

.circle-2 {
  width: 200px;
  height: 200px;
  bottom: -100px;
  left: -100px;
  animation-delay: 5s;
}

.circle-3 {
  width: 150px;
  height: 150px;
  top: 50%;
  left: 10%;
  animation-delay: 10s;
}

@keyframes float {
  0%, 100% {
    transform: translate(0, 0) rotate(0deg);
  }
  33% {
    transform: translate(30px, -30px) rotate(120deg);
  }
  66% {
    transform: translate(-20px, 20px) rotate(240deg);
  }
}

.login-box {
  background: white;
  padding: 50px 40px;
  border-radius: 20px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.2);
  width: 100%;
  max-width: 520px;
  position: relative;
  z-index: 1;
  animation: slideUp 0.5s ease-out;
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(30px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.login-header {
  text-align: center;
  margin-bottom: 40px;
}

.logo {
  font-size: 48px;
  margin-bottom: 20px;
  animation: bounce 2s infinite;
}

@keyframes bounce {
  0%, 100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-10px);
  }
}

.login-title {
  color: #333;
  margin-bottom: 10px;
  font-size: 32px;
  font-weight: 700;
}

.login-subtitle {
  color: #666;
  font-size: 14px;
  margin: 0;
}

.login-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.form-group label {
  color: #555;
  font-weight: 600;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.icon {
  font-size: 16px;
}

.form-group input {
  padding: 14px 18px;
  border: 2px solid #e0e0e0;
  border-radius: 10px;
  font-size: 15px;
  transition: all 0.3s;
  width: 100%;
}

.form-group input:hover {
  border-color: #c0c0c0;
}

.form-group input:focus {
  outline: none;
  border-color: #667eea;
  box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.1);
  transform: translateY(-2px);
}

.form-group input:disabled {
  background-color: #f5f5f5;
  cursor: not-allowed;
}

.password-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}

.toggle-password {
  position: absolute;
  right: 12px;
  background: none;
  border: none;
  cursor: pointer;
  font-size: 12px;
  padding: 5px 8px;
  opacity: 0.6;
  transition: opacity 0.3s;
  color: #667eea;
  font-weight: 600;
}

.toggle-password:hover {
  opacity: 1;
}

.fade-enter-active, .fade-leave-active {
  transition: all 0.3s ease;
}

.fade-enter-from {
  opacity: 0;
  transform: translateY(-10px);
}

.fade-leave-to {
  opacity: 0;
  transform: translateY(10px);
}

.error-message {
  color: #e74c3c;
  font-size: 13px;
  padding: 12px 16px;
  background: linear-gradient(135deg, #fff5f5 0%, #ffe5e5 100%);
  border: 1px solid #ffcdd2;
  border-radius: 10px;
  text-align: center;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-weight: 500;
}

.error-icon {
  font-size: 16px;
}

.btn-primary {
  padding: 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 10px;
  font-size: 16px;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.3s;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  position: relative;
  overflow: hidden;
}

.btn-primary::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
  transition: left 0.5s;
}

.btn-primary:hover:not(:disabled)::before {
  left: 100%;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-3px);
  box-shadow: 0 8px 25px rgba(102, 126, 234, 0.5);
}

.btn-primary:active:not(:disabled) {
  transform: translateY(-1px);
}

.btn-primary:disabled {
  opacity: 0.7;
  cursor: not-allowed;
  background: linear-gradient(135deg, #9e9e9e 0%, #757575 100%);
}

.loader {
  width: 16px;
  height: 16px;
  border: 2px solid #ffffff;
  border-top-color: transparent;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

.login-footer {
  display: none;
}

.link {
  color: #667eea;
  text-decoration: none;
  font-weight: 700;
  transition: all 0.3s;
  position: relative;
  margin-left: 6px;
}

.link::after {
  content: '';
  position: absolute;
  bottom: -2px;
  left: 0;
  width: 0;
  height: 2px;
  background: #667eea;
  transition: width 0.3s;
}

.link:hover::after {
  width: 100%;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.form-footer {
  text-align: center;
  color: #666;
  font-size: 14px;
  margin-top: 20px;
}

.form-footer span {
  margin-right: 5px;
}

.link {
  color: #667eea;
  text-decoration: none;
  font-weight: 700;
  transition: all 0.3s;
  position: relative;
}

.link::after {
  content: '';
  position: absolute;
  bottom: -2px;
  left: 0;
  width: 0;
  height: 2px;
  background: #667eea;
  transition: width 0.3s;
}

.link:hover::after {
  width: 100%;
}

.link:hover {
  color: #764ba2;
}

@media (max-width: 480px) {
  .login-box {
    padding: 40px 30px;
  }
  
  .login-title {
    font-size: 28px;
  }
  
  .circle {
    display: none;
  }
}
</style>
