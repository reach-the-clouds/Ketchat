<template>
  <div class="friends-list">
    <el-card shadow="hover">
      <template #header>
        <div class="card-header">
          <span><el-icon><User /></el-icon> 好友</span>
          <el-button 
            type="primary" 
            text 
            size="small"
            @click="showFriendManagement"
          >
            管理
          </el-button>
        </div>
      </template>

      <!-- 待处理请求提示 -->
      <el-alert
        v-if="pendingCount > 0"
        :title="`有 ${pendingCount} 条好友请求`"
        type="info"
        :closable="false"
        @click="showPendingRequests"
        style="cursor: pointer; margin-bottom: 12px;"
      />

      <!-- 好友列表 -->
      <div v-loading="loading" class="friends">
        <div 
          v-for="friendship in friends"
          :key="friendship.id"
          class="friend-item"
          @click="viewFriendProfile(friendship)"
        >
          <el-avatar 
            :size="40" 
            :src="getFriendUser(friendship).avatar_url || '/default-avatar.png'" 
          />
          <div class="friend-info">
            <div class="friend-name">
              {{ getFriendUser(friendship).nickname || getFriendUser(friendship).username }}
            </div>
            <div class="friend-status">在线</div>
          </div>
        </div>

        <el-empty 
          v-if="!loading && friends.length === 0" 
          description="暂无好友" 
          :image-size="80"
        />
      </div>

      <el-button 
        type="primary" 
        text 
        style="width: 100%; margin-top: 12px;"
        @click="showSearchUser"
      >
        <el-icon><Plus /></el-icon> 添加好友
      </el-button>
    </el-card>

    <!-- 好友管理弹窗 -->
    <el-dialog
      v-model="managementDialogVisible"
      title="好友管理"
      width="700px"
      :append-to-body="true"
    >
      <FriendManagement @refresh="loadFriends" />
    </el-dialog>

    <!-- 添加好友弹窗 -->
    <el-dialog
      v-model="searchDialogVisible"
      title="添加好友"
      width="500px"
      :append-to-body="true"
    >
      <SearchUser @added="handleUserAdded" />
    </el-dialog>

    <!-- 用户主页弹窗 -->
    <UserProfileDialog
      v-model="profileDialogVisible"
      :user-id="selectedUserId"
      @refresh="loadFriends"
      @open-chat="handleOpenChat"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { User, Plus } from '@element-plus/icons-vue'
import { getFriendsList, getPendingRequests } from '@/api/social'
import type { Friendship } from '@/api/social'
import FriendManagement from './FriendManagement.vue'
import SearchUser from './SearchUser.vue'
import UserProfileDialog from './UserProfileDialog.vue'

const emit = defineEmits<{
  'openChat': [conversationId: number]
}>()

const friends = ref<Friendship[]>([])
const pendingRequests = ref<Friendship[]>([])
const loading = ref(false)
const managementDialogVisible = ref(false)
const searchDialogVisible = ref(false)
const profileDialogVisible = ref(false)
const selectedUserId = ref<number | null>(null)

const pendingCount = computed(() => pendingRequests.value.length)

// 获取好友用户信息（处理双向关系）
const getFriendUser = (friendship: Friendship) => {
  // 添加空值检查
  if (!friendship || !friendship.user || !friendship.friend) {
    return { id: 0, username: '未知用户', nickname: '未知用户' }
  }
  
  const currentUser = localStorage.getItem('user')
  if (currentUser) {
    const user = JSON.parse(currentUser)
    return friendship.user.id === user.id ? friendship.friend : friendship.user
  }
  return friendship.friend
}

// 加载好友列表
const loadFriends = async () => {
  loading.value = true
  try {
    const data = await getFriendsList()
    // 过滤掉 null 或无效的好友关系
    friends.value = (data || []).filter((f: any) => 
      f && f.user && f.friend && f.user.id && f.friend.id
    )
  } catch (error: any) {
    ElMessage.error(error.message || '加载好友列表失败')
  } finally {
    loading.value = false
  }
}

// 加载待处理请求
const loadPendingRequests = async () => {
  try {
    const data = await getPendingRequests()
    pendingRequests.value = data || []
  } catch (error: any) {
    console.error('加载待处理请求失败:', error)
  }
}

// 显示好友管理
const showFriendManagement = () => {
  managementDialogVisible.value = true
}

// 显示待处理请求
const showPendingRequests = () => {
  managementDialogVisible.value = true
}

// 显示搜索用户
const showSearchUser = () => {
  searchDialogVisible.value = true
}

// 添加好友成功回调
const handleUserAdded = () => {
  searchDialogVisible.value = false
  loadFriends()
  loadPendingRequests()
}

// 查看好友主页
const viewFriendProfile = (friendship: Friendship) => {
  const friendUser = getFriendUser(friendship)
  if (friendUser && friendUser.id) {
    selectedUserId.value = friendUser.id
    profileDialogVisible.value = true
  }
}

// 处理打开聊天
const handleOpenChat = (conversationId: number) => {
  emit('openChat', conversationId)
}

onMounted(() => {
  loadFriends()
  loadPendingRequests()
  
  // 定期检查待处理请求
  setInterval(loadPendingRequests, 30000) // 每30秒检查一次
  const onUserUpdated = (e: any) => {
    try {
      const d = e?.detail || {}
      const uid = d.user_id
      const avatar = d.avatar_url
      const nick = d.nickname
      const updateUserObj = (u: any) => {
        if (!u) return
        if (u.id === uid) {
          if (avatar) u.avatar_url = avatar
          if (nick) u.nickname = nick
        }
      }
      for (const f of friends.value as any[]) {
        updateUserObj(f.user)
        updateUserObj(f.friend)
      }
      for (const p of pendingRequests.value as any[]) {
        updateUserObj(p.user)
        updateUserObj(p.friend)
      }
    } catch {}
  }
  try { window.addEventListener('user-updated', onUserUpdated as any) } catch {}
})
</script>

<style scoped>
.friends-list {
  position: sticky;
  top: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.card-header span {
  display: flex;
  align-items: center;
  gap: 8px;
}

.friends {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 400px;
  overflow-y: auto;
}

.friend-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px;
  border-radius: 8px;
  cursor: pointer;
  transition: background-color 0.3s;
}

.friend-item:hover {
  background-color: #f5f7fa;
}

.friend-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.friend-name {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.friend-status {
  font-size: 12px;
  color: #67c23a;
}
</style>

