<template>
  <el-dialog
    v-model="visible"
    :title="dialogTitle"
    width="900px"
    :close-on-click-modal="false"
    @close="handleClose"
  >
    <div v-if="loading" class="loading-state">
      <div class="spinner"></div>
      <p>加载中...</p>
    </div>

    <div v-else class="profile-dialog-content">
      <!-- 左侧：用户资料 -->
      <div class="profile-section">
        <div class="avatar-section">
          <img 
            :src="userProfile?.avatar_url || '/default-avatar.png'" 
            alt="用户头像"
            class="user-avatar"
            @error="handleImageError"
          />
          <h3>{{ userProfile?.nickname || userProfile?.username }}</h3>
          <p class="username">@{{ userProfile?.username }}</p>
        </div>

        <div v-if="userProfile?.bio" class="bio-section">
          <h4>个人简介</h4>
          <p>{{ userProfile.bio }}</p>
        </div>

        <div class="info-section">
          <h4>基本信息</h4>
          <div v-if="userProfile?.gender" class="info-item">
            <span class="label">性别</span>
            <span class="value">{{ getGenderText(userProfile.gender) }}</span>
          </div>
          <div v-if="userProfile?.birthday" class="info-item">
            <span class="label">生日</span>
            <span class="value">{{ formatBirthday(userProfile.birthday) }}</span>
          </div>
          <div v-if="userProfile?.location" class="info-item">
            <span class="label">所在地</span>
            <span class="value">{{ userProfile.location }}</span>
          </div>
        </div>

        <div class="stats-section">
          <div class="stats-grid">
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
        </div>

        <div class="action-buttons">
          <el-button 
            v-if="!isFriend && friendshipStatus !== 'pending'" 
            type="primary"
            @click="addFriend"
            :loading="sendingRequest"
          >
            添加好友
          </el-button>
          <el-button 
            v-if="friendshipStatus === 'pending'" 
            plain 
            disabled
          >
            已发送请求
          </el-button>
          <el-button 
            v-if="isFriend"
            type="primary"
            @click="sendMessage"
          >
            发送消息
          </el-button>
        </div>
      </div>

      <!-- 右侧：用户动态 -->
      <div class="posts-section">
        <h3>TA的动态</h3>
        
        <div v-if="loadingPosts" class="loading-state">
          <div class="spinner"></div>
        </div>

        <div v-else-if="userPosts.length > 0" class="posts-list">
          <div v-for="post in userPosts" :key="post.id" class="post-item">
            <div class="post-content">{{ post.content }}</div>
            <div class="post-meta">
              <span>{{ formatDate(post.created_at) }}</span>
              <span>点赞 {{ post.likes_count }}</span>
              <span>评论 {{ post.comments_count }}</span>
            </div>
          </div>
        </div>

        <el-empty v-else description="还没有发布任何动态" :image-size="80" />
      </div>
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { 
  getUserProfileById, 
  getUserPosts, 
  getUserStatsByUserId,
  sendFriendRequest,
  getFriendsList
} from '@/api/social'
import type { Post, Friendship } from '@/api/social'
import { createConversation, getConversations } from '@/api/message'
import type { Conversation } from '@/api/message'

const props = defineProps<{
  modelValue: boolean
  userId: number | null
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  'refresh': []
  'openChat': [conversationId: number]
}>()

const visible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value)
})

const userProfile = ref<any>(null)
const stats = ref({
  posts: 0,
  friends: 0,
  likes: 0
})
const userPosts = ref<Post[]>([])
const friendsList = ref<Friendship[]>([])
const loading = ref(false)
const loadingPosts = ref(false)
const sendingRequest = ref(false)

const dialogTitle = computed(() => {
  return userProfile.value ? `${userProfile.value.nickname || userProfile.value.username} 的主页` : '用户主页'
})

