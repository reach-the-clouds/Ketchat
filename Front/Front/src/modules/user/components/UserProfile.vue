<template>
  <div class="user-profile">
    <div class="profile-header">
      <h2>个人资料</h2>
      <p class="subtitle">完善你的个人信息</p>
    </div>

    <div v-if="loading" class="loading-state">
      <div class="spinner"></div>
      <p>加载中...</p>
    </div>

    <div v-else class="profile-content">
      <form @submit.prevent="handleSubmit" class="profile-form">
        <!-- 昵称 -->
        <div class="form-group">
          <label for="nickname">昵称</label>
          <input
            id="nickname"
            v-model="formData.nickname"
            type="text"
            placeholder="请输入昵称"
            :disabled="saving"
          />
        </div>

        <!-- 性别 -->
        <div class="form-group">
          <label for="gender">性别</label>
          <select id="gender" v-model="formData.gender" :disabled="saving">
            <option value="male">男</option>
            <option value="female">女</option>
            <option value="other">其他</option>
          </select>
        </div>

        <!-- 生日 -->
        <div class="form-group">
          <label for="birthday">生日</label>
          <input
            id="birthday"
            v-model="formData.birthday"
            type="date"
            :disabled="saving"
          />
        </div>

        <!-- 所在地 -->
        <div class="form-group">
          <label for="location">所在地</label>
          <input
            id="location"
            v-model="formData.location"
            type="text"
            placeholder="请输入所在地"
            :disabled="saving"
          />
        </div>

        <!-- 个人简介 -->
        <div class="form-group">
          <label for="bio">个人简介</label>
          <textarea
            id="bio"
            v-model="formData.bio"
            rows="4"
            placeholder="介绍一下自己吧..."
            :disabled="saving"
          ></textarea>
        </div>

        <!-- 头像URL -->
        <div class="form-group">
          <label for="avatar_url">头像URL</label>
          <input
            id="avatar_url"
            v-model="formData.avatar_url"
            type="url"
            placeholder="请输入头像URL"
            :disabled="saving"
          />
          <div v-if="formData.avatar_url" class="avatar-preview">
            <img :src="formData.avatar_url" alt="头像预览" @error="handleImageError" />
          </div>
        </div>

        <!-- 成功消息 -->
        <transition name="fade">
          <div v-if="successMessage" class="success-message">
            {{ successMessage }}
          </div>
        </transition>

        <!-- 错误消息 -->
        <transition name="fade">
          <div v-if="errorMessage" class="error-message">
            {{ errorMessage }}
          </div>
        </transition>

        <!-- 提交按钮 -->
        <div class="form-actions">
          <button type="submit" class="btn-primary" :disabled="saving">
            <span v-if="saving" class="loader"></span>
            <span>{{ saving ? '保存中...' : '保存修改' }}</span>
          </button>
        </div>
      </form>

      <!-- 账户信息 -->
      <div class="account-info">
        <h3>账户信息</h3>
        <div class="info-item">
          <span class="label">用户名</span>
          <span class="value">{{ user?.username }}</span>
        </div>
        <div class="info-item">
          <span class="label">邮箱</span>
          <span class="value">{{ user?.email || '未设置' }}</span>
        </div>
        <div class="info-item">
          <span class="label">手机号</span>
          <span class="value">{{ user?.phone || '未设置' }}</span>
        </div>
        <div class="info-item">
          <span class="label">注册时间</span>
          <span class="value">{{ formatDate(user?.date_joined) }}</span>
        </div>
        <div v-if="profile?.updated_at" class="info-item">
          <span class="label">更新时间</span>
          <span class="value">{{ formatDate(profile?.updated_at) }}</span>
        </div>

        <!-- 修改密码按钮 -->
        <button @click="showPasswordModal = true" class="btn-secondary">修改密码</button>
        
        <!-- 绑定联系方式按钮 -->
        <button @click="openContactModal" class="btn-secondary">绑定联系方式</button>
        
        <!-- 注销账户按钮 -->
        <button @click="showDeleteAccountModal = true" class="btn-danger">注销账户</button>
      </div>
    </div>

    <!-- 修改密码弹窗 -->
    <div v-if="showPasswordModal" class="modal-overlay" @click.self="closePasswordModal">
      <div class="modal-content">
        <div class="modal-header">
          <h3>修改密码</h3>
          <button class="close-btn" @click="closePasswordModal">×</button>
        </div>
        <form @submit.prevent="handleChangePassword" class="modal-form">
          <div class="form-group">
            <label for="old_password">旧密码</label>
            <input
              id="old_password"
              v-model="passwordForm.old_password"
              type="password"
              placeholder="请输入旧密码"
              :disabled="changingPassword"
            />
          </div>
          <div class="form-group">
            <label for="new_password">新密码</label>
            <input
              id="new_password"
              v-model="passwordForm.new_password"
              type="password"
              placeholder="请输入新密码（至少6个字符）"
              :disabled="changingPassword"
            />
          </div>
          <div class="form-group">
            <label for="new_password_confirm">确认新密码</label>
            <input
              id="new_password_confirm"
              v-model="passwordForm.new_password_confirm"
              type="password"
              placeholder="请再次输入新密码"
              :disabled="changingPassword"
            />
          </div>
          <div class="form-group">
            <label for="password_face">人脸验证照片</label>
            <input id="password_face" type="file" accept="image/jpeg,image/png" @change="onPasswordFaceChange" :disabled="changingPassword" />
          </div>
          <div v-if="passwordFacePreviewUrl" class="form-group">
            <label>照片预览</label>
            <img :src="passwordFacePreviewUrl || undefined" alt="预览" class="face-preview" />
          </div>
          <div class="form-group">
            <label>匹配阈值（越低越严格）</label>
            <div class="slider-row">
              <input type="range" min="0.3" max="0.9" step="0.01" v-model.number="passwordThreshold" />
              <span class="slider-value">{{ passwordThreshold.toFixed(2) }}</span>
            </div>
          </div>
          
          <transition name="fade">
            <div v-if="passwordError" class="error-message">
              {{ passwordError }}
            </div>
          </transition>

          <div class="modal-actions">
            <button type="button" class="btn-cancel" @click="closePasswordModal" :disabled="changingPassword">
              取消
            </button>
            <button type="submit" class="btn-primary" :disabled="changingPassword || !isPasswordFormValid">
              <span v-if="changingPassword" class="loader"></span>
              <span>{{ changingPassword ? '修改中...' : '确认修改' }}</span>
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 绑定联系方式弹窗 -->
    <div v-if="showContactModal" class="modal-overlay" @click.self="closeContactModal">
      <div class="modal-content">
        <div class="modal-header">
          <h3>绑定联系方式</h3>
          <button class="close-btn" @click="closeContactModal">×</button>
        </div>
        <form @submit.prevent="handleUpdateContact" class="modal-form">
          <div class="form-group">
            <label for="email">邮箱</label>
            <input
              id="email"
              v-model="contactForm.email"
              type="email"
              placeholder="请输入邮箱地址"
              :disabled="updatingContact"
            />
          </div>
          <div class="form-group">
            <label for="phone">手机号</label>
            <input
              id="phone"
              v-model="contactForm.phone"
              type="tel"
              placeholder="请输入手机号"
              :disabled="updatingContact"
            />
          </div>
          
          <transition name="fade">
            <div v-if="contactError" class="error-message">
              {{ contactError }}
            </div>
          </transition>

          <div class="modal-actions">
            <button type="button" class="btn-cancel" @click="closeContactModal" :disabled="updatingContact">
              取消
            </button>
            <button type="submit" class="btn-primary" :disabled="updatingContact">
              <span v-if="updatingContact" class="loader"></span>
              <span>{{ updatingContact ? '保存中...' : '保存' }}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
    
        <!-- 注销账户弹窗 -->
        <div v-if="showDeleteAccountModal" class="modal-overlay" @click.self="closeDeleteAccountModal">
      <div class="modal-content">
        <div class="modal-header">
          <h3>注销账户</h3>
          <button class="close-btn" @click="closeDeleteAccountModal">×</button>
        </div>
        <form @submit.prevent="handleDeleteAccount" class="modal-form">
          <div class="warning-box">
            <h4>警告：此操作不可逆！</h4>
            <p>注销账户后，您的所有数据将被永久删除，包括：</p>
            <ul>
              <li>个人资料和头像</li>
              <li>所有动态和评论</li>
              <li>好友关系</li>
              <li>聊天记录</li>
              <li>人脸识别数据</li>
            </ul>
            <p class="warning-text">这些数据一旦删除，将无法恢复！</p>
          </div>
          
          <div class="form-group">
            <label for="delete_password">确认密码</label>
            <input
              id="delete_password"
              v-model="deleteAccountForm.password"
              type="password"
              placeholder="请输入您的账户密码以确认注销"
              :disabled="deletingAccount"
            />
          </div>
          
          <div class="form-group">
            <label class="checkbox-label">
              <input 
                type="checkbox" 
                v-model="deleteAccountConfirm"
                :disabled="deletingAccount"
              />
              <span>我已了解注销账户的后果，并确认要注销此账户</span>
            </label>
          </div>
          <div class="form-group">
            <label for="delete_face">人脸验证照片</label>
            <input id="delete_face" type="file" accept="image/jpeg,image/png" @change="onDeleteFaceChange" :disabled="deletingAccount" />
          </div>
          <div v-if="deleteFacePreviewUrl" class="form-group">
            <label>照片预览</label>
            <img :src="deleteFacePreviewUrl || undefined" alt="预览" class="face-preview" />
          </div>
          <div class="form-group">
            <label>匹配阈值（越低越严格）</label>
            <div class="slider-row">
              <input type="range" min="0.3" max="0.9" step="0.01" v-model.number="deleteThreshold" />
              <span class="slider-value">{{ deleteThreshold.toFixed(2) }}</span>
            </div>
          </div>
          
          <transition name="fade">
            <div v-if="deleteAccountError" class="error-message">
              {{ deleteAccountError }}
            </div>
          </transition>

          <div class="modal-actions">
            <button type="button" class="btn-cancel" @click="closeDeleteAccountModal" :disabled="deletingAccount">
              取消
            </button>
            <button 
              type="submit" 
              class="btn-danger-primary" 
              :disabled="deletingAccount || !deleteAccountConfirm || !deleteAccountForm.password"
            >
              <span v-if="deletingAccount" class="loader"></span>
              <span>{{ deletingAccount ? '注销中...' : '确认注销' }}</span>
            </button>
          </div>
        </form>
        </div>
      </div>
    </div>
    
    <div class="profile-form">
      <h3>隐私设置</h3>
      <div class="form-group">
        <label class="checkbox-label">
          <input type="checkbox" v-model="privacySettings.allow_face_tag" />
          <span>允许在好友动态中被人脸识别建议@</span>
        </label>
      </div>
      <div class="form-group">
        <label class="checkbox-label">
          <input type="checkbox" v-model="privacySettings.require_face_for_friend_requests" />
          <span>好友请求需要本人人脸核验</span>
        </label>
      </div>
      <div class="form-actions">
        <button class="btn-primary" @click="savePrivacy">保存隐私设置</button>
      </div>
    </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { 
  getUserProfile, updateUserProfile, changePasswordWithFace, updateContact, deleteAccountWithFace,
  getPrivacySettings, updatePrivacySettings,
  type UserProfile, type ChangePasswordData, type UpdateContactData, type DeleteAccountData
} from '@/api/auth'

