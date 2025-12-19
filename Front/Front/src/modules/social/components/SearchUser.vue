<template>
  <div class="search-user">
    <!-- 搜索框 -->
    <el-input
      v-model="searchQuery"
      placeholder="搜索用户（用户名/昵称/邮箱）"
      clearable
      @keyup.enter="handleSearch"
    >
      <template #prepend>
        <el-icon><Search /></el-icon>
      </template>
      <template #append>
        <el-button :icon="Search" @click="handleSearch" />
      </template>
    </el-input>

    <!-- 搜索结果 -->
    <div v-loading="searching" class="search-results">
      <div 
        v-for="user in searchResults"
        :key="user.id"
        class="user-card"
      >
        <el-avatar 
          :size="50" 
          :src="user.avatar_url || '/default-avatar.png'" 
          @click="viewProfile(user)"
          style="cursor: pointer;"
        />
        <div class="user-info">
          <div class="user-name">
            {{ user.nickname || user.username }}
          </div>
          <div class="user-meta">
            @{{ user.username }}
            <span v-if="user.email"> · {{ user.email }}</span>
          </div>
          <div v-if="user.bio" class="user-bio">
            {{ user.bio }}
          </div>
        </div>
        <div class="user-actions">
          <el-button 
            v-if="!isFriend(user.id) && !hasPendingRequest(user.id)"
            type="primary"
            size="small"
            :loading="adding === user.id"
            @click="addFriend(user)"
          >
            添加好友
          </el-button>
          <el-tag v-else-if="isFriend(user.id)" type="success" size="small">
            已是好友
          </el-tag>
          <el-tag v-else type="warning" size="small">
            已发送请求
          </el-tag>
        </div>
      </div>

      <!-- 空状态 -->
      <el-empty 
        v-if="!searching && searchResults.length === 0 && searched"
        description="未找到相关用户"
      />
      
      <!-- 初始状态 -->
      <div v-if="!searched && !searching" class="initial-state">
        <el-icon :size="80" color="#DCDFE6"><UserFilled /></el-icon>
        <p>输入用户名、昵称或邮箱进行搜索</p>
      </div>
    </div>

  <UserProfileDialog
    v-model="profileDialogVisible"
    :user-id="selectedUserId"
    @refresh="loadFriendshipStatus"
  />
  <el-dialog v-model="showFaceDialog" title="本人验证后发送好友请求" width="420px">
    <div class="form-group">
      <label>上传本人照片</label>
      <input type="file" accept="image/*" @change="(e:any)=>{ const f=e.target.files?.[0]; if(f) faceFile=f }" />
    </div>
    <div class="form-group">
      <label>匹配阈值（越低越严格）</label>
      <div style="display:flex;align-items:center;gap:8px;">
        <input type="range" min="0.3" max="0.9" step="0.01" v-model.number="faceThreshold" />
        <span>{{ faceThreshold.toFixed(2) }}</span>
      </div>
    </div>
    <template #footer>
      <el-button @click="showFaceDialog=false">取消</el-button>
      <el-button type="primary" @click="confirmSendWithFace">确认发送</el-button>
    </template>
  </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, UserFilled } from '@element-plus/icons-vue'
import { sendFriendRequest, sendFriendRequestWithFace, getFriendsList, getPendingRequests, searchUsers } from '@/api/social'
import UserProfileDialog from './UserProfileDialog.vue'

const emit = defineEmits<{
  added: []
}>()

const searchQuery = ref('')
const searching = ref(false)
const searched = ref(false)
const searchResults = ref<any[]>([])
const adding = ref<number | null>(null)
const faceFile = ref<File | null>(null)
const showFaceDialog = ref(false)
const targetUserForFace = ref<any | null>(null)
const faceThreshold = ref(0.6)
const friendIds = ref<number[]>([])
const pendingRequestIds = ref<number[]>([])
const profileDialogVisible = ref(false)
const selectedUserId = ref<number | null>(null)


