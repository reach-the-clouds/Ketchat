<template>
  <div class="my-profile-view">
    <el-row :gutter="20">
      <!-- 左侧：个人信息和统计 -->
      <el-col :xs="24" :sm="24" :md="8">
        <!-- 个人信息卡片 -->
        <el-card shadow="hover" class="profile-card">
          <div class="profile-info">
            <el-avatar :size="100" :src="avatarSrc" :key="avatarSrc"/>
            <div class="profile-details">
              <div class="profile-name">{{ user?.nickname || user?.username }}</div>
              <div class="profile-username">@{{ user?.username }}</div>
              <div class="profile-bio">{{ user?.bio || '这个人很懒，什么都没写~' }}</div>
            </div>
          </div>

          <el-divider/>

          <div class="profile-stats">
            <div class="stat-item">
              <div class="stat-value">{{ stats.posts }}</div>
              <div class="stat-label">动态</div>
            </div>
            <div class="stat-item">
              <div class="stat-value">{{ stats.friends }}</div>
              <div class="stat-label">好友</div>
            </div>
            <div class="stat-item">
              <div class="stat-value">{{ stats.likes }}</div>
              <div class="stat-label">获赞</div>
            </div>
          </div>

          <el-divider/>

          <div class="profile-actions">
            <el-button type="primary" @click="showEditDialog = true">
              编辑资料
            </el-button>
            <el-button plain @click="showPasswordDialog = true">
              修改密码
            </el-button>
            <el-button plain @click="openContactDialog">
              更新联系方式
            </el-button>
            <el-button type="danger" plain @click="showDeleteAccountDialog = true">
              注销账户
            </el-button>
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：我的动态 -->
      <el-col :xs="24" :sm="24" :md="16">
        <el-card shadow="hover" class="posts-card">
          <template #header>
            <div class="card-header">
              <span>我的动态</span>
              <el-button type="primary" size="small" @click="scrollToTop">
                发布新动态
              </el-button>
            </div>
          </template>

          <div v-loading="loading" class="my-posts-list">
            <PostItem
                v-for="post in myPosts"
                :key="post.id"
                :post="post"
                @like="handleLike"
                @unlike="handleUnlike"
                @comment="handleComment"
                @delete="handleDelete"
            />

            <el-empty v-if="!loading && myPosts.length === 0" description="还没有发布动态"/>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <EditProfileDialog v-model="showEditDialog" :profile="editForm" @saved="onProfileSaved" />

    <!-- 修改密码对话框 -->
    <ChangePasswordDialog v-model="showPasswordDialog" @changed="onPasswordChanged" />

    <!-- 注销账户对话框（支持邮箱或人脸任选其一） -->
    <MyProfileDel v-model="showDeleteAccountDialog" @deleted="onAccountDeleted" />

    <el-dialog v-model="showContactDialog" title="更新联系方式" width="520px">
      <el-form label-width="90px">
        <el-form-item label="邮箱">
          <div style="display:grid;grid-template-columns:1fr auto;gap:8px;align-items:center;width:100%">
            <el-input v-model="contactForm.email" placeholder="请输入邮箱" />
            <el-button :disabled="!contactForm.email || emailCooldown>0 || sendingEmailCode" @click="handleSendEmailCode">
              {{ emailCooldown>0 ? `${emailCooldown}s` : '发送验证码' }}
            </el-button>
          </div>
        </el-form-item>
        <el-form-item v-if="emailCodeSent" label="邮箱验证码">
          <div style="display:grid;grid-template-columns:1fr auto;gap:8px;align-items:center;width:100%">
            <el-input v-model="emailCode" placeholder="输入验证码" />
            <el-button :disabled="emailVerified" @click="handleVerifyEmailCode">{{ emailVerified ? '已验证' : '验证' }}</el-button>
          </div>
        </el-form-item>
        <el-form-item label="手机号">
          <el-input v-model="contactForm.phone" placeholder="请输入手机号" />
        </el-form-item>
        <el-form-item v-if="emailChanged || phoneChanged" label="当前密码">
          <el-input v-model="currentPassword" type="password" placeholder="请输入当前密码以确认" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="showContactDialog=false">取消</el-button>
          <el-button type="primary" :disabled="!canSaveContact" :loading="savingContact" @click="saveContact">保存</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import {ref, onMounted, onBeforeUnmount, computed} from 'vue'