// 检查是否是好友
const isFriend = computed(() => {
  if (!friendsList.value || !userProfile.value) return false
  const currentUser = JSON.parse(localStorage.getItem('user') || '{}')
  return friendsList.value.some(f => {
    const friendUser = f.user.id === currentUser.id ? f.friend : f.user
    return friendUser.id === userProfile.value.id && f.status === 'accepted'
  })
})

// 获取好友关系状态
const friendshipStatus = computed(() => {
  if (!friendsList.value || !userProfile.value) return null
  const currentUser = JSON.parse(localStorage.getItem('user') || '{}')
  const friendship = friendsList.value.find(f => {
    return (f.user.id === currentUser.id && f.friend.id === userProfile.value.id) ||
           (f.friend.id === currentUser.id && f.user.id === userProfile.value.id)
  })
  return friendship?.status || null
})

// 监听userId变化，加载数据
watch(() => props.userId, async (newUserId) => {
  if (newUserId && props.modelValue) {
    await loadUserData(newUserId)
  }
}, { immediate: true })

// 监听弹窗打开
watch(() => props.modelValue, async (isOpen) => {
  if (isOpen && props.userId) {
    await loadUserData(props.userId)
  }
})

// 加载用户数据
const loadUserData = async (userId: number) => {
  loading.value = true
  try {
    await Promise.all([
      loadUserProfile(userId),
      loadStats(userId),
      loadUserPosts(userId),
      loadFriendsList()
    ])
  } finally {
    loading.value = false
  }
}

// 加载用户资料
const loadUserProfile = async (userId: number) => {
  try {
    userProfile.value = await getUserProfileById(userId)
  } catch (error: any) {
    ElMessage.error(error.message || '加载用户资料失败')
  }
}

// 加载统计数据
const loadStats = async (userId: number) => {
  try {
    const data = await getUserStatsByUserId(userId)
    stats.value = {
      posts: data.posts || 0,
      friends: data.friends || 0,
      likes: data.likes || 0
    }
  } catch (error: any) {
    console.error('加载统计数据失败:', error)
  }
}

// 加载用户动态
const loadUserPosts = async (userId: number) => {
  loadingPosts.value = true
  try {
    const posts = await getUserPosts(userId)
    userPosts.value = posts || []
  } catch (error: any) {
    ElMessage.error(error.message || '加载动态失败')
  } finally {
    loadingPosts.value = false
  }
}

// 加载好友列表
const loadFriendsList = async () => {
  try {
    friendsList.value = await getFriendsList()
  } catch (error: any) {
    console.error('加载好友列表失败:', error)
  }
}

// 添加好友
const addFriend = async () => {
  if (!userProfile.value) return
  
  sendingRequest.value = true
  try {
    await sendFriendRequest(userProfile.value.id)
    ElMessage.success('好友请求已发送')
    await loadFriendsList()
    emit('refresh')
  } catch (error: any) {
    ElMessage.error(error.message || '发送好友请求失败')
  } finally {
    sendingRequest.value = false
  }
}

// 发送消息
const sendMessage = async () => {
  if (!userProfile.value) return
  
  try {
    // 检查是否已存在与该用户的会话
    const conversations = await getConversations()
    const currentUser = JSON.parse(localStorage.getItem('user') || '{}')
    
    // 查找与该用户的现有会话（双人会话）
    const existingConversation = conversations.find((conv: Conversation) => {
      const participants = conv.participants || []
      // 只查找双人会话
      if (participants.length !== 2) return false
      
      // 检查参与者是否包含当前用户和目标用户
      const participantIds = participants.map(p => p.user.id)
      return participantIds.includes(currentUser.id) && participantIds.includes(userProfile.value!.id)
    })
    
    let conversationId: number
    
    if (existingConversation) {
      // 使用现有会话
      conversationId = existingConversation.id
    } else {
      // 创建新会话（默认普通通话）
      const newConversation = await createConversation({
        participantIds: [userProfile.value.id],
        conversationType: 'normal'
      })
      conversationId = newConversation.id
      ElMessage.success('会话已创建')
    }
    
    // 关闭当前对话框
    visible.value = false
    
    // 通知父组件打开聊天窗口
    emit('openChat', conversationId)
  } catch (error: any) {
    ElMessage.error(error.message || '打开会话失败')
  }
}

