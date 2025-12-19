<template>
  <div class="register-form-wrapper">
    <div class="register-steps">
      <button type="button" class="step" :class="{ active: step===1 }" @click="step=1">基本信息</button>
      <button type="button" class="step" :class="{ active: step===2 }" @click="goStep2">设置密码</button>
    </div>
    <form v-if="step===1" @submit.prevent="goStep2" class="register-form">
        <div class="form-group">
          <label for="username">用户名 <span class="required">*</span></label>
          <input
              id="username"
              v-model="formData.username"
              type="text"
              placeholder="请输入用户名（至少3个字符）"
              required
              minlength="3"
              :disabled="loading"
              @focus="clearError"
          />
        </div>

        <div class="form-group">
          <label for="nickname">昵称 <span class="required">*</span></label>
          <input
              id="nickname"
              v-model="formData.nickname"
              type="text"
              placeholder="请输入昵称"
              required
              :disabled="loading"
              @focus="clearError"
          />
        </div>

        <div class="form-row">
          <div class="form-group">
            <label for="email">邮箱</label>
            <div class="input-with-action">
              <input
                  id="email"
                  v-model="formData.email"
                  type="email"
                  placeholder="your@email.com"
                  :disabled="loading"
              />
              <button type="button" class="btn-mini" :disabled="!formData.email || cooldown>0 || sendingCode" @click="handleSendCode">
                {{ cooldown>0 ? `${cooldown}s` : '发送验证码' }}
              </button>
            </div>
            <div v-if="codeSent" class="input-with-action">
              <input v-model="verificationCode" type="text" placeholder="输入验证码" />
              <button type="button" class="btn-mini" @click="handleVerifyCode" :disabled="codeVerified">
                {{ codeVerified ? '已验证' : '验证' }}
              </button>
            </div>
          </div>

          <div class="form-group">
            <label for="phone">手机号</label>
            <input
                id="phone"
                v-model="formData.phone"
                type="tel"
                placeholder="手机号（可选）"
                :disabled="loading"
            />
          </div>
        </div>

        <transition name="fade">
          <div v-if="errorMessage" class="error-message">
            {{ errorMessage }}
          </div>
        </transition>

        <button type="submit" class="btn-primary" :disabled="!isStep1Valid">
          <span>下一步</span>
        </button>

        <div class="form-footer">
          <span>已有账号？</span>
          <router-link to="/login" class="link">立即登录</router-link>
        </div>
    </form>

    <form v-else-if="step===2" @submit.prevent="handleRegister" class="register-form">
      <div class="form-group">
        <label for="password">密码 <span class="required">*</span></label>
        <div class="password-wrapper">
          <input
              id="password"
              v-model="formData.password"
              :type="showPassword ? 'text' : 'password'"
              placeholder="至少6位密码"
              required
              minlength="6"
              :disabled="loading"
              @focus="clearError"
          />
          <button type="button" class="toggle-password" @click="showPassword = !showPassword" tabindex="-1">
            {{ showPassword ? '隐藏' : '显示' }}
          </button>
        </div>
      </div>

      <div class="form-group">
        <label for="password_confirm">确认密码 <span class="required">*</span></label>
        <div class="password-wrapper">
          <input
              id="password_confirm"
              v-model="formData.password_confirm"
              :type="showPasswordConfirm ? 'text' : 'password'"
              placeholder="请再次输入密码"
              required
              minlength="6"
              :disabled="loading"
              @focus="clearError"
          />
          <button type="button" class="toggle-password" @click="showPasswordConfirm = !showPasswordConfirm" tabindex="-1">
            {{ showPasswordConfirm ? '隐藏' : '显示' }}
          </button>
        </div>
        <p class="password-match" v-if="formData.password_confirm" :class="passwordMatch ? 'match' : 'no-match'">
          {{ passwordMatch ? '密码匹配' : '密码不匹配' }}
        </p>
      </div>
      <div class="step2-actions">
        <button type="button" class="btn-secondary" @click="backToStep1">上一步</button>
        <button type="submit" class="btn-primary" :disabled="loading || !isStep2Valid">
          <span v-if="loading" class="loader"></span>
          <span>{{ loading ? '注册中...' : '立即注册' }}</span>
        </button>
      </div>
    </form>

    <div v-else class="register-form">
      <div class="step2-title">本人脸登录激活（可选）</div>
      <p class="step2-hint">用于登录或敏感操作的额外安全验证。您也可以稍后在“人脸验证”页再激活。</p>
      <RealtimeFaceVerify ref="rtRef"/>
      <div class="step2-actions">
        <button class="btn-secondary" @click="skipActivateFace">稍后激活</button>
        <button class="btn-primary" @click="captureAndEnroll" :disabled="enrolling">
          <span v-if="enrolling" class="loader"></span>
          <span>{{ enrolling ? '激活中...' : '拍照并激活人脸' }}</span>
        </button>
      </div>
    </div>

    <el-dialog
      v-model="showFacePrompt"
      title="是否现在激活本人脸？"
      width="520px"
    >
      <p>为保护账户安全，部分敏感操作（修改密码、注销等）需要本人脸验证。您可以选择现在激活，或稍后在“人脸识别”页再激活。</p>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="skipActivateFace">稍后再说</el-button>
          <el-button type="primary" @click="goActivateFace">立即激活</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import {ref, computed} from 'vue'