import EditProfileDialog from '@/modules/social/components/EditProfileDialog.vue'
import ChangePasswordDialog from '@/modules/social/components/ChangePasswordDialog.vue'
import MyProfileDel from '@/modules/social/components/MyProfiletool/MyProfileDel.vue'
import {ElMessage, ElMessageBox} from 'element-plus'
import {useRouter} from 'vue-router'
import PostItem from '@/modules/social/components/PostItem.vue'
import {getUserStats, getMyPosts, likePost, unlikePost, deletePost} from '@/api/social'
import { getUserProfile, updateContact, sendVerificationCode, verifyCode } from '@/api/auth'
import type {Post} from '@/api/social'

const router = useRouter()

// 检查登录状态
const checkLogin = () => {
  const token = localStorage.getItem('access_token')
  const user = localStorage.getItem('user')
  if (!token || !user) {
    ElMessage.warning('请先登录')
    router.push('/login')
    return false
  }
  return true
}

const user = ref<any>(null)
const avatarBust = ref(0)
const avatarSrc = computed(() => {
  const url = user.value?.avatar_url
  if (!url) return '/default-avatar.png'
  const sep = url.includes('?') ? '&' : '?'
  return `${url}${sep}t=${avatarBust.value}`
})
const stats = ref({
  posts: 0,
  friends: 0,
  likes: 0
})
const myPosts = ref<Post[]>([])
const loading = ref(false)

// 编辑资料相关
const showEditDialog = ref(false)
const editForm = ref({
  nickname: '',
  gender: 'other' as 'male' | 'female' | 'other',
  birthday: '',
  location: '',
  bio: '',
  avatar_url: ''
})

// 修改密码相关
const showPasswordDialog = ref(false)

// 注销账户相关
const showDeleteAccountDialog = ref(false)

const showContactDialog = ref(false)
const contactForm = ref({ email: '', phone: '' })
const savingContact = ref(false)
const emailCodeSent = ref(false)
const emailCooldown = ref(0)
const sendingEmailCode = ref(false)
const emailCode = ref('')
const emailVerified = ref(false)
const currentPassword = ref('')
let emailTimer: any = null

const startCooldown = (which: 'email'|'phone', seconds: number) => {
  if (which === 'email') {
    emailCooldown.value = seconds
    if (emailTimer) clearInterval(emailTimer)
    emailTimer = setInterval(() => {
      emailCooldown.value--
      if (emailCooldown.value <= 0) { clearInterval(emailTimer); emailTimer = null }
    }, 1000)
  } else {
    // 手机号使用密码确认，不需要发送验证码
  }
}

const openContactDialog = () => {
  contactForm.value.email = user.value?.email || ''
  contactForm.value.phone = user.value?.phone || ''
  emailCodeSent.value = false
  emailVerified.value = false
  emailCode.value = ''
  currentPassword.value = ''
  showContactDialog.value = true
}

const handleSendEmailCode = async () => {
  if (!contactForm.value.email || emailCooldown.value > 0) return
  sendingEmailCode.value = true
  try {
    const res: any = await sendVerificationCode({ email: contactForm.value.email })
    emailCodeSent.value = true
    if (res && res.debug_code) {
      emailCode.value = String(res.debug_code)
    }
    startCooldown('email', 60)
  } catch (e: any) {
    ElMessage.error(e.message || '发送验证码失败')
  } finally {
    sendingEmailCode.value = false
  }
}

const handleVerifyEmailCode = async () => {
  if (!emailCode.value || !contactForm.value.email) return
  try {
    await verifyCode({ email: contactForm.value.email, code: emailCode.value })
    emailVerified.value = true
    ElMessage.success('邮箱已验证')
  } catch (e: any) {
    ElMessage.error(e.message || '验证码错误')
  }
}