const router = useRouter()

const loading = ref(true)
const saving = ref(false)
const successMessage = ref('')
const errorMessage = ref('')
const profile = ref<UserProfile | null>(null)
const user = ref<any>(null)

// 修改密码相关
const showPasswordModal = ref(false)
const changingPassword = ref(false)
const passwordError = ref('')
const passwordForm = ref<ChangePasswordData>({
  old_password: '',
  new_password: '',
  new_password_confirm: ''
})
const passwordFaceFile = ref<File | null>(null)
const passwordFacePreviewUrl = ref<string | null>(null)
const passwordThreshold = ref(0.6)

// 绑定联系方式相关
const showContactModal = ref(false)
const updatingContact = ref(false)
const contactError = ref('')
const contactForm = ref<UpdateContactData>({
  email: '',
  phone: ''
})

// 注销账户相关
const showDeleteAccountModal = ref(false)
const deletingAccount = ref(false)
const deleteAccountError = ref('')
const deleteAccountConfirm = ref(false)
const deleteAccountForm = ref<DeleteAccountData>({
  password: ''
})
const deleteFaceFile = ref<File | null>(null)
const deleteFacePreviewUrl = ref<string | null>(null)
const deleteThreshold = ref(0.6)

const formData = ref({
  nickname: '',
  gender: 'other' as 'male' | 'female' | 'other',
  birthday: '',
  location: '',
  bio: '',
  avatar_url: ''
})
const privacySettings = ref<{ allow_face_tag: boolean; require_face_for_friend_requests: boolean }>({ allow_face_tag: true, require_face_for_friend_requests: false })

