<template>
  <div class="friend-management">
    <el-tabs v-model="activeTab">
      <!-- 我的好友 -->
      <el-tab-pane label="我的好友" name="friends">
        <div v-loading="loading" class="tab-content">
          <div 
            v-for="friendship in friends"
            :key="friendship.id"
            class="friend-card"
          >
            <el-avatar 
              :size="50" 
              :src="getFriendUser(friendship).avatar_url || '/default-avatar.png'" 
              @click="viewProfile(getFriendUser(friendship))"
              style="cursor: pointer;"
            />
            <div class="friend-info">
              <div class="friend-name">
                {{ getFriendUser(friendship).nickname || getFriendUser(friendship).username }}
              </div>
              <div class="friend-meta">
                成为好友于 {{ formatDate(friendship.created_at) }}
              </div>
            </div>
            <div class="friend-actions">
              <el-button size="small" text @click="viewProfile(getFriendUser(friendship))">
                查看主页
              </el-button>
              <el-button 
                size="small" 
                type="danger" 
                text
                @click="removeFriend(friendship.id)"
              >
                删除好友
              </el-button>
            </div>
          </div>

          <el-empty v-if="!loading && friends.length === 0" description="暂无好友" />
        </div>
      </el-tab-pane>

      <!-- 好友请求 -->
      <el-tab-pane name="requests">
        <template #label>
          好友请求
          <el-badge v-if="pendingRequests.length > 0" :value="pendingRequests.length" class="tab-badge" />
        </template>
        
        <div v-loading="loading" class="tab-content">
          <div 
            v-for="request in pendingRequests"
            :key="request.id"
            class="request-card"
          >
            <el-avatar 
              :size="50" 
              :src="request.user.avatar_url || '/default-avatar.png'" 
              @click="viewProfile(request.user)"
              style="cursor: pointer;"
            />
            <div class="request-info">
              <div class="request-name">
                {{ request.user.nickname || request.user.username }}
              </div>
              <div class="request-meta">
                {{ formatDate(request.created_at) }} 请求添加您为好友
              </div>
            </div>
            <div class="request-actions">
              <el-button 
                size="small" 
                type="primary"
                :loading="processing === request.id"
                @click="acceptRequest(request.id)"
              >
                接受
              </el-button>
              <el-button 
                size="small"
                :loading="processing === request.id"
                @click="rejectRequest(request.id)"
              >
                拒绝
              </el-button>
            </div>
          </div>

          <el-empty v-if="!loading && pendingRequests.length === 0" description="暂无好友请求" />
        </div>
      </el-tab-pane>

      <!-- 我发送的请求 -->
      <el-tab-pane label="我的请求" name="sent">
        <div v-loading="loading" class="tab-content">
          <div 
            v-for="request in sentRequests"
            :key="request.id"
            class="request-card"
          >
            <el-avatar 
              :size="50" 
              :src="request.friend.avatar_url || '/default-avatar.png'" 
              @click="viewProfile(request.friend)"
              style="cursor: pointer;"
            />
            <div class="request-info">
              <div class="request-name">
                {{ request.friend.nickname || request.friend.username }}
              </div>
              <div class="request-meta">
                <el-tag v-if="request.status === 'pending'" type="warning" size="small">
                  等待对方确认
                </el-tag>
                <el-tag v-else-if="request.status === 'accepted'" type="success" size="small">
                  已接受
                </el-tag>
                <el-tag v-else type="info" size="small">
                  {{ request.status }}
                </el-tag>
              </div>
            </div>
            <div class="request-actions">
              <el-button 
                v-if="request.status === 'pending'"
                size="small" 
                type="danger"
                text
                @click="cancelRequest(request.id)"
              >
                取消请求
              </el-button>
            </div>
          </div>

          <el-empty v-if="!loading && sentRequests.length === 0" description="暂无发送的请求" />
        </div>
      </el-tab-pane>
    </el-tabs>

    <!-- 用户主页弹窗 -->
    <UserProfileDialog
      v-model="profileDialogVisible"
      :user-id="selectedUserId"
      @refresh="loadData"
    />
  </div>
  <el-dialog v-model="showAcceptFaceDialog" title="本人验证后接受好友" width="420px">
    <div class="form-group">
      <label>上传本人照片</label>
      <input type="file" accept="image/*" @change="(e:any)=>{ const f=e.target.files?.[0]; if(f) acceptFaceFile=f }" />
    </div>
    <div class="form-group">
      <label>匹配阈值（越低越严格）</label>
      <div style="display:flex;align-items:center;gap:8px;">
        <input type="range" min="0.3" max="0.9" step="0.01" v-model.number="acceptThreshold" />
        <span>{{ acceptThreshold.toFixed(2) }}</span>
      </div>
    </div>
    <template #footer>
      <el-button @click="showAcceptFaceDialog=false">取消</el-button>
      <el-button type="primary" @click="confirmAcceptWithFace">确认接受</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  getFriendsList, 
  getPendingRequests, 
  getFriendships,
  acceptFriendRequest, acceptFriendRequestWithFace,
  rejectFriendRequest,
  blockUser,
  deleteFriendship,
  unfriend
} from '@/api/social'
import type { Friendship } from '@/api/social'
import UserProfileDialog from './UserProfileDialog.vue'

