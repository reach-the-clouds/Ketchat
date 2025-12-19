<template>
  <div class="user-home">
    <!-- 主内容区（左侧栏由 UserLayout 统一提供，这里只保留内容区） -->
    <main class="main-content">
      <!-- 顶部栏 -->
      <header class="content-header">
        <h1>{{ currentModuleTitle }}</h1>
      </header>

      <!-- 内容区域 -->
      <div class="content-body">
        <!-- 社交动态模块 -->
        <div v-if="currentModule === 'social'" class="module-content">
          <PostsView />
        </div>

        <!-- 好友模块 -->
        <div v-else-if="currentModule === 'friends'" class="module-content">
          <FriendsView @open-chat="handleOpenChat" />
        </div>

        <!-- 消息模块 -->
        <div v-else-if="currentModule === 'messages'" class="module-content">
          <MessagesView :initial-conversation-id="selectedConversationId" />
        </div>

        <!-- 人脸识别模块 -->
        <div v-else-if="currentModule === 'face'" class="module-content">
          <FaceModule />
        </div>

        <!-- 我的主页模块 -->
        <div v-else-if="currentModule === 'myprofile'" class="module-content">
          <MyProfileView />
        </div>

        <!-- 发现模块 -->
        <div v-else-if="currentModule === 'discover'" class="module-content">
          <DiscoverView />
        </div>
        <div v-else class="module-content"></div>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { logout, getUserProfile } from '@/api/auth'
import { getUnreadCount } from '@/api/message'
import FaceModule from '@/modules/face/views/FaceModule.vue'
import PostsView from '@/modules/social/views/PostsView.vue'
import FriendsView from '@/modules/social/views/FriendsView.vue'
import MyProfileView from '@/modules/social/views/MyProfileView.vue'
import MessagesView from '@/modules/message/views/MessagesView.vue'
import DiscoverView from '@/modules/discover/views/DiscoverView.vue'

const router = useRouter()
const user = ref<any>(null)
const currentModule = ref('social')
const isOnline = ref(navigator.onLine)
const unreadCount = ref(0)
const selectedConversationId = ref<number | null>(null)

// 根据数据库schema定义的模块
const menuItems = computed(() => [
  { id: 'home', label: '首页', icon: '', badge: null },
  { id: 'social', label: '动态', icon: '', badge: null },
  { id: 'friends', label: '好友', icon: '', badge: null },
  { id: 'myprofile', label: '我的', icon: '', badge: null },
  { id: 'messages', label: '消息', icon: '', badge: unreadCount.value > 0 ? unreadCount.value.toString() : null },
  { id: 'face', label: '人脸识别', icon: '', badge: null },
  { id: 'discover', label: '发现', icon: '', badge: null },
])

// 加载未读消息数
const loadUnreadCount = async () => {
  try {
    const data = await getUnreadCount()
    unreadCount.value = data.total_unread
  } catch (error) {
    console.error('加载未读消息数失败:', error)
  }
}

const currentModuleTitle = computed(() => {
  const item = menuItems.value.find(m => m.id === currentModule.value)
  return item ? item.label : '首页'
})

// 处理菜单点击
const handleMenuClick = (item: any) => {
  currentModule.value = item.id
  // 切换模块时清除选中的会话
  if (item.id !== 'messages') {
    selectedConversationId.value = null
  }
}

// 处理打开聊天
const handleOpenChat = (conversationId: number) => {
  selectedConversationId.value = conversationId
  currentModule.value = 'messages'
}

// 监听在线/离线状态
const updateOnlineStatus = () => {
  isOnline.value = navigator.onLine
}

// 监听个人信息更新事件
const handleProfileUpdate = (event: Event) => {
  const customEvent = event as CustomEvent
  const updatedUser = customEvent.detail
  if (updatedUser) {
    user.value = {
      ...user.value,
      ...updatedUser
    }
  }
}

onMounted(async () => {
  const userStr = localStorage.getItem('user')
  if (userStr) {
    const basicUser = JSON.parse(userStr)
    if (basicUser.role !== 'user') {
      router.push('/admin')
      return
    }
    
    // 加载完整的用户profile信息（包括nickname）
    try {
      const profile = await getUserProfile()
      // 扁平化用户数据，使 nickname 等字段可以直接访问
      user.value = {
        ...basicUser,
        nickname: profile.nickname || basicUser.profile?.nickname || basicUser.username,
        gender: profile.gender || basicUser.profile?.gender,
        avatar_url: profile.avatar_url || basicUser.profile?.avatar_url,
        bio: profile.bio || basicUser.profile?.bio,
        birthday: profile.birthday || basicUser.profile?.birthday,
        location: profile.location || basicUser.profile?.location
      }
    } catch (error) {
      console.error('加载用户profile失败:', error)
      // 如果加载失败，从 localStorage 中的嵌套结构提取数据
      user.value = {
        ...basicUser,
        nickname: basicUser.profile?.nickname || basicUser.username,
        gender: basicUser.profile?.gender,
        avatar_url: basicUser.profile?.avatar_url,
        bio: basicUser.profile?.bio,
        birthday: basicUser.profile?.birthday,
        location: basicUser.profile?.location
      }
    }
    
    // 加载未读消息数
    await loadUnreadCount()
    
    // 定期刷新未读消息数（每30秒）
    const unreadInterval = setInterval(loadUnreadCount, 30000)
    
    // 组件卸载时清除定时器
    onBeforeUnmount(() => {
      clearInterval(unreadInterval)
    })
  } else {
    router.push('/login')
  }
  
  // 监听网络状态变化
  window.addEventListener('online', updateOnlineStatus)
  window.addEventListener('offline', updateOnlineStatus)
  
  // 监听个人信息更新事件
  window.addEventListener('user-profile-updated', handleProfileUpdate)
})