// 加载好友和请求状态
const loadFriendshipStatus = async () => {
  try {
    // 加载好友列表
    const friends = await getFriendsList()
    
    // 提取所有好友ID
    friendIds.value = (friends || []).map((f: any) => {
      return f.friend.id === JSON.parse(localStorage.getItem('user') || '{}').id 
        ? f.user.id 
        : f.friend.id
    })
    
    // 加载待处理请求
    const pending = await getPendingRequests()
    pendingRequestIds.value = (pending || []).map((p: any) => p.user.id)
    
  } catch (error: any) {
    console.error('加载好友状态失败:', error)
  }
}

// 搜索用户
const handleSearch = async () => {
  if (!searchQuery.value.trim()) {
    ElMessage.warning('请输入搜索内容')
    return
  }

  searching.value = true
  searched.value = true
  
  try {
    const data = await searchUsers(searchQuery.value)
    searchResults.value = data || []
    
    if (searchResults.value.length === 0) {
      ElMessage.info('未找到匹配的用户')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '搜索失败')
    searchResults.value = []
  } finally {
    searching.value = false
  }
}

// 添加好友
const addFriend = async (user: any) => {
  adding.value = user.id
  try {
    await sendFriendRequest(user.id)
    ElMessage.success(`已向 ${user.nickname || user.username} 发送好友请求`)
    pendingRequestIds.value.push(user.id)
    emit('added')
  } catch (error: any) {
    const msg = error.message || ''
    if (msg.includes('人脸验证')) {
      targetUserForFace.value = user
      showFaceDialog.value = true
    } else {
      ElMessage.error(error.message || '发送请求失败')
    }
  } finally {
    adding.value = null
  }
}

const confirmSendWithFace = async () => {
  if (!targetUserForFace.value || !faceFile.value) {
    ElMessage.warning('请上传用于验证的人脸照片')
    return
  }
  try {
    await sendFriendRequestWithFace(targetUserForFace.value.id, faceFile.value, faceThreshold.value)
    ElMessage.success('好友请求已发送')
    pendingRequestIds.value.push(targetUserForFace.value.id)
    showFaceDialog.value = false
    faceFile.value = null
    targetUserForFace.value = null
  } catch (e: any) {
    ElMessage.error(e.message || '发送失败')
  }
}

const viewProfile = (user: any) => {
  if (user && user.id) {
    selectedUserId.value = user.id
    profileDialogVisible.value = true
  }
}

// 判断是否已是好友
const isFriend = (userId: number) => {
  return friendIds.value.includes(userId)
}

// 判断是否有待处理的请求
const hasPendingRequest = (userId: number) => {
  return pendingRequestIds.value.includes(userId)
}

// 组件挂载时加载数据
onMounted(() => {
  loadFriendshipStatus()
  const onUserUpdated = (e: any) => {
    try {
      const d = e?.detail || {}
      const uid = d.user_id
      const avatar = d.avatar_url
      const nick = d.nickname
      for (const u of searchResults.value as any[]) {
        if (u && u.id === uid) {
          if (avatar) u.avatar_url = avatar
          if (nick) u.nickname = nick
        }
      }
      // 推荐用户已移除
    } catch {}
  }
  try { window.addEventListener('user-updated', onUserUpdated as any) } catch {}
})
</script>

<style scoped>
.search-user {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.search-results {
  min-height: 300px;
  max-height: 500px;
  overflow-y: auto;
}

.user-card {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px;
  border: 1px solid #f0f0f0;
  border-radius: 8px;
  margin-bottom: 12px;
  transition: all 0.3s;
}

.user-card:hover {
  border-color: #409EFF;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.1);
}

.user-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.user-name {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.user-meta {
  font-size: 13px;
  color: #909399;
}

.user-bio {
  font-size: 13px;
  color: #606266;
  margin-top: 4px;
}

.user-actions {
  display: flex;
  align-items: center;
}

.initial-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  color: #909399;
}

.initial-state p {
  margin-top: 16px;
  font-size: 14px;
}

.recommended-users {
  margin-top: 20px;
}

.recommend-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.recommend-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  border-radius: 8px;
  transition: background-color 0.3s;
}

.recommend-item:hover {
  background-color: #f5f7fa;
}

.recommend-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.recommend-name {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.recommend-desc {
  font-size: 12px;
  color: #909399;
}
</style>

