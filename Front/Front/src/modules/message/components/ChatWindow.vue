<template>
  <div class="chat-window">
    <ChatHeader 
      :name="getOtherUserName()" 
      :avatar="getOtherUserAvatar()" 
      :online="wsConnected" 
      @close="$emit('close')" 
    />

    <!-- 消息列表 -->
    <div ref="messagesContainer" class="messages-container">
      <!-- 加载状态 -->
      <div v-if="loadingMessages" class="loading-wrapper">
        <el-icon class="is-loading loading-icon"><Loading /></el-icon>
        <span class="loading-text">加载消息中...</span>
      </div>

      <div v-else>
        <MessageList 
          v-if="messages.length > 0"
          :messages="messages"
          :current-user-id="currentUserId"
          :other-user-typing="otherUserTyping"
          :typing-text="getOtherUserName() + ' 正在输入...'"
          @recall="handleRecall"
          @delete="handleDelete"
        />
        <div v-else class="empty-messages">
          <el-icon :size="60" color="#c0c4cc"><ChatDotRound /></el-icon>
          <p>暂无消息，开始聊天吧</p>
        </div>
      </div>

      
    </div>

    <ChatInputBar 
      :conversation-id="conversationId" 
      :chat-ws="chatWs" 
      :ws-connected="wsConnected" 
      :send-disabled="sendDisabled" 
      @sent="onMessageSent" 
      @openFiles="showFilesDialog = true"
    />
  </div>
  <ChatFilesDialog v-model:visible="showFilesDialog" :conversation-id="conversationId" />
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, nextTick, computed } from 'vue'
import { Loading, ChatDotRound } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import ChatFilesDialog from '@/modules/message/components/chat-files/ChatFilesDialog.vue'
import ChatInputBar from '@/modules/message/components/chat-files/ChatInputBar.vue'
import ChatHeader from '@/modules/message/components/chat-files/ChatHeader.vue'
import MessageList from '@/modules/message/components/chat-files/MessageList.vue'
import { getMessages, getConversation, recallMessage, deleteMessage, createChatWebSocket, type Message, type Conversation } from '@/api/message'
import { getFriendsList } from '@/api/social'

const props = defineProps<{
  conversationId: number
}>()

const emit = defineEmits<{
  close: []
  messageSent: []
}>()

const messages = ref<Message[]>([])
const seenMessageIds = new Set<number>()
const conversation = ref<Conversation | null>(null)
const messagesContainer = ref<HTMLElement>()
const loadingMessages = ref(false)
const currentUserId = ref(0)
const showFilesDialog = ref(false)

// WebSocket 相关
const chatWs = ref<WebSocket | null>(null)
const wsConnected = ref(false)
const otherUserTyping = ref(false)
const typingTimeout = ref<number | null>(null)

const isFriend = ref(false)
const sendDisabled = computed(() => false)

const refreshFriendStatus = async () => {
  try {
    const other = getOtherUser()
    const otherId = other?.id
    const meId = currentUserId.value
    if (!otherId || !meId) { isFriend.value = false; return }
    const friends = await getFriendsList()
    isFriend.value = (friends || []).some((f: any) => {
      const isPair = (f.user.id === meId && f.friend.id === otherId) || (f.friend.id === meId && f.user.id === otherId)
      return isPair && f.status === 'accepted'
    })
  } catch { isFriend.value = false }
}

// 获取当前用户信息
const getCurrentUser = () => {
  const user = JSON.parse(localStorage.getItem('user') || '{}')
  currentUserId.value = user.id
  return user
}

// 获取对方用户信息
const getOtherUser = () => {
  if (!conversation.value) return null
  const otherParticipant = conversation.value.participants?.find(
    p => p.user.id !== currentUserId.value && !p.is_deleted
  )
  return otherParticipant?.user
}

// 获取对方用户头像
const getOtherUserAvatar = () => {
  const user = getOtherUser()
  return user?.profile?.avatar_url || ''
}