// 手机号改为密码确认，不发送验证码

const emailChanged = computed(() => (contactForm.value.email || '') !== (user.value?.email || ''))
const phoneChanged = computed(() => (contactForm.value.phone || '') !== (user.value?.phone || ''))
const canSaveContact = computed(() => {
  if (!emailChanged.value && !phoneChanged.value) return false
  const emailOk = !emailChanged.value || (contactForm.value.email ? (emailVerified.value || (!!currentPassword.value && currentPassword.value.length > 0)) : true)
  const phoneOk = !phoneChanged.value || (!!currentPassword.value && currentPassword.value.length > 0)
  return emailOk && phoneOk
})

const saveContact = async () => {
  if (!canSaveContact.value) return
  savingContact.value = true
  try {
    const payload: any = {}
    if ((contactForm.value.email || '') !== (user.value?.email || '')) {
      payload.email = contactForm.value.email
      if (!emailVerified.value) payload.current_password = currentPassword.value
    }
    if ((contactForm.value.phone || '') !== (user.value?.phone || '')) {
      payload.phone = contactForm.value.phone
      payload.current_password = currentPassword.value
    }
    const res = await updateContact(payload)
    const u = res.user
    user.value = { ...user.value, email: u.email, phone: u.phone }
    const cache = localStorage.getItem('user')
    if (cache) {
      const data = JSON.parse(cache)
      data.email = u.email
      data.phone = u.phone
      localStorage.setItem('user', JSON.stringify(data))
    }
    ElMessage.success('联系方式更新成功')
    showContactDialog.value = false
  } catch (e: any) {
    ElMessage.error(e.message || '更新失败')
  } finally {
    savingContact.value = false
  }
}

// 加载用户信息
const loadUserInfo = () => {
  const userStr = localStorage.getItem('user')
  if (userStr) {
    user.value = JSON.parse(userStr)
  }
}

// 加载统计数据
const loadStats = async () => {
  try {
    const data = await getUserStats()
    stats.value = {
      posts: data.posts || 0,
      friends: data.friends || 0,
      likes: data.likes || 0
    }
  } catch (error: any) {
    console.error('加载统计数据失败:', error)
  }
}

// 加载用户资料
const loadUserProfile = async () => {
  try {
    const profile = await getUserProfile()
    editForm.value = {
      nickname: profile.nickname || '',
      gender: profile.gender || 'other',
      birthday: profile.birthday || '',
      location: profile.location || '',
      bio: profile.bio || '',
      avatar_url: profile.avatar_url || ''
    }

    if (user.value) {
      user.value.nickname = profile.nickname
      user.value.bio = profile.bio
      user.value.avatar_url = profile.avatar_url || user.value.avatar_url
      user.value.gender = profile.gender
      user.value.birthday = profile.birthday
      user.value.location = profile.location

      const userStr = localStorage.getItem('user')
      if (userStr) {
        const userData = JSON.parse(userStr)
        userData.nickname = profile.nickname
        userData.bio = profile.bio
        userData.avatar_url = profile.avatar_url || userData.avatar_url
        if (userData.profile) {
          userData.profile = {
            ...userData.profile,
            ...profile
          }
        }
        localStorage.setItem('user', JSON.stringify(userData))
      }
    }

    avatarBust.value++
  } catch (error: any) {
    console.error('加载用户资料失败:', error)
  }
}

// 组件回调：保存资料后刷新本地信息
const onProfileSaved = async () => {
  await loadUserProfile()
  try { window.dispatchEvent(new CustomEvent('profile-updated', { detail: editForm.value })) } catch {}
}

// 组件回调：密码修改后退出登录
const onPasswordChanged = () => {
  setTimeout(() => {
    localStorage.clear()
    router.push('/login')
  }, 500)
}

