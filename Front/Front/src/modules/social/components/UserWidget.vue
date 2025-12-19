<template>
  <div class="user-widget">
    <!-- 用户信息卡片 -->
    <el-card shadow="hover" class="user-card">
      <div class="user-info">
        <el-avatar :size="80" :src="avatarSrc" :key="avatarSrc" />
        <div class="user-details">
          <div class="username">{{ user?.nickname || user?.username }}</div>
          <div class="user-bio">{{ user?.bio || '这个人很懒，什么都没写~' }}</div>
        </div>
      </div>

      <el-divider />

      <div class="user-stats">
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
    </el-card>

    <!-- 快捷操作 -->
    <el-card shadow="hover" class="actions-card">
      <template #header>
        <span>快捷操作</span>
      </template>
      
      <div class="quick-actions">
        <el-button :icon="Edit" type="primary" plain @click="createPost">
          发布动态
        </el-button>
        <el-button :icon="User" plain @click="findFriends">
          找好友
        </el-button>
        <el-button :icon="Bell" plain @click="showNotifications">
          通知 <el-badge v-if="notificationCount > 0" :value="notificationCount" class="badge" />
        </el-button>
      </div>
    </el-card>

  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, computed } from 'vue'
import { Edit, User, Bell } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { getUserStats } from '@/api/social'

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
const notificationCount = ref(0)

// 加载用户信息和统计数据
const loadUserInfo = async () => {
  const userStr = localStorage.getItem('user')
  if (userStr) {
    user.value = JSON.parse(userStr)
  }
  
  // 从API加载统计数据
  try {
    const data = await getUserStats()
    stats.value = {
      posts: data.posts || 0,
      friends: data.friends || 0,
      likes: data.likes || 0
    }
  } catch (error: any) {
    console.error('加载统计数据失败:', error)
    stats.value = {
      posts: 0,
      friends: 0,
      likes: 0
    }
  }
}

// 创建动态
const createPost = () => {
  // 触发父组件的发布动态
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

// 查找好友
const findFriends = () => {
  ElMessage.info('查找好友功能开发中...')
}

// 显示通知
const showNotifications = () => {
  ElMessage.info('通知功能开发中...')
}

onMounted(() => {
  loadUserInfo()
  const onProfileUpdated = (e: any) => {
    try {
      const profile = e?.detail || {}
      if (user.value) {
        const merged = { ...user.value, ...profile }
        if (profile.avatar_url) merged.avatar_url = profile.avatar_url
        user.value = merged
      }
      if (profile.avatar_url) avatarBust.value++
    } catch {}
  }
  window.addEventListener('profile-updated', onProfileUpdated as any)
  onBeforeUnmount(() => window.removeEventListener('profile-updated', onProfileUpdated as any))
})
</script>

<style scoped>
.user-widget {
  position: sticky;
  top: 20px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.user-card {
  text-align: center;
}

.user-info {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.user-details {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.username {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.user-bio {
  font-size: 13px;
  color: #909399;
}

.user-stats {
  display: flex;
  justify-content: space-around;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.stat-value {
  font-size: 20px;
  font-weight: 600;
  color: #409EFF;
}

.stat-label {
  font-size: 13px;
  color: #909399;
}

.quick-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.quick-actions .el-button {
  width: 100%;
}

.badge {
  margin-left: 8px;
}
</style>