onMounted(async () => {
  // 获取用户信息
  const userStr = localStorage.getItem('user')
  if (userStr) {
    user.value = JSON.parse(userStr)
  }

  // 加载用户资料
  await loadProfile()
  try {
    privacySettings.value = await getPrivacySettings()
  } catch (e) {}
})

const loadProfile = async () => {
  try {
    loading.value = true
    profile.value = await getUserProfile()
    
    // 填充表单数据
    formData.value = {
      nickname: profile.value.nickname || '',
      gender: profile.value.gender || 'other',
      birthday: profile.value.birthday || '',
      location: profile.value.location || '',
      bio: profile.value.bio || '',
      avatar_url: profile.value.avatar_url || ''
    }
  } catch (error: any) {
    errorMessage.value = error.message || '加载资料失败'
  } finally {
    loading.value = false
  }
}

const savePrivacy = async () => {
  try {
    await updatePrivacySettings(privacySettings.value)
    successMessage.value = '隐私设置已更新'
    setTimeout(() => { successMessage.value = '' }, 2000)
  } catch (e: any) {
    errorMessage.value = e.message || '隐私设置更新失败'
  }
}

const handleSubmit = async () => {
  saving.value = true
  successMessage.value = ''
  errorMessage.value = ''

  try {
    // 处理空字符串字段，将其转换为 null
    const submitData: any = { ...formData.value }
    if (submitData.birthday === '') {
      submitData.birthday = null
    }
    if (submitData.avatar_url === '') {
      submitData.avatar_url = null
    }
    if (submitData.bio === '') {
      submitData.bio = null
    }
    if (submitData.location === '') {
      submitData.location = null
    }
    if (submitData.nickname === '') {
      submitData.nickname = null
    }
    
    console.log('提交的数据:', submitData)
    const response = await updateUserProfile(submitData)
    console.log('服务器响应:', response)
    profile.value = response.profile
    successMessage.value = response.message || '保存成功'
    
    // 更新 localStorage 中的用户信息，使侧边栏立即刷新
    const storedUser = localStorage.getItem('user')
    if (storedUser) {
      const user = JSON.parse(storedUser)
      const updatedUser = {
        ...user,
        nickname: response.profile.nickname,
        gender: response.profile.gender,
        avatar_url: response.profile.avatar_url,
        bio: response.profile.bio,
        birthday: response.profile.birthday,
        location: response.profile.location
      }
      localStorage.setItem('user', JSON.stringify(updatedUser))
      
      // 触发自定义事件，通知其他组件更新
      window.dispatchEvent(new CustomEvent('user-profile-updated', { 
        detail: updatedUser 
      }))
    }
    
    // 3秒后清除成功消息
    setTimeout(() => {
      successMessage.value = ''
    }, 3000)
  } catch (error: any) {
    console.error('保存失败:', error)
    console.error('错误详情:', error.response)
    errorMessage.value = error.response?.data?.error || error.message || '保存失败，请稍后重试'
  } finally {
    saving.value = false
  }
}

