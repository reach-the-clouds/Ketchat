<template>
  <div class="user-container">
    <header class="user-header">
      <div class="header-left"><h1>{{ currentModuleTitle }}</h1></div>
      <div class="header-right">
        <span class="user-info">{{ user?.nickname || user?.username }}</span>
      </div>
    </header>

    <div class="user-main">
      <aside class="sidebar">
        <div class="sidebar-header">
          <el-avatar
              :size="50"
              :src="avatarSrc"
              :key="avatarSrc"
              class="user-avatar"
          />
          <div class="user-info">
            <div class="username">{{ user?.nickname || user?.username }}</div>
            <div class="user-status" :class="{ online: isOnline, offline: !isOnline }">
              <span class="status-dot"></span>{{ isOnline ? '在线' : '离线' }}
            </div>
          </div>
        </div>

        <nav class="nav-menu">
          <div
              v-for="item in menuItems"
              :key="item.id"
              :class="['nav-item', { active: activeModule === item.id }]"
              @click="handleMenuClick(item)"
          >
            <span class="nav-label">{{ item.label }}</span>
            <span v-if="item.badge" class="badge">{{ item.badge }}</span>
          </div>
        </nav>

        <div class="sidebar-footer">
          <button class="btn-logout" @click="handleLogout">退出登录</button>
        </div>
      </aside>

      <main class="main-content">
        <router-view/>
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import {ref, computed, onMounted, onBeforeUnmount} from 'vue'
import {useRoute, useRouter} from 'vue-router'
import {ElMessage} from 'element-plus'
import {logout, getUserProfile} from '@/api/auth'
import {getUnreadCount, createChatWebSocket} from '@/api/message'

/* 类型声明 */
interface User {
  role: string
  username: string
  nickname?: string
  avatar_url?: string
  profile?: any
}

/* 响应式数据 */
const router = useRouter()
const route = useRoute()
const user = ref<User | null>(null)
const avatarBust = ref(0)
const avatarSrc = computed(() => {
  const url = user.value?.avatar_url
  if (!url) return '/default-avatar.png'
  const sep = url.includes('?') ? '&' : '?'
  return `${url}${sep}t=${avatarBust.value}`
})
const isOnline = ref(navigator.onLine)
const unreadCount = ref(0)
const chatWs = ref<WebSocket | null>(null)
let unreadTimer: number | null = null

/* 根据路由计算高亮菜单 */
const activeModule = computed(() => {
  const seg = route.path.split('/')
  return seg[seg.length - 1] || 'discover'
})

const menuItems = computed(() => [
  {id: 'discover', label: '发现', badge: null},
  {id: 'social', label: '动态', badge: null},
  {id: 'friends', label: '好友', badge: null},
  {id: 'myprofile', label: '我的', badge: null},
  {id: 'messages', label: '消息', badge: unreadCount.value > 0 ? unreadCount.value.toString() : null},
  {id: 'face', label: '人脸验证', badge: null},
])

const currentModuleTitle = computed(() => {
  const item = menuItems.value.find(m => m.id === activeModule.value)
  return item ? item.label : '发现'
})

/* 加载未读消息数 */
const loadUnreadCount = async () => {
  try {
    const data = await getUnreadCount()
    unreadCount.value = data.total_unread
  } catch (error) {
    console.error('加载未读消息数失败:', error)
  }
}

/* 菜单点击 → 路由跳转 */
const handleMenuClick = (item: any) => {
  router.push(`/user/${item.id}`)
}

const handleLogout = async () => {
  const refreshToken = localStorage.getItem('refresh_token')
  if (refreshToken) {
    try {
      await logout(refreshToken)
    } catch {
      console.log('后端登出API调用失败')
    }
  }
  localStorage.clear()
  ElMessage.success('退出成功')
  router.push('/login')
}

/* 生命周期 */
const onProfileUpdated = (e: any) => {
  try {
    const profile = e?.detail || {}
    const refetch = async () => {
      try {
        const latest = await getUserProfile()
        const mergedUser = { ...(user.value || {}), ...latest }
        user.value = mergedUser as any
        const ustr = localStorage.getItem('user')
        if (ustr) {
          const u = JSON.parse(ustr)
          const mergedLocal = { ...u, ...latest, profile: { ...(u.profile || {}), ...latest } }
          localStorage.setItem('user', JSON.stringify(mergedLocal))
        }
        avatarBust.value++
      } catch {
        if (user.value) user.value = { ...user.value, ...profile }
        if (profile.avatar_url) avatarBust.value++
      }
    }
    refetch()
  } catch {}
}

