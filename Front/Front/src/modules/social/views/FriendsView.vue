<template>
  <div class="friends-view">
    <el-row :gutter="20">
      <!-- 左侧：好友列表 -->
      <el-col :xs="24" :sm="24" :md="14">
        <el-card shadow="hover" class="friends-card">
          <template #header>
            <div class="card-header">
              <span>我的好友</span>
              <el-badge :value="friendsCount" class="badge" />
            </div>
          </template>
          <FriendsList @open-chat="handleOpenChat" />
        </el-card>
        
        <!-- 好友请求 -->
        <el-card shadow="hover" class="requests-card" style="margin-top: 20px;">
          <template #header>
            <div class="card-header">
              <span>好友请求</span>
              <el-badge :value="pendingCount" class="badge" type="warning" />
            </div>
          </template>
          
          <FriendManagement @request-handled="handleRequestHandled" />
        </el-card>
      </el-col>
      
      <!-- 右侧：搜索和推荐 -->
      <el-col :xs="24" :sm="24" :md="10">
        <el-card shadow="hover" class="search-card">
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center;gap:12px">
              <span>查找好友</span>
              <el-button size="small" @click="openPhotoSearch">照片找朋友</el-button>
            </div>
          </template>
          
          <SearchUser @added="handleFriendAdded" />
        </el-card>
      </el-col>
    </el-row>
    <SearchFriendDialog v-model="showPhotoSearch" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import FriendsList from '../components/FriendsList.vue'
import FriendManagement from '../components/FriendManagement.vue'
import SearchUser from '../components/SearchUser.vue'
import SearchFriendDialog from '@/modules/face/components/SearchFriendDialog.vue'
import { getFriendsList, getPendingRequests } from '@/api/social'

const emit = defineEmits<{
  'openChat': [conversationId: number]
}>()

const friendsCount = ref(0)
const pendingCount = ref(0)
const showPhotoSearch = ref(false)

const loadCounts = async () => {
  try {
    // 加载好友数量
    const friends = await getFriendsList()
    friendsCount.value = friends?.length || 0
    
    // 加载待处理请求数量
    const pending = await getPendingRequests()
    pendingCount.value = pending?.length || 0
  } catch (error: any) {
    console.error('加载统计失败:', error)
  }
}

const handleFriendAdded = () => {
  ElMessage.success('好友请求已发送')
  loadCounts()
}

const handleRequestHandled = () => {
  loadCounts()
}

// 处理打开聊天
const handleOpenChat = (conversationId: number) => {
  emit('openChat', conversationId)
}

const openPhotoSearch = () => { showPhotoSearch.value = true }

onMounted(() => {
  loadCounts()
})
</script>

<!-- 将对话框放入主模板根节点内以避免重复 template 错误 -->

<style scoped>
.friends-view {
  padding: 20px;
  background-color: #f5f7fa;
  min-height: calc(100vh - 140px);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.friends-card,
.requests-card,
.search-card {
  margin-bottom: 20px;
}

:deep(.el-card__header) {
  padding: 15px 20px;
  border-bottom: 1px solid #ebeef5;
  background-color: #fafafa;
}

:deep(.el-card__body) {
  padding: 20px;
}

.badge {
  margin-left: 10px;
}
</style>