// 获取对方用户名称
const getOtherUserName = () => {
  if (!conversation.value) return '加载中...'
  
  const currentUserId_val = currentUserId.value
  const otherParticipants = conversation.value.participants?.filter(
    p => p.user.id !== currentUserId_val && !p.is_deleted
  ) || []
  
  if (otherParticipants.length === 0) {
    return '未知用户'
  } else if (otherParticipants.length === 1) {
    const user = otherParticipants[0]?.user
    if (!user) return '未知用户'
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

// 初始化 WebSocket 连接
const initWebSocket = () => {
  try {
    const token = localStorage.getItem('access_token')
    if (!token) {
      wsConnected.value = false
      return
    }
    chatWs.value = createChatWebSocket(handleWebSocketMessage, handleWebSocketError)
    
    // 监听连接打开事件
    if (chatWs.value) {
      chatWs.value.addEventListener('open', () => {
        wsConnected.value = true
        console.log('聊天 WebSocket 已连接')
      })
      
      chatWs.value.addEventListener('close', () => {
        wsConnected.value = false
        console.log('聊天 WebSocket 已断开')
        // 自动重连（3秒后）
        setTimeout(() => {
          if (!chatWs.value || chatWs.value.readyState === WebSocket.CLOSED) {
            initWebSocket()
          }
        }, 3000)
      })
    }
  } catch (error) {
    console.error('WebSocket 连接失败:', error)
  }
}

// 处理 WebSocket 消息
const handleWebSocketMessage = (data: any) => {
  console.log('收到 WebSocket 消息:', data)
  
  switch (data.type) {
    case 'connection':
      // 连接成功
      console.log('WebSocket 连接建立:', data.message)
      break
    
    case 'new_message':
      // 收到新消息
      handleNewMessage(data.message)
      break
    
    case 'user_typing':
      // 对方正在输入
      handleUserTyping(data)
      break
    
    // 忽略已读事件
    
    case 'user_status':
      // 用户状态变化
      console.log('用户状态:', data.user_id, data.status)
      break

    case 'user_updated':
      // 用户资料更新（头像/昵称）
      if (conversation.value) {
        const uid = data.user_id
        const avatar = data.avatar_url
        const nick = data.nickname
        const participants = conversation.value.participants || []
        for (const p of participants) {
          if (p.user && p.user.id === uid) {
            if (p.user.profile) {
              if (avatar) p.user.profile.avatar_url = avatar
              if (nick) p.user.profile.nickname = nick
            }
          }
        }
      }
      // 同步更新消息列表中该用户的头像/昵称
      if (messages.value && messages.value.length > 0) {
        for (const m of messages.value) {
          if (m.sender && m.sender.id === data.user_id) {
            if (m.sender.profile) {
              if (data.avatar_url) m.sender.profile.avatar_url = data.avatar_url
              if (data.nickname) m.sender.profile.nickname = data.nickname
            }
          }
        }
      }
      refreshFriendStatus()
      break

    case 'message_recalled':
      if (data.message) {
        const idNum = Number((data.message as any).id)
        const idx = messages.value.findIndex(m => Number((m as any).id) === idNum)
        if (idx !== -1) {
          messages.value[idx] = data.message
        }
      }
      break
    
    case 'error':
      // 错误消息
      console.error('WebSocket 错误:', data.message)
      break
    case 'conversation_deleted':
      if (Number(data.conversation_id) === Number(props.conversationId)) {
        ElMessage.warning('会话已被删除')
        emit('close')
      }
      break
  }
}

// 处理 WebSocket 错误
const handleWebSocketError = (error: any) => {
  console.error('WebSocket 错误:', error)
  wsConnected.value = false
}

// 处理新消息
const handleNewMessage = (message: Message) => {
  // 如果消息属于当前会话
  const msgConvId = Number((message as any).conversation)
  const currentConvId = Number(props.conversationId)
  if (msgConvId === currentConvId) {
    // 检查消息是否已存在（避免重复）
    const idNum = Number((message as any).id)
    if (!seenMessageIds.has(idNum)) {
      messages.value.push(message)
      seenMessageIds.add(idNum)
      nextTick(() => {
        scrollToBottom()
      })
      try {
        if (message.sender && message.sender.id !== currentUserId.value && chatWs.value && wsConnected.value) {
          // 主动标记为已读，避免未读数持续增长
          import('@/api/message').then(m => m.sendMarkReadViaWebSocket(chatWs.value as WebSocket, props.conversationId, message.id)).catch(() => {})
        }
        try { window.dispatchEvent(new CustomEvent('unread-refresh')) } catch {}
        try { window.dispatchEvent(new CustomEvent('conversations-refresh')) } catch {}
      } catch {}
    }
  }
  
  // 触发会话列表刷新
  emit('messageSent')
}

// 处理用户正在输入
const handleUserTyping = (data: any) => {
  if (data.conversation_id === props.conversationId && data.user_id !== currentUserId.value) {
    otherUserTyping.value = data.is_typing
    
    // 如果正在输入，3秒后自动清除状态
    if (data.is_typing) {
      if (typingTimeout.value) {
        clearTimeout(typingTimeout.value)
      }
      typingTimeout.value = window.setTimeout(() => {
        otherUserTyping.value = false
      }, 3000)
    }
  }
}

// 已读相关逻辑移除

// 加载会话详情
const loadConversation = async () => {
  try {
    conversation.value = await getConversation(props.conversationId)
    await refreshFriendStatus()
  } catch (error: any) {
    console.error('加载会话详情失败:', error)
  }
}

// 加载消息
const loadMessages = async () => {
  loadingMessages.value = true
  try {
    const data = await getMessages(props.conversationId)
    messages.value = data
    seenMessageIds.clear()
    for (const m of data) {
      const idNum = Number((m as any).id)
      if (!Number.isNaN(idNum)) seenMessageIds.add(idNum)
    }
    
    // 不再调用已读接口
    
    // 滚动到底部
    await nextTick()
    scrollToBottom()
  } catch (error: any) {
    ElMessage.error(error.message || '加载消息失败')
  } finally {
    loadingMessages.value = false
  }
}

const onMessageSent = async (newMessage?: Message) => {
  emit('messageSent')
  if (newMessage) {
    const idNum = Number((newMessage as any).id)
    if (Number.isNaN(idNum) || !seenMessageIds.has(idNum)) {
      messages.value.push(newMessage)
      if (!Number.isNaN(idNum)) seenMessageIds.add(idNum)
    }
    await nextTick()
    scrollToBottom()
  } else {
    await loadMessages()
  }
}

const markCurrentConversationRead = async () => {
  try {
    if (chatWs.value && wsConnected.value) {
      const mod = await import('@/api/message')
      mod.sendMarkReadViaWebSocket(chatWs.value as WebSocket, props.conversationId)
    } else {
      const mod = await import('@/api/message')
      await mod.markConversationAsRead(props.conversationId)
    }
    try { window.dispatchEvent(new CustomEvent('conversations-refresh')) } catch {}
    try { window.dispatchEvent(new CustomEvent('unread-refresh')) } catch {}
  } catch {}
}

// 处理输入变化（发送正在输入状态）
let inputTimer: number | null = null

// 撤回消息
const handleRecall = async (messageId: number) => {
  try {
    await ElMessageBox.confirm('确定要撤回这条消息吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await recallMessage(messageId)
    const index = messages.value.findIndex(m => m.id === messageId)
    if (index !== -1) {
      const old = messages.value[index]
      messages.value[index] = { ...(old as any), is_recalled: true, content: '[消息已撤回]' } as any
    }
    
    ElMessage.success('消息已撤回')
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '撤回失败')
    }
  }
}

// 删除消息
const handleDelete = async (messageId: number) => {
  try {
    await ElMessageBox.confirm('确定要删除这条消息吗？删除后无法恢复。', '删除消息', {
      confirmButtonText: '确定删除',
      cancelButtonText: '取消',
      type: 'warning',
      confirmButtonClass: 'el-button--danger'
    })
    
    await deleteMessage(messageId)
    
    // 从本地列表中移除消息
    const index = messages.value.findIndex(m => m.id === messageId)
    if (index !== -1) {
      messages.value.splice(index, 1)
    }
    
    ElMessage.success('消息已删除')
    emit('messageSent') // 触发刷新会话列表
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
    }
  }
}