// 组件卸载时移除监听
onBeforeUnmount(() => {
  window.removeEventListener('online', updateOnlineStatus)
  window.removeEventListener('offline', updateOnlineStatus)
  window.removeEventListener('user-profile-updated', handleProfileUpdate)
})

const handleLogout = async () => {
  const refreshToken = localStorage.getItem('refresh_token')
  
  if (refreshToken) {
    try {
      await logout(refreshToken)
    } catch (error) {
      console.log('后端登出API调用失败，继续清除本地数据')
    }
  }
  
  localStorage.clear()
  router.push('/login')
}
</script>

<style scoped>
.user-home {
  display: flex;
  height: 100vh;
  background: #f5f5f5;
  overflow: hidden;
}

/* 左侧导航栏 */
.sidebar {
  width: 240px;
  background: #fff;
  border-right: 1px solid #e5e5e5;
  display: flex;
  flex-direction: column;
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.04);
}

.sidebar-header {
  padding: 24px 16px;
  border-bottom: 1px solid #f0f0f0;
  display: flex;
  align-items: center;
  gap: 12px;
}

.user-avatar {
  flex-shrink: 0;
}

.user-avatar:deep(.el-avatar) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  font-size: 20px;
  font-weight: 700;
  flex-shrink: 0;
}

.user-info {
  flex: 1;
  min-width: 0;
}

.username {
  font-size: 16px;
  font-weight: 600;
  color: #1f1f1f;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.user-status {
  font-size: 12px;
  margin-top: 2px;
  display: flex;
  align-items: center;
  gap: 6px;
  transition: color 0.3s;
}

.user-status.online {
  color: #00b96b;
}

.user-status.offline {
  color: #ff4d4f;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: currentColor;
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

.nav-menu {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.nav-item {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  margin-bottom: 4px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  position: relative;
}

.nav-item:hover {
  background: #f5f5f5;
}

.nav-item.active {
  background: #e6f0ff;
  color: #0052cc;
}

.nav-label {
  flex: 1;
  font-size: 14px;
  font-weight: 500;
}

.badge {
  background: #ff4d4f;
  color: white;
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 10px;
  font-weight: 600;
}

.sidebar-footer {
  padding: 16px;
  border-top: 1px solid #f0f0f0;
}

.btn-logout {
  width: 100%;
  padding: 10px;
  background: #fff;
  border: 1px solid #d9d9d9;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 500;
  color: #595959;
  transition: all 0.2s;
}

.btn-logout:hover {
  border-color: #0052cc;
  color: #0052cc;
}

/* 主内容区 */
.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.content-header {
  background: #fff;
  padding: 20px 32px;
  border-bottom: 1px solid #e5e5e5;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.content-header h1 {
  font-size: 24px;
  font-weight: 600;
  color: #1f1f1f;
  margin: 0;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.btn-primary {
  padding: 8px 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-primary:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.content-body {
  flex: 1;
  overflow-y: auto;
  padding: 24px 32px;
}

/* 模块内容 */
.module-content {
  max-width: 1200px;
  margin: 0 auto;
}

.welcome-message {
  background: white;
  padding: 48px;
  border-radius: 12px;
  text-align: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.welcome-message h2 {
  font-size: 28px;
  font-weight: 600;
  color: #1f1f1f;
  margin: 0 0 12px 0;
}

.welcome-message p {
  font-size: 16px;
  color: #8c8c8c;
  margin: 0;
}

/* 默认欢迎页 */
.welcome-default {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 500px;
}

.welcome-card {
  background: white;
  padding: 60px;
  border-radius: 16px;
  text-align: center;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
}

.welcome-card h1 {
  font-size: 36px;
  font-weight: 700;
  color: #1f1f1f;
  margin: 0 0 12px 0;
}

.welcome-card > p {
  font-size: 18px;
  color: #8c8c8c;
  margin: 0 0 40px 0;
}

.quick-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 40px;
  margin-top: 40px;
}

.stat-item {
  text-align: center;
}

.stat-value {
  font-size: 48px;
  font-weight: 700;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 14px;
  color: #8c8c8c;
}

/* 响应式 */
@media (max-width: 768px) {
  .sidebar {
    width: 200px;
  }

  .content-header {
    padding: 16px 20px;
  }

  .content-body {
    padding: 16px 20px;
  }

  .welcome-card {
    padding: 40px 30px;
  }

  .quick-stats {
    gap: 20px;
  }
}

/* 滚动条美化 */
.nav-menu::-webkit-scrollbar,
.content-body::-webkit-scrollbar {
  width: 6px;
}

.nav-menu::-webkit-scrollbar-thumb,
.content-body::-webkit-scrollbar-thumb {
  background: #d9d9d9;
  border-radius: 3px;
}

.nav-menu::-webkit-scrollbar-thumb:hover,
.content-body::-webkit-scrollbar-thumb:hover {
  background: #bfbfbf;
}
</style>