const handleImageError = (e: Event) => {
  const target = e.target as HTMLImageElement
  target.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="100" height="100"%3E%3Crect fill="%23ddd" width="100" height="100"/%3E%3Ctext fill="%23999" x="50%25" y="50%25" text-anchor="middle" dominant-baseline="middle" font-size="14"%3E加载失败%3C/text%3E%3C/svg%3E'
}

const formatDate = (dateString?: string) => {
  if (!dateString) return '未知'
  const date = new Date(dateString)
  return date.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

// 密码表单验证
const isPasswordFormValid = computed(() => {
  return passwordForm.value.old_password.length > 0 &&
         passwordForm.value.new_password.length >= 6 &&
         passwordForm.value.new_password_confirm.length > 0
})

// 关闭密码弹窗
const closePasswordModal = () => {
  showPasswordModal.value = false
  passwordForm.value = {
    old_password: '',
    new_password: '',
    new_password_confirm: ''
  }
  passwordError.value = ''
  passwordFaceFile.value = null
  if (passwordFacePreviewUrl.value) {
    URL.revokeObjectURL(passwordFacePreviewUrl.value)
    passwordFacePreviewUrl.value = null
  }
}

// 修改密码
const handleChangePassword = async () => {
  if (passwordForm.value.new_password !== passwordForm.value.new_password_confirm) {
    passwordError.value = '两次密码输入不一致'
    return
  }
  if (!passwordFaceFile.value) {
    passwordError.value = '请上传用于验证的人脸照片'
    return
  }

  changingPassword.value = true
  passwordError.value = ''

  try {
    const response = await changePasswordWithFace(passwordForm.value, passwordFaceFile.value!, passwordThreshold.value)
    
    // 密码修改成功，清除本地存储并跳转到登录页
    alert(response.message)
    localStorage.clear()
    router.push('/login')
  } catch (error: any) {
    passwordError.value = error.message || '修改密码失败'
  } finally {
    changingPassword.value = false
  }
}

// 关闭联系方式弹窗
const closeContactModal = () => {
  showContactModal.value = false
  contactForm.value = {
    email: user.value?.email || '',
    phone: user.value?.phone || ''
  }
  contactError.value = ''
}

// 更新联系方式
const handleUpdateContact = async () => {
  updatingContact.value = true
  contactError.value = ''

  try {
    const response = await updateContact(contactForm.value)
    
    // 更新本地存储的用户信息
    user.value = response.user
    localStorage.setItem('user', JSON.stringify(response.user))
    
    successMessage.value = response.message
    closeContactModal()
    
    // 3秒后清除成功消息
    setTimeout(() => {
      successMessage.value = ''
    }, 3000)
  } catch (error: any) {
    contactError.value = error.message || '更新联系方式失败'
  } finally {
    updatingContact.value = false
  }
}

// 打开联系方式弹窗时初始化表单
const openContactModal = () => {
  contactForm.value = {
    email: user.value?.email || '',
    phone: user.value?.phone || ''
  }
  showContactModal.value = true
}

// 关闭注销账户弹窗
const closeDeleteAccountModal = () => {
  showDeleteAccountModal.value = false
  deleteAccountForm.value.password = ''
  deleteAccountConfirm.value = false
  deleteAccountError.value = ''
  deleteFaceFile.value = null
  if (deleteFacePreviewUrl.value) {
    URL.revokeObjectURL(deleteFacePreviewUrl.value)
    deleteFacePreviewUrl.value = null
  }
}

// 注销账户
const handleDeleteAccount = async () => {
  if (!deleteAccountConfirm.value) {
    deleteAccountError.value = '请先确认了解注销账户的后果'
    return
  }
  
  if (!deleteAccountForm.value.password) {
    deleteAccountError.value = '请输入密码以确认注销'
    return
  }
  if (!deleteFaceFile.value) {
    deleteAccountError.value = '请上传用于验证的人脸照片'
    return
  }
  
  // 二次确认
  const confirmed = confirm('您确定要注销账户吗？此操作不可逆，所有数据将被永久删除！')
  if (!confirmed) {
    return
  }
  
  deletingAccount.value = true
  deleteAccountError.value = ''
  
  try {
    const response = await deleteAccountWithFace(deleteAccountForm.value, deleteFaceFile.value!, deleteThreshold.value)
    
    // 注销成功，清除本地存储并跳转到登录页
    alert(response.message || '账户已成功注销')
    localStorage.clear()
    router.push('/login')
  } catch (error: any) {
    deleteAccountError.value = error.message || '注销账户失败'
  } finally {
    deletingAccount.value = false
  }
}

const onPasswordFaceChange = (e: Event) => {
  const input = e.target as HTMLInputElement
  if (input.files && input.files[0]) {
    passwordFaceFile.value = input.files[0]
    if (passwordFacePreviewUrl.value) {
      URL.revokeObjectURL(passwordFacePreviewUrl.value)
    }
    passwordFacePreviewUrl.value = URL.createObjectURL(passwordFaceFile.value)
  }
}

const onDeleteFaceChange = (e: Event) => {
  const input = e.target as HTMLInputElement
  if (input.files && input.files[0]) {
    deleteFaceFile.value = input.files[0]
    if (deleteFacePreviewUrl.value) {
      URL.revokeObjectURL(deleteFacePreviewUrl.value)
    }
    deleteFacePreviewUrl.value = URL.createObjectURL(deleteFaceFile.value)
  }
}
</script>

<style scoped>
.user-profile {
  max-width: 900px;
  margin: 0 auto;
}

.profile-header {
  margin-bottom: 32px;
}

.profile-header h2 {
  font-size: 28px;
  font-weight: 600;
  color: #1f1f1f;
  margin: 0 0 8px 0;
}

.subtitle {
  font-size: 16px;
  color: #8c8c8c;
  margin: 0;
}

.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  background: white;
  border-radius: 12px;
}