// 关闭弹窗
const handleClose = () => {
  userProfile.value = null
  userPosts.value = []
  stats.value = { posts: 0, friends: 0, likes: 0 }
}

// 性别文本
const getGenderText = (gender: string) => {
  const map: any = {
    'male': '男',
    'female': '女',
    'other': '保密'
  }
  return map[gender] || '保密'
}

// 格式化生日
const formatBirthday = (birthday: string) => {
  return new Date(birthday).toLocaleDateString('zh-CN')
}

// 格式化日期
const formatDate = (dateString: string) => {
  const date = new Date(dateString)
  return date.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

// 处理图片加载错误
const handleImageError = (e: Event) => {
  const target = e.target as HTMLImageElement
  target.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="100" height="100"%3E%3Crect fill="%23ddd" width="100" height="100"/%3E%3Ctext fill="%23999" x="50%25" y="50%25" text-anchor="middle" dominant-baseline="middle" font-size="14"%3E头像%3C/text%3E%3C/svg%3E'
}
</script>

<style scoped>
.profile-dialog-content {
  display: grid;
  grid-template-columns: 300px 1fr;
  gap: 24px;
  min-height: 500px;
  max-height: 600px;
}

.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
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

.profile-section {
  border-right: 1px solid #f0f0f0;
  padding-right: 24px;
}

.avatar-section {
  text-align: center;
  margin-bottom: 20px;
  padding-bottom: 20px;
  border-bottom: 1px solid #f0f0f0;
}

.user-avatar {
  width: 100px;
  height: 100px;
  border-radius: 50%;
  object-fit: cover;
  border: 3px solid #f0f0f0;
  margin-bottom: 12px;
}

.avatar-section h3 {
  font-size: 18px;
  font-weight: 600;
  color: #1f1f1f;
  margin: 0 0 4px 0;
}

.username {
  font-size: 13px;
  color: #8c8c8c;
  margin: 0;
}

.bio-section,
.info-section,
.stats-section {
  margin-bottom: 20px;
  padding-bottom: 20px;
  border-bottom: 1px solid #f0f0f0;
}

.bio-section h4,
.info-section h4 {
  font-size: 14px;
  font-weight: 600;
  color: #1f1f1f;
  margin: 0 0 10px 0;
}

.bio-section p {
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
  margin: 0;
}

.info-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 0;
  font-size: 13px;
}

.info-item .label {
  color: #8c8c8c;
}

.info-item .value {
  color: #1f1f1f;
  font-weight: 500;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.stat-item {
  text-align: center;
}

.stat-value {
  font-size: 20px;
  font-weight: 700;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 11px;
  color: #8c8c8c;
}

.action-buttons {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.action-buttons .el-button {
  width: 100%;
}

.posts-section {
  overflow-y: auto;
  max-height: 600px;
}

.posts-section h3 {
  font-size: 16px;
  font-weight: 600;
  color: #1f1f1f;
  margin: 0 0 16px 0;
  padding-bottom: 12px;
  border-bottom: 1px solid #f0f0f0;
}

.posts-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.post-item {
  padding: 12px;
  border: 1px solid #f0f0f0;
  border-radius: 8px;
  transition: all 0.2s;
}

.post-item:hover {
  border-color: #667eea;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.1);
}

.post-content {
  font-size: 13px;
  color: #1f1f1f;
  line-height: 1.6;
  margin-bottom: 8px;
}

.post-meta {
  display: flex;
  gap: 12px;
  font-size: 11px;
  color: #8c8c8c;
}

@media (max-width: 768px) {
  .profile-dialog-content {
    grid-template-columns: 1fr;
  }
  
  .profile-section {
    border-right: none;
    border-bottom: 1px solid #f0f0f0;
    padding-right: 0;
    padding-bottom: 24px;
  }
}
</style>

