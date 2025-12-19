<template>
  <div class="messages-view">
    <div class="messages-container" :class="{ 'sidebar-collapsed': sidebarCollapsed }">
      <!-- 左侧：会话列表 -->
      <div class="conversations-panel" v-show="!sidebarCollapsed">
        <div class="panel-header">
          <h3>消息</h3>
          <el-button type="primary" size="small" @click="showNewChat">
            <el-icon><Plus /></el-icon>
            新建会话
          </el-button>
        </div>
        <ConversationList 
          :conversations="conversations"
          :activeConversationId="activeConversationId"
          @select="handleSelectConversation"
          @refresh="loadConversations"
          @conversationDeleted="handleConversationDeleted"
        />
      </div>

      <!-- 右侧：聊天窗口 -->
      <div class="chat-panel">
        <ChatWindow 
          v-if="activeConversationId"
          :conversationId="activeConversationId"
          @close="handleCloseChat"
          @messageSent="handleMessageSent"
        />
        <div v-else class="empty-chat">
          <el-empty description="选择一个会话开始聊天" />
        </div>
      </div>
    </div>

    <el-button
      class="sidebar-toggle-btn"
      circle
      size="small"
      @click="sidebarCollapsed = !sidebarCollapsed"
    >
      <el-icon v-if="!sidebarCollapsed"><DArrowLeft /></el-icon>
      <el-icon v-else><DArrowRight /></el-icon>
    </el-button>

    <!-- 新建会话对话框 -->
    <el-dialog
      v-model="newChatDialogVisible"
      title="新建会话"
      width="500px"
    >
      <div class="new-chat-content">
        <p>选择好友：</p>
        <el-select 
          v-model="selectedFriendIds" 
          placeholder="选择一个或多个好友"
          filterable
          multiple
          style="width: 100%"
        >
          <el-option
            v-for="friend in friends"
            :key="friend.id"
            :label="friend.profile?.nickname || friend.username"
            :value="friend.id"
          >
            <div class="friend-option">
              <el-avatar :size="32" :src="friend.profile?.avatar_url" />
              <span>{{ friend.profile?.nickname || friend.username }}</span>
            </div>
          </el-option>
        </el-select>

        <p style="margin-top: 16px;">会话类型：</p>
        <el-radio-group v-model="newChatType">
          <el-radio label="normal">普通通话</el-radio>
          <el-radio label="private">私密通话</el-radio>
        </el-radio-group>
      </div>
      <template #footer>
        <el-button @click="newChatDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="createNewChat" :loading="creating">
          开始聊天
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import { Plus, DArrowLeft, DArrowRight } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import ConversationList from '../components/ConversationList.vue'
import ChatWindow from '../components/ChatWindow.vue'
import { getConversations, createConversation, type Conversation } from '@/api/message'
import { getFriendsList } from '@/api/social'

const props = defineProps<{
  initialConversationId?: number | null
}>()

const conversations = ref<Conversation[]>([])
const activeConversationId = ref<number | null>(null)
const sidebarCollapsed = ref(false)
const newChatDialogVisible = ref(false)
const selectedFriendIds = ref<number[]>([])
const newChatType = ref<'normal' | 'private'>('normal')
const friends = ref<any[]>([])
const creating = ref(false)

// 加载会话列表
const loadConversations = async () => {
  try {
    const data = await getConversations()
    conversations.value = data
  } catch (error: any) {
    ElMessage.error(error.message || '加载会话列表失败')
  }
}

// 加载好友列表
const loadFriends = async () => {
  try {
    const friendships = await getFriendsList()
    const currentUser = JSON.parse(localStorage.getItem('user') || '{}')
    
    // 提取好友用户对象
    friends.value = friendships
      .filter((f: any) => f.status === 'accepted')
      .map((f: any) => {
        // 安全检查：确保user和friend都存在
        if (!f.user || !f.friend || !currentUser.id) {
          return null
        }
        return f.user.id === currentUser.id ? f.friend : f.user
      })
      .filter((f: any) => f !== null) // 过滤掉null值
  } catch (error: any) {
    console.error('加载好友列表失败:', error)
  }
}

// 选择会话
const handleSelectConversation = (conversationId: number) => {
  activeConversationId.value = conversationId
}

