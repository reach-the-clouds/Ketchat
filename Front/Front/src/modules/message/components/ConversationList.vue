<template>
  <div class="conversation-list">
    <div
      v-for="conversation in conversations"
      :key="conversation.id"
      :class="['conversation-item', { active: conversation.id === activeConversationId }]"
      @click="$emit('select', conversation.id)"
      @contextmenu.prevent="handleContextMenu($event, conversation.id)"
    >
      <el-avatar 
        :size="50" 
        :src="getOtherUser(conversation)?.profile?.avatar_url || '/default-avatar.png'"
        @click.stop="viewUserProfile(conversation)"
        style="cursor: pointer;"
      />
      
      <div class="conversation-info">
        <div class="conversation-header">
          <span class="conversation-name">
            {{ getConversationName(conversation) }}
          </span>
          <span class="conversation-time">{{ formatTime(conversation.last_message_at) }}</span>
        </div>
        <div class="conversation-preview">
          <span class="last-message">{{ getLastMessagePreview(conversation) }}</span>
          <el-badge 
            v-if="conversation.unread_count && conversation.unread_count > 0" 
            :value="conversation.unread_count" 
            class="unread-badge"
          />
        </div>
      </div>

      <!-- 删除按钮 -->
      <el-button
        class="delete-btn"
        text
        circle
        size="small"
        @click.stop="handleDeleteClick(conversation.id)"
      >
        <el-icon><Delete /></el-icon>
      </el-button>
    </div>

    <el-empty 
      v-if="conversations.length === 0" 
      description="暂无会话" 
      :image-size="100"
    />
    <UserProfileDialog
      v-model="profileDialogVisible"
      :user-id="selectedUserId"
      @openChat="id => emit('select', id)"
    />
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { Delete } from '@element-plus/icons-vue'
import { ElMessageBox, ElMessage } from 'element-plus'
import type { Conversation } from '@/api/message'
import { deleteConversation, createChatWebSocket } from '@/api/message'
import UserProfileDialog from '@/modules/social/components/UserProfileDialog.vue'

const props = defineProps<{
  conversations: Conversation[]
  activeConversationId: number | null
}>()

const emit = defineEmits<{
  select: [id: number]
  refresh: []
  conversationDeleted: [id: number]
}>()

// WebSocket 连接
const chatWs = ref<WebSocket | null>(null)
const wsConnected = ref(false)
const profileDialogVisible = ref(false)
const selectedUserId = ref<number | null>(null)

// 获取当前用户
const getCurrentUserId = () => {
  const user = JSON.parse(localStorage.getItem('user') || '{}')
  return user.id
}

// 获取对话中的其他用户
const getOtherUser = (conversation: Conversation) => {
  const currentUserId = getCurrentUserId()
  const otherParticipant = conversation.participants?.find(
    p => p.user.id !== currentUserId && !p.is_deleted
  )
  return otherParticipant?.user
}

const viewUserProfile = (conversation: Conversation) => {
  const u = getOtherUser(conversation)
  if (u && u.id) {
    selectedUserId.value = u.id
    profileDialogVisible.value = true
  }
}

// 获取会话显示名称
const getConversationName = (conversation: Conversation) => {
  const currentUserId = getCurrentUserId()
  const otherParticipants = conversation.participants?.filter(
    p => p.user.id !== currentUserId && !p.is_deleted
  ) || []
  
  if (otherParticipants.length === 0) {
    return '未知会话'
  } else if (otherParticipants.length === 1) {
    const user = otherParticipants[0]?.user
    if (!user) return '未知会话'
    return user.profile?.nickname || user.username
  } else {
    // 多人会话
    const names = otherParticipants.slice(0, 3).map(p => 
      p?.user?.profile?.nickname || p?.user?.username || '未知用户'
    )
    const suffix = otherParticipants.length > 3 ? `等${otherParticipants.length}人` : ''
    return names.join('、') + suffix
  }
}

// 获取最后一条消息预览
const getLastMessagePreview = (conversation: Conversation) => {
  const lastMessage = conversation.last_message
  if (!lastMessage) return '暂无消息'
  
  if (lastMessage.is_recalled) {
    return '[消息已撤回]'
  }
  
  switch (lastMessage.message_type) {
    case 'image':
      return '[图片]'
    case 'file':
      return '[文件]'
    case 'system':
      return '[系统消息]'
    default:
      return lastMessage.content || '...'
  }
}

// 格式化时间
const formatTime = (dateString?: string) => {
  if (!dateString) return ''
  
  const date = new Date(dateString)
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const days = Math.floor(diff / (1000 * 60 * 60 * 24))
  
  if (days === 0) {
    // 今天，显示时间
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  } else if (days === 1) {
    return '昨天'
  } else if (days < 7) {
    return `${days}天前`
  } else {
    return date.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' })
  }
}