.spinner {
  width: 40px;
  height: 40px;
  border: 4px solid #f0f0f0;
  border-top-color: #667eea;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin-bottom: 16px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.loading-state p {
  color: #8c8c8c;
  font-size: 14px;
  margin: 0;
}

.profile-content {
  display: grid;
  grid-template-columns: 1fr 350px;
  gap: 24px;
}

.profile-form {
  background: white;
  padding: 32px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.form-group {
  margin-bottom: 24px;
}

.form-group label {
  display: block;
  font-size: 14px;
  font-weight: 600;
  color: #1f1f1f;
  margin-bottom: 8px;
}

.form-group input,
.form-group select,
.form-group textarea {
  width: 100%;
  padding: 10px 12px;
  font-size: 14px;
  border: 1px solid #d9d9d9;
  border-radius: 6px;
  transition: all 0.2s;
  font-family: inherit;
}

.form-group input:focus,
.form-group select:focus,
.form-group textarea:focus {
  outline: none;
  border-color: #667eea;
  box-shadow: 0 0 0 2px rgba(102, 126, 234, 0.1);
}

.form-group input:disabled,
.form-group select:disabled,
.form-group textarea:disabled {
  background: #f5f5f5;
  cursor: not-allowed;
}

.face-preview { max-width: 100%; max-height: 200px; border-radius: 8px; border: 1px solid #e5e5e5; }
.slider-row { display: flex; align-items: center; gap: 10px; }
.slider-value { font-weight: 600; color: #1f1f1f; }

.form-group textarea {
  resize: vertical;
  min-height: 100px;
}

.avatar-preview {
  margin-top: 12px;
  display: flex;
  justify-content: center;
}

.avatar-preview img {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  object-fit: cover;
  border: 3px solid #f0f0f0;
}

.success-message {
  padding: 12px 16px;
  background: #f6ffed;
  border: 1px solid #b7eb8f;
  border-radius: 6px;
  color: #52c41a;
  font-size: 14px;
  margin-bottom: 16px;
}

.error-message {
  padding: 12px 16px;
  background: #fff2f0;
  border: 1px solid #ffccc7;
  border-radius: 6px;
  color: #ff4d4f;
  font-size: 14px;
  margin-bottom: 16px;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.form-actions {
  margin-top: 32px;
  display: flex;
  justify-content: flex-start;
}

.btn-primary {
  padding: 12px 32px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 8px;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.loader {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

/* 账户信息 */
.account-info {
  background: white;
  padding: 32px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  height: fit-content;
}

.account-info h3 {
  font-size: 18px;
  font-weight: 600;
  color: #1f1f1f;
  margin: 0 0 20px 0;
  padding-bottom: 16px;
  border-bottom: 1px solid #f0f0f0;
}

.info-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid #f5f5f5;
}

.info-item:last-child {
  border-bottom: none;
}

.info-item .label {
  font-size: 14px;
  color: #8c8c8c;
}

.info-item .value {
  font-size: 14px;
  color: #1f1f1f;
  font-weight: 500;
  text-align: right;
}

/* 响应式 */
@media (max-width: 1024px) {
  .profile-content {
    grid-template-columns: 1fr;
  }
}

/* 账户操作按钮 */
.account-info .btn-secondary {
  width: 100%;
  padding: 10px;
  margin-top: 12px;
  background: white;
  border: 1px solid #667eea;
  border-radius: 6px;
  color: #667eea;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.account-info .btn-secondary:hover {
  background: #667eea;
  color: white;
}

.account-info .btn-danger {
  width: 100%;
  padding: 10px;
  margin-top: 12px;
  background: white;
  border: 1px solid #ff4d4f;
  border-radius: 6px;
  color: #ff4d4f;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.account-info .btn-danger:hover {
  background: #ff4d4f;
  color: white;
}

/* 弹窗样式 */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  background: white;
  border-radius: 12px;
  width: 90%;
  max-width: 500px;
  max-height: 80vh;
  overflow-y: auto;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  border-bottom: 1px solid #f0f0f0;
}

.modal-header h3 {
  font-size: 18px;
  font-weight: 600;
  color: #1f1f1f;
  margin: 0;
}

.close-btn {
  background: none;
  border: none;
  font-size: 28px;
  color: #8c8c8c;
  cursor: pointer;
  line-height: 1;
  padding: 0;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
  transition: all 0.2s;
}

.close-btn:hover {
  background: #f5f5f5;
  color: #1f1f1f;
}

.modal-form {
  padding: 24px;
}

.modal-actions {
  display: flex;
  gap: 12px;
  margin-top: 24px;
  justify-content: flex-end;
}

.btn-cancel {
  padding: 10px 24px;
  background: white;
  border: 1px solid #d9d9d9;
  border-radius: 6px;
  color: #595959;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-cancel:hover:not(:disabled) {
  border-color: #667eea;
  color: #667eea;
}

.btn-cancel:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* 警告框样式 */
.warning-box {
  background: #fff7e6;
  border: 2px solid #ffa940;
  border-radius: 8px;
  padding: 20px;
  margin-bottom: 20px;
}

.warning-box h4 {
  color: #d46b08;
  font-size: 16px;
  font-weight: 600;
  margin: 0 0 12px 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.warning-box p {
  color: #595959;
  font-size: 14px;
  margin: 8px 0;
  line-height: 1.6;
}

.warning-box ul {
  margin: 12px 0;
  padding-left: 20px;
  color: #595959;
}

.warning-box li {
  margin: 6px 0;
  font-size: 14px;
}

.warning-text {
  color: #ff4d4f !important;
  font-weight: 600;
  margin-top: 12px !important;
}

.checkbox-label {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  cursor: pointer;
  user-select: none;
}

.checkbox-label input[type="checkbox"] {
  margin-top: 2px;
  width: 18px;
  height: 18px;
  cursor: pointer;
}

.checkbox-label input[type="checkbox"]:disabled {
  cursor: not-allowed;
}

.checkbox-label span {
  flex: 1;
  font-size: 14px;
  color: #595959;
  line-height: 1.6;
}

.btn-danger-primary {
  padding: 10px 24px;
  background: #ff4d4f;
  border: none;
  border-radius: 6px;
  color: white;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 8px;
}

.btn-danger-primary:hover:not(:disabled) {
  background: #ff7875;
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(255, 77, 79, 0.3);
}

.btn-danger-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  background: #d9d9d9;
}

@media (max-width: 768px) {
  .profile-form,
  .account-info {
    padding: 20px;
  }

  .profile-header h2 {
    font-size: 24px;
  }

  .modal-content {
    width: 95%;
  }

  .modal-form {
    padding: 20px;
  }
  
  .warning-box {
    padding: 15px;
  }
  
  .warning-box h4 {
    font-size: 15px;
  }
}
</style>

