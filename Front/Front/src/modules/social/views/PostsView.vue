<template>
  <div class="posts-view">
    <el-row :gutter="20">
      <!-- 左侧：动态流 -->
      <el-col :xs="24" :sm="24" :md="16">
        <PostFeed />
      </el-col>
      
      <!-- 右侧：和统计 -->
      <el-col :xs="24" :sm="24" :md="8">
        <!-- 用户统计卡片 -->
        <el-card shadow="hover" class="stats-card">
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
        
        <!-- 用户卡片 -->
        <el-card shadow="hover" class="recommend-card" style="margin-top: 20px;">
          <template #header>
            <div class="card-header">
              <span>关注</span>
            </div>
          </template>
          
          <div v-loading="loadingRecommended" class="recommend-list">
            <div v-if="recommendedUsers.length === 0 && !loadingRecommended" class="empty-recommend">
              <el-empty description="暂无用户" :image-size="80" />
            </div>
            
            <div 
              v-for="user in recommendedUsers" 
              :key="user.id" 
              class="recommend-item"
            >
              <el-avatar :size="40" :src="user.avatar_url || '/default-avatar.png'" />
              <div class="recommend-info">
                <div class="recommend-name">{{ user.nickname || user.username }}</div>
                <div class="recommend-mutual" v-if="user.mutualFriends > 0">
                  {{ user.mutualFriends }} 个共同好友
                </div>
              </div>
              <el-button 
                size="small" 
                type="primary"
                :loading="adding === user.id"
                @click="addFriend(user)"
              >
                关注
              </el-button>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import PostFeed from '../components/PostFeed.vue'
import { getUserStats, getRecommendedUsers, sendFriendRequest } from '@/api/social'

const stats = ref({
  posts: 0,
  friends: 0,
  likes: 0
})

const recommendedUsers = ref<any[]>([])
const loadingRecommended = ref(false)
const adding = ref<number | null>(null)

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

// 加载用户
const loadRecommendedUsers = async () => {
  loadingRecommended.value = true
  try {
    const users = await getRecommendedUsers()
    // 过滤掉 null 或 undefined 的用户，确保所有用户都有 id
    recommendedUsers.value = (users || [])
      .filter((user: any) => user && user.id)
      .slice(0, 5) // 只显示前5个
  } catch (error: any) {
    console.error('加载用户失败:', error)
  } finally {
    loadingRecommended.value = false
  }
}

// 添加好友
const addFriend = async (user: any) => {
  adding.value = user.id
  try {
    await sendFriendRequest(user.id)
    ElMessage.success(`已向 ${user.nickname || user.username} 发送好友请求`)

    recommendedUsers.value = recommendedUsers.value.filter(u => u.id !== user.id)
  } catch (error: any) {
    ElMessage.error(error.message || '发送请求失败')
  } finally {
    adding.value = null
  }
}

onMounted(() => {
  loadStats()
  loadRecommendedUsers()
})
</script>

<style scoped>
.posts-view {
  padding: 20px;
  background-color: #f5f7fa;
  min-height: calc(100vh - 140px);
}

.stats-card {
  position: sticky;
  top: 20px;
}

.user-stats {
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

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.recommend-card {
  position: sticky;
  top: 180px;
}

.recommend-list {
  min-height: 100px;
}

.empty-recommend {
  padding: 20px 0;
}

.recommend-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border-radius: 8px;
  transition: background-color 0.3s;
}

.recommend-item:hover {
  background-color: #f5f7fa;
}

.recommend-info {
  flex: 1;
}

.recommend-name {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
  margin-bottom: 4px;
}

.recommend-mutual {
  font-size: 12px;
  color: #909399;
}

:deep(.el-card__header) {
  padding: 15px 20px;
  border-bottom: 1px solid #ebeef5;
  background-color: #fafafa;
}

:deep(.el-card__body) {
  padding: 20px;
}
</style>