// 处理删除会话点击
const handleDeleteClick = async (conversationId: number) => {
  const conv = (props.conversations || []).find(c => c.id === conversationId)
  const participantCount = conv?.participants?.filter(p => !p.is_deleted).length || 0
  const message = participantCount === 2
    ? '这是双人会话，删除后双方的会话都会被移除且会话文件将被清理。确定要删除吗？'
    : '删除后该会话将从你的列表移除，所有参与者都删除后会话与文件才会清理。确定要删除吗？'

  try {
    await ElMessageBox.confirm(
      message,
      '删除会话',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning',
        confirmButtonClass: 'el-button--danger'
      }
    )

    await deleteConversation(conversationId)
    ElMessage.success('会话已删除')
    emit('conversationDeleted', conversationId)
    emit('refresh')
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
    }
  }
}

// 处理右键菜单
const handleContextMenu = (event: MouseEvent, conversationId: number) => {
  handleDeleteClick(conversationId)
}

// 初始化 WebSocket 连接
const initWebSocket = () => {
  try {
    chatWs.value = createChatWebSocket(handleWebSocketMessage, handleWebSocketError)
    
    // 监听连接打开事件
    if (chatWs.value) {
      chatWs.value.addEventListener('open', () => {
        wsConnected.value = true
        console.log('会话列表 WebSocket 已连接')
      })
      
      chatWs.value.addEventListener('close', () => {
        wsConnected.value = false
        console.log('会话列表 WebSocket 已断开')
        // 自动重连（3秒后）
        setTimeout(() => {
          if (!chatWs.value || chatWs.value.readyState === WebSocket.CLOSED) {
            initWebSocket()
          }
        }, 3000)
      })
    }
  } catch (error) {
    console.error('会话列表 WebSocket 连接失败:', error)
  }
}

// 处理 WebSocket 消息
const handleWebSocketMessage = (data: any) => {
  switch (data.type) {
    case 'new_message':
      // 收到新消息时刷新会话列表
      console.log('收到新消息，刷新会话列表')
      emit('refresh')
      break
    
    case 'message_read':
      // 消息已读时刷新会话列表（更新未读数）
      emit('refresh')
      break
    
    case 'connection':
      console.log('会话列表 WebSocket 连接建立')
      break
    case 'user_updated':
      try {
        const uid = data.user_id
        const avatar = data.avatar_url
        const nick = data.nickname
        for (const conv of (props.conversations || [])) {
          const parts = conv.participants || []
          for (const p of parts) {
            if (p.user && p.user.id === uid && p.user.profile) {
              if (avatar) p.user.profile.avatar_url = avatar
              if (nick) p.user.profile.nickname = nick
            }
          }
        }
      } catch {}
      break
    
    case 'error':
      console.error('会话列表 WebSocket 错误:', data.message)
      break
    case 'conversation_deleted':
      emit('refresh')
      break
  }
}

// 处理 WebSocket 错误
const handleWebSocketError = (error: any) => {
  console.error('会话列表 WebSocket 错误:', error)
  wsConnected.value = false
}

onMounted(() => {
  initWebSocket()
})

onUnmounted(() => {
  // 关闭 WebSocket 连接
  if (chatWs.value) {
    chatWs.value.close()
  }
})
</script>

<style scoped>
.conversation-list {
  flex: 1;
  overflow-y: auto;
  background: white;
}

.conversation-item {
  display: flex;
  align-items: center;
  padding: 16px 20px;
  gap: 12px;
  cursor: pointer;
  border-bottom: 1px solid #f0f2f5;
  transition: all 0.3s ease;
  position: relative;
}

.delete-btn {
  opacity: 0;
  transition: opacity 0.3s ease;
  color: #909399;
  margin-left: auto;
}

.conversation-item:hover .delete-btn {
  opacity: 1;
}

.delete-btn:hover {
  color: #f56c6c;
}

.conversation-item::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  opacity: 0;
  transition: opacity 0.3s ease;
}

.conversation-item:hover {
  background-color: #f8f9fa;
}

.conversation-item.active {
  background: linear-gradient(90deg, rgba(102, 126, 234, 0.08) 0%, transparent 100%);
}

.conversation-item.active::before {
  opacity: 1;
}

.conversation-item :deep(.el-avatar) {
  border: 2px solid #f0f2f5;
  transition: border-color 0.3s ease;
}

.conversation-item.active :deep(.el-avatar) {
  border-color: #667eea;
}

.conversation-info {
  flex: 1;
  min-width: 0;
}

.conversation-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.conversation-name {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.conversation-item.active .conversation-name {
  color: #667eea;
}

.conversation-time {
  font-size: 11px;
  color: #c0c4cc;
  flex-shrink: 0;
  margin-left: 8px;
}

.conversation-preview {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

.last-message {
  font-size: 13px;
  color: #909399;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  max-width: 200px;
}

.unread-badge {
  flex-shrink: 0;
}

.unread-badge :deep(.el-badge__content) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  font-weight: 600;
}

/* 空状态 */
:deep(.el-empty) {
  padding: 40px 20px;
}

:deep(.el-empty__description) {
  color: #909399;
  font-size: 14px;
}

/* 滚动条样式 */
.conversation-list::-webkit-scrollbar {
  width: 6px;
}

.conversation-list::-webkit-scrollbar-track {
  background: transparent;
}

.conversation-list::-webkit-scrollbar-thumb {
  background: #dcdfe6;
  border-radius: 3px;
}

.conversation-list::-webkit-scrollbar-thumb:hover {
  background: #c0c4cc;
}
</style>