// 加载我的动态
const loadMyPosts = async () => {
  loading.value = true
  try {
    const posts = await getMyPosts()
    myPosts.value = posts || []
  } catch (error: any) {
    ElMessage.error(error.message || '加载失败')
  } finally {
    loading.value = false
  }
}

// 点赞
const handleLike = async (postId: number) => {
  try {
    await likePost(postId)
    const post = myPosts.value.find(p => p.id === postId)
    if (post) {
      post.is_liked = true
      post.likes_count++
    }
  } catch (error: any) {
    ElMessage.error(error.message || '点赞失败')
  }
}

// 取消点赞
const handleUnlike = async (postId: number) => {
  try {
    await unlikePost(postId)
    const post = myPosts.value.find(p => p.id === postId)
    if (post) {
      post.is_liked = false
      post.likes_count--
    }
  } catch (error: any) {
    ElMessage.error(error.message || '取消点赞失败')
  }
}

// 评论
const handleComment = (postId: number) => {
  ElMessage.info('评论功能请在动态页面使用')
}

// 删除
const handleDelete = async (postId: number) => {
  try {
    await ElMessageBox.confirm('确定要删除这条动态吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await deletePost(postId)
    myPosts.value = myPosts.value.filter(p => p.id !== postId)
    stats.value.posts--
    ElMessage.success('删除成功')
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
    }
  }
}

// 滚动到顶部
const scrollToTop = () => {
  // 切换到动态页面
  window.location.hash = '#/user?module=social'
  setTimeout(() => {
    window.scrollTo({top: 0, behavior: 'smooth'})
  }, 100)
}

// 组件回调：账户注销后退出登录
const onAccountDeleted = () => {
  setTimeout(() => {
    localStorage.clear()
    router.push('/login')
  }, 500)
}

// 已拆分到子组件：实时验证、上传图片与具体提交逻辑在各弹窗组件内处理

onMounted(() => {
  // 检查登录状态
  if (!checkLogin()) {
    return
  }

  loadUserInfo()
  loadStats()
  loadUserProfile()
  loadMyPosts()
  const onProfileUpdated = (e: any) => {
    try {
      const profile = e?.detail || {}
      if (user.value) {
        const merged = { ...user.value, ...profile }
        if (profile.avatar_url) merged.avatar_url = profile.avatar_url
        user.value = merged
      }
      editForm.value = { ...editForm.value, ...profile, avatar_url: profile.avatar_url || editForm.value.avatar_url }
      if (profile.avatar_url) avatarBust.value++
    } catch {}
  }
  window.addEventListener('profile-updated', onProfileUpdated as any)
  onBeforeUnmount(() => window.removeEventListener('profile-updated', onProfileUpdated as any))
})
</script>

<style scoped>
.my-profile-view {
  padding: 20px;
  background-color: #f5f7fa;
  min-height: 100%;
  width: 100%;
  overflow-y: auto;
}

.profile-card {
  height: fit-content;
}

.profile-info {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
}

.profile-details {
  margin-top: 20px;
  width: 100%;
}

.profile-name {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 8px;
}

.profile-username {
  font-size: 14px;
  color: #909399;
  margin-bottom: 12px;
}

.profile-bio {
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
  padding: 0 20px;
}

.profile-stats {
  display: flex;
  justify-content: space-around;
  padding: 10px 0;
}

.stat-item {
  text-align: center;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #409eff;
  margin-bottom: 5px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

.profile-actions {
  display: flex;
  justify-content: center;
}

.profile-actions .el-button {
  width: 100%;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.my-posts-list {
  min-height: 200px;
  max-height: none;
}

.posts-card {
  height: fit-content;
}

:deep(.el-card__header) {
  padding: 15px 20px;
  border-bottom: 1px solid #ebeef5;
  background-color: #fafafa;
}

:deep(.el-card__body) {
  padding: 20px;
}

.avatar-upload-section {
  display: flex;
  align-items: center;
  gap: 20px;
}

.avatar-preview-large {
  flex-shrink: 0;
}

.upload-actions {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.selected-file-info {
  font-size: 14px;
  color: #606266;
}
</style>