const emit = defineEmits<{
  refresh: []
}>()

const activeTab = ref('friends')
const friends = ref<Friendship[]>([])
const pendingRequests = ref<Friendship[]>([])
const sentRequests = ref<Friendship[]>([])
const loading = ref(false)
const processing = ref<number | null>(null)
const profileDialogVisible = ref(false)
const selectedUserId = ref<number | null>(null)
const showAcceptFaceDialog = ref(false)
const acceptFaceFile = ref<File | null>(null)
const acceptTargetId = ref<number | null>(null)
const acceptThreshold = ref(0.6)

// 获取好友用户信息
const getFriendUser = (friendship: Friendship) => {
  const currentUser = localStorage.getItem('user')
  if (currentUser) {
    const user = JSON.parse(currentUser)
    return friendship.user.id === user.id ? friendship.friend : friendship.user
  }
  return friendship.friend
}

// 加载数据
const loadData = async () => {
  loading.value = true
  try {
    const [friendsList, pendingList, allList] = await Promise.all([
      getFriendsList(),
      getPendingRequests(),
      getFriendships()
    ])
    
    friends.value = friendsList || []
    pendingRequests.value = pendingList || []
    
    // 过滤出自己发送的请求
    const currentUser = JSON.parse(localStorage.getItem('user') || '{}')
    sentRequests.value = (allList || []).filter(
      (f: Friendship) => f.user.id === currentUser.id
    )
  } catch (error: any) {
    ElMessage.error(error.message || '加载失败')
  } finally {
    loading.value = false
  }
}

// 接受好友请求
const acceptRequest = async (id: number) => {
  processing.value = id
  try {
    await acceptFriendRequest(id)
    ElMessage.success('已接受好友请求')
    loadData()
    emit('refresh')
  } catch (error: any) {
    const msg = error.message || ''
    if (msg.includes('人脸验证')) {
      acceptTargetId.value = id
      showAcceptFaceDialog.value = true
    } else {
      ElMessage.error(error.message || '操作失败')
    }
  } finally {
    processing.value = null
  }
}

const confirmAcceptWithFace = async () => {
  if (!acceptTargetId.value || !acceptFaceFile.value) {
    ElMessage.warning('请上传用于验证的人脸照片')
    return
  }
  try {
    await acceptFriendRequestWithFace(acceptTargetId.value, acceptFaceFile.value, acceptThreshold.value)
    ElMessage.success('已接受好友请求')
    showAcceptFaceDialog.value = false
    acceptFaceFile.value = null
    acceptTargetId.value = null
    loadData()
    emit('refresh')
  } catch (e: any) {
    ElMessage.error(e.message || '操作失败')
  }
}

// 拒绝好友请求
const rejectRequest = async (id: number) => {
  processing.value = id
  try {
    await rejectFriendRequest(id)
    ElMessage.success('已拒绝好友请求')
    loadData()
  } catch (error: any) {
    ElMessage.error(error.message || '操作失败')
  } finally {
    processing.value = null
  }
}

// 删除好友（或移除好友关系）
const removeFriend = async (id: number) => {
  ElMessageBox.confirm(
    '确定要删除这个好友吗？',
    '确认删除',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(async () => {
    try {
      await unfriend(id)
      ElMessage.success('已删除好友关系')
      loadData()
      emit('refresh')
    } catch (error: any) {
      ElMessage.error(error.message || '删除失败')
    }
  }).catch(() => {})
}

// 取消我发出的请求（删除待处理的好友请求记录）
const cancelRequest = async (id: number) => {
  try {
    await unfriend(id)
    ElMessage.success('已取消请求')
    loadData()
  } catch (error: any) {
    ElMessage.error(error.message || '取消失败')
  }
}

// 查看主页
const viewProfile = (user: any) => {
  if (user && user.id) {
    selectedUserId.value = user.id
    profileDialogVisible.value = true
  } else {
    ElMessage.error('用户信息无效')
  }
}

// 格式化日期
const formatDate = (date: string) => {
  return new Date(date).toLocaleDateString()
}

onMounted(() => {
  loadData()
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
      for (const s of sentRequests.value as any[]) {
        updateUserObj(s.user)
        updateUserObj(s.friend)
      }
    } catch {}
  }
  try { window.addEventListener('user-updated', onUserUpdated as any) } catch {}
})
</script>

<style scoped>
.friend-management {
  min-height: 400px;
}

.tab-badge {
  margin-left: 8px;
}

.tab-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 500px;
  overflow-y: auto;
}

.friend-card,
.request-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border: 1px solid #f0f0f0;
  border-radius: 8px;
  transition: all 0.3s;
}

.friend-card:hover,
.request-card:hover {
  border-color: #409EFF;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.1);
}

.friend-info,
.request-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.friend-name,
.request-name {
  font-size: 15px;
  font-weight: 500;
  color: #303133;
}

.friend-meta,
.request-meta {
  font-size: 13px;
  color: #909399;
}

.friend-actions,
.request-actions {
  display: flex;
  gap: 8px;
}
</style>