// 显示新建会话对话框
const showNewChat = () => {
  newChatDialogVisible.value = true
  if (friends.value.length === 0) {
    loadFriends()
  }
}

// 创建新会话
const createNewChat = async () => {
  if (selectedFriendIds.value.length === 0) {
    ElMessage.warning('请至少选择一个好友')
    return
  }

  creating.value = true
  try {
    // 传递参与者ID数组和会话类型（后端会自动添加当前用户）
    const conversation = await createConversation({
      participantIds: selectedFriendIds.value,
      conversationType: newChatType.value
    })
    activeConversationId.value = conversation.id
    newChatDialogVisible.value = false
    selectedFriendIds.value = []
    newChatType.value = 'normal'
    await loadConversations()
    ElMessage.success('会话创建成功')
  } catch (error: any) {
    ElMessage.error(error.message || '创建会话失败')
  } finally {
    creating.value = false
  }
}

// 关闭聊天
const handleCloseChat = () => {
  activeConversationId.value = null
}

// 消息发送后刷新会话列表
const handleMessageSent = () => {
  loadConversations()
}

// 处理会话删除
const handleConversationDeleted = (conversationId: number) => {
  // 如果删除的是当前打开的会话，关闭聊天窗口
  if (activeConversationId.value === conversationId) {
    activeConversationId.value = null
  }
}

// 监听 initialConversationId 变化
watch(() => props.initialConversationId, (newId) => {
  if (newId) {
    activeConversationId.value = newId
    // 确保会话列表已加载
    if (conversations.value.length === 0) {
      loadConversations()
    }
  }
}, { immediate: true })

onMounted(() => {
  loadConversations()
  const onRefresh = () => { loadConversations() }
  window.addEventListener('conversations-refresh', onRefresh as any)
  onBeforeUnmount(() => {
    window.removeEventListener('conversations-refresh', onRefresh as any)
  })
})
</script>

<style scoped>
.messages-view {
  min-height: calc(100vh - 140px);
  background: #ffffff;
  padding: 0;
  box-sizing: border-box;
  position: relative;
}

.messages-container {
  display: grid;
  grid-template-columns: 320px 1fr;
  height: calc(100vh - 140px);
  background: #ffffff;
  overflow: visible;
}

.messages-container.sidebar-collapsed {
  grid-template-columns: 1fr;
}

.conversations-panel {
  background: white;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
  height: 100%;
}

.panel-header {
  padding: 14px 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.panel-header h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: white;
}

.panel-header :deep(.el-button) {
  color: white;
  border-color: rgba(255, 255, 255, 0.3);
  background: rgba(255, 255, 255, 0.1);
}

.panel-header :deep(.el-button:hover) {
  background: rgba(255, 255, 255, 0.2);
  border-color: rgba(255, 255, 255, 0.5);
}

.chat-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  background: #f8f9fa;
}

.empty-chat {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(to bottom, #f8f9fa 0%, #ffffff 100%);
}

.new-chat-content {
  padding: 20px 0;
}

.new-chat-content p {
  margin: 0 0 12px 0;
  color: #606266;
  font-size: 14px;
  font-weight: 500;
}

.friend-option {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px;
}

.friend-option span {
  font-size: 14px;
  color: #303133;
}

.sidebar-toggle-btn {
  position: absolute;
  top: 12px;
  left: 12px;
  z-index: 10;
  background-color: #ffffff;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.12);
}

/* 对话框样式优化 */
:deep(.el-dialog__header) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px 24px;
}

:deep(.el-dialog__title) {
  color: white;
  font-weight: 600;
}

:deep(.el-dialog__close) {
  color: white;
}

:deep(.el-dialog__body) {
  padding: 24px;
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .messages-container {
    grid-template-columns: 280px 1fr;
  }
}

@media (max-width: 768px) {
  .messages-view {
    padding: 0;
    min-height: calc(100vh - 120px);
  }
  
  .messages-container {
    border-radius: 0;
    grid-template-columns: 1fr;
    height: auto;
    max-width: 100%;
    box-shadow: none;
  }

  .sidebar-toggle-btn {
    display: none;
  }

  .conversations-panel {
    border-right: none;
    border-bottom: 1px solid #e4e7ed;
    max-height: 260px;
    overflow-y: auto;
  }

  .chat-panel {
    min-height: 300px;
  }
}
</style>
