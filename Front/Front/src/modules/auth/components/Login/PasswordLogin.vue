<template>
  <form @submit.prevent="submit" class="login-form">
    <div class="form-group">
      <label for="username">用户名</label>
      <input id="username" v-model="username" type="text" placeholder="请输入用户名" :disabled="loading"/>
    </div>
    <div class="form-group">
      <label for="password">密码</label>
      <input id="password" v-model="password" :type="show ? 'text' : 'password'" placeholder="请输入密码"
             :disabled="loading"/>
      <button type="button" class="toggle-password" @click="show = !show">{{ show ? '隐藏' : '显示' }}</button>
    </div>
    <transition name="fade">
      <div v-if="error" class="error-message">{{ error }}</div>
    </transition>
    <button type="submit" class="btn-primary" :disabled="loading || !valid">
      <span v-if="loading" class="loader"></span>
      <span>{{ loading ? '登录中...' : '登录' }}</span>
    </button>
  </form>
</template>

<script setup lang="ts">
import {ref, computed} from 'vue'
import {login} from '@/api/auth'

const emit = defineEmits<{ (e: 'success', res: any): void }>()
const username = ref('')
const password = ref('')
const show = ref(false)
const loading = ref(false)
const error = ref('')
const valid = computed(() => username.value.length > 0 && password.value.length > 0)
const submit = async () => {
  if (!valid.value) return
  loading.value = true
  error.value = ''
  try {
    const res = await login({username: username.value, password: password.value})
    emit('success', res)
  } catch (e: any) {
    error.value = e.message || '登录失败，请稍后重试'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-form {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
  position: relative;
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

.toggle-password {
  position: absolute;
  right: 12px;
  top: 36px;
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
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.3), transparent);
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

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