onMounted(async () => {
  const userStr = localStorage.getItem('user')
  if (userStr) {
    const basicUser = JSON.parse(userStr) as User
    if (basicUser.role !== 'user') {
      router.push('/admin')
      return
    }
    try {
      const profile = await getUserProfile()
      user.value = {...basicUser, ...profile}
    } catch {
      user.value = basicUser
    }
    await loadUnreadCount()
    const unreadInterval = setInterval(loadUnreadCount, 30000)
    onBeforeUnmount(() => clearInterval(unreadInterval))
    const onWsMessage = (data: any) => {
      if (!data) return
      if (data.type === 'new_message' || data.type === 'message_read') {
        if (unreadTimer) clearTimeout(unreadTimer)
        unreadTimer = window.setTimeout(() => { loadUnreadCount() }, 300)
        window.dispatchEvent(new CustomEvent('conversations-refresh'))
      } else if (data.type === 'user_updated') {
        const uid = data.user_id
        const avatar = data.avatar_url
        const nick = data.nickname
        try {
          const ustr = localStorage.getItem('user')
          if (ustr) {
            const u = JSON.parse(ustr)
            if (u && u.id === uid) {
              if (avatar) u.avatar_url = avatar
              if (nick) u.nickname = nick
              if (u.profile) {
                if (avatar) u.profile.avatar_url = avatar
                if (nick) u.profile.nickname = nick
              }
              localStorage.setItem('user', JSON.stringify(u))
              window.dispatchEvent(new CustomEvent('profile-updated', { detail: { avatar_url: avatar, nickname: nick } }))
            }
          }
          window.dispatchEvent(new CustomEvent('user-updated', { detail: { user_id: uid, avatar_url: avatar, nickname: nick } }))
        } catch {}
      }
    }
    const onWsError = () => {}
    try {
      chatWs.value = createChatWebSocket(onWsMessage, onWsError)
      if (chatWs.value) {
        chatWs.value.addEventListener('close', () => {
          setTimeout(() => {
            try { chatWs.value = createChatWebSocket(onWsMessage, onWsError) } catch {}
          }, 3000)
        })
      }
    } catch {}
  } else {
    router.push('/login')
  }
  window.addEventListener('online', () => (isOnline.value = true))
  window.addEventListener('offline', () => (isOnline.value = false))
  window.addEventListener('profile-updated', onProfileUpdated as any)
  try {
    const onUnreadRefresh = () => {
      if (unreadTimer) clearTimeout(unreadTimer)
      unreadTimer = window.setTimeout(() => { loadUnreadCount() }, 50)
    }
    window.addEventListener('unread-refresh', onUnreadRefresh as any)
    onBeforeUnmount(() => { window.removeEventListener('unread-refresh', onUnreadRefresh as any) })
  } catch {}
  avatarBust.value++
})

onBeforeUnmount(() => {
  window.removeEventListener('online', () => {})
  window.removeEventListener('offline', () => {})
  window.removeEventListener('profile-updated', onProfileUpdated as any)
  if (chatWs.value) { chatWs.value.close() }
})
</script>

<style scoped>
.user-container {
  min-height: 100vh;
  background: #f5f5f5;
  display: flex;
  flex-direction: column
}

.user-header {
  background: #fff;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 30px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, .05);
  position: sticky;
  top: 0;
  z-index: 100
}

.header-left h1 {
  margin: 0;
  font-size: 24px;
  color: #1f1f1f
}

.header-right {
  display: flex;
  align-items: center;
  gap: 20px
}

.user-info {
  color: #666;
  font-size: 14px
}

.user-main {
  flex: 1;
  display: flex;
  overflow: hidden
}

.sidebar {
  width: 240px;
  background: #fff;
  border-right: 1px solid #e5e5e5;
  display: flex;
  flex-direction: column;
  box-shadow: 2px 0 8px rgba(0, 0, 0, .04)
}

.sidebar-header {
  padding: 24px 16px;
  border-bottom: 1px solid #f0f0f0;
  display: flex;
  align-items: center;
  gap: 12px
}

.user-avatar {
  flex-shrink: 0
}

.user-avatar:deep(.el-avatar) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  font-size: 20px;
  font-weight: 700
}

.username {
  font-size: 16px;
  font-weight: 600;
  color: #1f1f1f;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis
}

.user-status {
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: 6px
}

.user-status.online {
  color: #00b96b
}

.user-status.offline {
  color: #ff4d4f
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: currentColor;
  animation: pulse 2s infinite
}

.nav-menu {
  flex: 1;
  overflow-y: auto;
  padding: 8px
}

.nav-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  margin-bottom: 4px;
  border-radius: 8px;
  cursor: pointer;
  transition: all .2s
}

.nav-item:hover {
  background: #f5f5f5
}

.nav-item.active {
  background: #e6f0ff;
  color: #0052cc
}

.nav-label {
  flex: 1;
  font-size: 14px;
  font-weight: 500
}

.badge {
  background: #ff4d4f;
  color: white;
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 10px;
  font-weight: 600
}

.sidebar-footer {
  padding: 16px;
  border-top: 1px solid #f0f0f0
}

.btn-logout {
  width: 100%;
  padding: 10px;
  background: #ffffff;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 500;
  color: #1f1f1f;
  transition: all .2s;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1)
}

.btn-logout:hover {
  background: #f5f5f5;
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15)
}

.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #f5f5f5
}

@media (max-width: 768px) {
  .user-header {
    padding: 0 16px;
  }

  .user-main {
    flex-direction: column;
  }

  .sidebar {
    width: 100%;
    box-shadow: none;
    border-right: none;
    border-bottom: 1px solid #e5e5e5;
  }

  .sidebar-header {
    padding: 16px;
  }

  .nav-menu {
    display: flex;
    flex-wrap: nowrap;
    overflow-x: auto;
    padding: 8px 8px 4px;
  }

  .nav-item {
    flex: 0 0 auto;
    margin-right: 8px;
    margin-bottom: 0;
  }

  .main-content {
    padding: 8px;
    overflow: auto;
  }
}
</style>