// 滚动到底部
const scrollToBottom = () => {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

// 文件库功能移至独立组件 ChatFilesDialog

 

// 监听会话变化
watch(() => props.conversationId, async (newId) => {
  if (newId) {
    await loadConversation()
    await loadMessages()
    await markCurrentConversationRead()
    await refreshFriendStatus()
  }
}, { immediate: true })

onMounted(() => {
  getCurrentUser()
  initWebSocket()
})

onUnmounted(() => {
  // 关闭 WebSocket 连接
  if (chatWs.value) {
    chatWs.value.close()
  }
  
  // 清理定时器
  if (typingTimeout.value) {
    clearTimeout(typingTimeout.value)
  }
  if (inputTimer) {
    clearTimeout(inputTimer)
  }
})
</script>

<style scoped>
.chat-window { display: flex; flex-direction: column; height: 100%; background: #ffffff; }
.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 12px 16px 16px;
  background: #ffffff;
  scroll-behavior: smooth;
  min-height: 0;
  overscroll-behavior: contain;
  touch-action: pan-y;
  -webkit-overflow-scrolling: touch;
}
.loading-wrapper { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; gap: 12px; }
.loading-icon { font-size: 32px; color: #667eea; }
.loading-text { font-size: 14px; color: #909399; }
.empty-messages { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; gap: 16px; }
.empty-messages p { font-size: 14px; color: #909399; margin: 0; }
.messages-container::-webkit-scrollbar {
  width: 6px;
}
.messages-container::-webkit-scrollbar-track {
  background: transparent;
}
.messages-container::-webkit-scrollbar-thumb {
  background: #dcdfe6;
  border-radius: 3px;
}
.messages-container::-webkit-scrollbar-thumb:hover {
  background: #c0c4cc;
}
</style>