import {register, sendVerificationCode, verifyCode} from '@/api/auth'
import {registerFace} from '@/api/face'
import RealtimeFaceVerify from '@/modules/face/components/RealtimeFaceVerify.vue'

const emit = defineEmits<{ (e: 'skip'): void; (e: 'activated'): void }>()

const formData = ref({
  username: '',
  nickname: '',
  email: '',
  phone: '',
  password: '',
  password_confirm: ''
})

const loading = ref(false)
const enrolling = ref(false)
const step = ref(1)
const rtRef = ref<any>(null)
const errorMessage = ref('')
const showPassword = ref(false)
const showPasswordConfirm = ref(false)
const showFacePrompt = ref(false)
const verificationCode = ref('')
const codeSent = ref(false)
const codeVerified = ref(false)
const sendingCode = ref(false)
const cooldown = ref(0)

const passwordStrength = computed(() => {
  const password = formData.value.password
  if (password.length === 0) return {width: '0%', class: '', text: ''}
  if (password.length < 6) return {width: '25%', class: 'weak', text: '密码强度：弱'}
  if (password.length < 8) return {width: '50%', class: 'fair', text: '密码强度：一般'}
  if (password.length < 12) return {width: '75%', class: 'good', text: '密码强度：良好'}
  return {width: '100%', class: 'strong', text: '密码强度：强'}
})

const passwordMatch = computed(() => {
  return formData.value.password && formData.value.password_confirm &&
      formData.value.password === formData.value.password_confirm
})

const isStep1Valid = computed(() => {
  return formData.value.username.length >= 3 &&
    formData.value.nickname.length > 0 &&
    (!formData.value.email || codeVerified.value)
})

const isStep2Valid = computed(() => {
  return formData.value.password.length >= 6 && passwordMatch.value
})

const clearError = () => {
  errorMessage.value = ''
}

const goStep2 = () => {
  if (!isStep1Valid.value) return
  step.value = 2
}

const startCooldown = (sec = 60) => {
  cooldown.value = sec
  const t = setInterval(() => {
    cooldown.value -= 1
    if (cooldown.value <= 0) clearInterval(t)
  }, 1000)
}

const handleSendCode = async () => {
  if (!formData.value.email || cooldown.value > 0) return
  sendingCode.value = true
  errorMessage.value = ''
  try {
    await sendVerificationCode({ email: formData.value.email })
    codeSent.value = true
    startCooldown(60)
  } catch (e: any) {
    errorMessage.value = e.message || '验证码发送失败'
  } finally {
    sendingCode.value = false
  }
}

const handleVerifyCode = async () => {
  if (!formData.value.email || !verificationCode.value) return
  errorMessage.value = ''
  try {
    await verifyCode({ email: formData.value.email, code: verificationCode.value })
    codeVerified.value = true
  } catch (e: any) {
    codeVerified.value = false
    errorMessage.value = e.message || '验证码校验失败'
  }
}

