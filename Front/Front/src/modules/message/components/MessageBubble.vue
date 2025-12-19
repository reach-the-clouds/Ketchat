<template>
  <div :class="['message-wrapper', { 'message-mine': isMine }]">
    <div class="message-bubble">
      <!-- 对方头像 - 左边 -->
      <el-avatar 
        v-if="!isMine" 
        :size="40" 
        :src="message.sender?.profile?.avatar_url" 
        class="message-avatar"
      >
        {{ (message.sender?.profile?.nickname || message.sender?.username)?.[0] }}
      </el-avatar>
      
      <!-- 消息内容区 -->
      <div class="message-body">
        <!-- 对方昵称 -->
        <div v-if="!isMine" class="message-sender">
          {{ message.sender?.profile?.nickname || message.sender?.username }}
        </div>

        <!-- 自己的消息：点击整条气泡弹出菜单 -->
        <el-dropdown
          v-if="isMine && !message.is_recalled"
          trigger="click"
          @command="handleCommand"
        >
          <div
            :class="['message-box', { 
              'message-box-mine': isMine,
              'message-box-other': !isMine,
              'message-recalled': message.is_recalled 
            }]"
          >
            <!-- 撤回的消息 -->
            <div v-if="message.is_recalled" class="recalled-message">
              <el-icon><CircleClose /></el-icon>
              <span>{{ message.content }}</span>
            </div>
            
            <!-- 正常消息：根据类型渲染 -->
            <div v-else>
              <!-- 图片消息 -->
              <template v-if="message.message_type === 'image' && message.media_url">
                <a :href="resolveUrl(message.media_url)" target="_blank" rel="noopener" class="image-link">
                  <img :src="resolveUrl(message.media_url)" :alt="message.content" class="image-message" />
                </a>
                <div v-if="message.content" class="file-name">{{ message.content }}</div>
              </template>

              <!-- 文件消息 -->
              <template v-else-if="message.message_type === 'file' && message.media_url">
                <a :href="resolveUrl(message.media_url)" target="_blank" rel="noopener" class="file-link">
                  <span class="file-icon">📎</span>
                  <span class="file-name">{{ message.content || '文件' }}</span>
                </a>
              </template>

              <!-- 文本/系统消息 -->
              <div v-else class="message-text">
                {{ message.content }}
              </div>
            </div>
          </div>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item v-if="canRecall" command="recall">
                <el-icon><RefreshLeft /></el-icon>
                撤回消息
              </el-dropdown-item>
              <el-dropdown-item command="delete" divided>
                <el-icon><Delete /></el-icon>
                删除消息
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <!-- 对方消息或已撤回消息：普通气泡，不带菜单 -->
        <div
          v-else
          :class="['message-box', { 
            'message-box-mine': isMine,
            'message-box-other': !isMine,
            'message-recalled': message.is_recalled 
          }]"
        >
          <!-- 撤回的消息 -->
          <div v-if="message.is_recalled" class="recalled-message">
            <el-icon><CircleClose /></el-icon>
            <span>{{ message.content }}</span>
          </div>
          
          <!-- 正常消息：根据类型渲染 -->
          <div v-else>
            <!-- 图片消息 -->
            <template v-if="message.message_type === 'image' && message.media_url">
              <a :href="resolveUrl(message.media_url)" target="_blank" rel="noopener" class="image-link">
                <img :src="resolveUrl(message.media_url)" :alt="message.content" class="image-message" />
              </a>
              <div v-if="message.content" class="file-name">{{ message.content }}</div>
            </template>

            <!-- 文件消息 -->
            <template v-else-if="message.message_type === 'file' && message.media_url">
              <a :href="resolveUrl(message.media_url)" target="_blank" rel="noopener" class="file-link">
                <span class="file-icon">📎</span>
                <span class="file-name">{{ message.content || '文件' }}</span>
              </a>
            </template>

            <!-- 文本/系统消息 -->
            <div v-else class="message-text">
              {{ message.content }}
            </div>
          </div>
        </div>

        <!-- 时间、状态 -->
        <div :class="['message-meta', { 'message-meta-mine': isMine }]">
          <span class="message-time">{{ formatTime(message.created_at) }}</span>
        </div>
      </div>
      
      <!-- 我的头像 - 右边 -->
      <el-avatar 
        v-if="isMine" 
        :size="40" 
        :src="message.sender?.profile?.avatar_url"
        class="message-avatar"
      >
        {{ (message.sender?.profile?.nickname || message.sender?.username)?.[0] }}
      </el-avatar>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { CircleClose, Delete, RefreshLeft } from '@element-plus/icons-vue'