const handleRegister = async () => {
  if (formData.value.password !== formData.value.password_confirm) {
    errorMessage.value = '两次密码输入不一致'
    return
  }
  loading.value = true
  errorMessage.value = ''
  try {
    const response = await register(formData.value)
    localStorage.setItem('access_token', response.tokens.access)
    localStorage.setItem('refresh_token', response.tokens.refresh)
    localStorage.setItem('user', JSON.stringify(response.user))
    showFacePrompt.value = true
  } catch (error: any) {
    errorMessage.value = error.message || '注册失败，请稍后重试'
  } finally {
    loading.value = false
  }
}

const backToStep1 = () => {
  step.value = 1
}
const goActivateFace = () => {
  showFacePrompt.value = false;
  step.value = 3
}
const skipActivateFace = () => {
  showFacePrompt.value = false;
  emit('skip')
}

const captureAndEnroll = async () => {
  if (!rtRef.value) return
  enrolling.value = true
  try {
    const file: File | null = await rtRef.value.captureSnapshot()
    if (!file) {
      errorMessage.value = '拍照失败，请重试';
      enrolling.value = false;
      return
    }
    const form = new FormData()
    form.append('face_image', file)
    await registerFace(form)
    emit('activated')
  } catch (e: any) {
    errorMessage.value = e.message || '人脸激活失败，请重试或稍后在“人脸识别”页激活'
  } finally {
    enrolling.value = false
  }
}
</script>

<style scoped>
.register-form-wrapper { display: flex; flex-direction: column; gap: 16px; }
.register-steps { display: flex; gap: 8px; }
.step { padding: 8px 12px; border: 1px solid #e6eaf0; background: #f7f9fc; color: #6b7280; border-radius: 8px; font-weight: 600; }
.step.active { color: #3b82f6; border-color: #3b82f6; background: #eef6ff; }

.register-form { display: flex; flex-direction: column; gap: 12px; }

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 15px;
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

.required {
  color: #f5576c;
  font-weight: 700;
}

.field-hint {
  font-size: 12px;
  color: #888;
  margin: -4px 0 0 0;
  line-height: 1.4;
}

.form-group input {
  padding: 12px 14px;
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
  border-color: #3b82f6;
  box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.15);
  transform: translateY(-2px);
}

.form-group input:disabled {
  background-color: #f5f5f5;
  cursor: not-allowed;
}

.input-with-action { display: grid; grid-template-columns: 1fr auto; gap: 8px; align-items: center; }
.btn-mini { padding: 10px 12px; border-radius: 8px; border: 1px solid #e6eaf0; background: #f7f9fc; color: #3b82f6; font-weight: 700; }
.btn-mini:disabled { opacity: 0.6; cursor: not-allowed; }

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
  color: #3b82f6;
  font-weight: 600;
}

.toggle-password:hover {
  opacity: 1;
}

.password-strength {
  height: 4px;
  background: #e0e0e0;
  border-radius: 2px;
  overflow: hidden;
  margin-top: 8px;
}

.strength-bar {
  height: 100%;
  transition: all 0.3s;
  border-radius: 2px;
}

.strength-bar.weak {
  background: #ff4444;
}

.strength-bar.fair {
  background: #ffaa00;
}

.strength-bar.good {
  background: #00bb00;
}

.strength-bar.strong {
  background: #00aa00;
}

.password-hint {
  font-size: 12px;
  color: #666;
  margin: 4px 0 0;
}

.password-match {
  font-size: 12px;
  margin: 4px 0 0;
  font-weight: 600;
}

.password-match.match {
  color: #00bb00;
}

.password-match.no-match {
  color: #ff4444;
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
  color: #3b82f6;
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
  background: #3b82f6;
  transition: width 0.3s;
}

.link:hover::after {
  width: 100%;
}

.link:hover { color: #667eea; }

@media (max-width: 600px) { .form-row { grid-template-columns: 1fr; } }
</style>