import type { Message } from '@/api/message'

const props = defineProps<{
  message: Message
  isMine: boolean
}>()

const emit = defineEmits<{
  recall: [messageId: number]
  delete: [messageId: number]
}>()

// 检查是否可以撤回：后端已放开时间限制，这里只要是自己的消息且未撤回即可
const canRecall = computed(() => {
  return !props.message.is_recalled
})

const resolveUrl = (url?: string) => {
  if (!url) return ''
  try {
    const token = localStorage.getItem('access_token') || ''
    if (!token) return url
    return url.includes('?') ? `${url}&token=${token}` : `${url}?token=${token}`
  } catch { return url }
}

// 格式化时间
const formatTime = (dateString: string) => {
  const date = new Date(dateString)
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const minutes = Math.floor(diff / 60000)
  
  if (minutes < 1) return '刚刚'
  if (minutes < 60) return `${minutes}分钟前`
  
  return date.toLocaleTimeString('zh-CN', { 
    hour: '2-digit', 
    minute: '2-digit' 
  })
}

// 处理右键菜单命令
const handleCommand = (command: string) => {
  if (command === 'recall') {
    emit('recall', props.message.id)
  } else if (command === 'delete') {
    emit('delete', props.message.id)
  }
}

// 处理右键点击
const handleContextMenu = (e: MouseEvent) => {
  if (props.isMine && !props.message.is_recalled) {
    // 右键菜单会自动显示
  }
}
</script>

<style scoped>
.message-wrapper {
  width: 100%;
  display: flex;
  margin-bottom: 20px;
  position: relative;
}

/* 我的消息靠右 */
.message-wrapper.message-mine {
  justify-content: flex-end;
}

/* 对方消息靠左 */
.message-wrapper:not(.message-mine) {
  justify-content: flex-start;
}

.message-bubble {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  max-width: 60%;
}

.message-avatar {
  flex-shrink: 0;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  font-weight: 600;
}

.message-body {
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex: 1;
  min-width: 0;
}

.message-sender {
  font-size: 12px;
  color: #909399;
  padding: 0 4px;
  margin-bottom: 2px;
}

.message-box {
  padding: 12px 16px;
  border-radius: 18px;
  font-size: 14px;
  line-height: 1.6;
  word-wrap: break-word;
  word-break: break-word;
  position: relative;
  animation: messageSlideIn 0.3s ease-out;
}

@keyframes messageSlideIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 对方的消息气泡 - 灰色 */
.message-box-other {
  background: #f0f2f5;
  color: #303133;
  border-bottom-left-radius: 4px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
}

/* 我的消息气泡 - 紫色渐变 */
.message-box-mine {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-bottom-right-radius: 4px;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
}

/* 撤回的消息 */
.message-box.message-recalled {
  background: #f5f5f5 !important;
  color: #909399 !important;
  font-style: italic;
  box-shadow: none !important;
}

.recalled-message {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
}

.message-text {
  white-space: pre-wrap;
}

.image-link {
  display: inline-block;
  max-width: 260px;
}

.image-message {
  max-width: 260px;
  max-height: 260px;
  border-radius: 8px;
  display: block;
}

.file-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: inherit;
  text-decoration: none;
}

.file-link:hover {
  text-decoration: underline;
}

.file-icon {
  font-size: 16px;
}

.file-name {
  font-size: 13px;
  word-break: break-all;
  margin-top: 4px;
}

.message-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 4px;
  font-size: 11px;
}

.message-meta-mine {
  justify-content: flex-end;
}

.message-time {
  color: #c0c4cc;
}

.message-read {
  color: #67c23a;
  font-size: 11px;
}

/* 悬停效果 */
.message-box:hover {
  filter: brightness(0.95);
  transition: filter 0.2s;
}

/* 响应式 */
@media (max-width: 768px) {
  .message-bubble {
    max-width: 80%;
  }
  
  .message-box {
    padding: 10px 14px;
    font-size: 13px;
  }
}
</style>
