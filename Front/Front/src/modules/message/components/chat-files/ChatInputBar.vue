<template>
  <div class="chat-input-wrapper">
    <div class="input-toolbar">
      <el-button text circle size="small" title="图片" @click="triggerImageUpload">
        <el-icon><Picture /></el-icon>
      </el-button>
      <el-button text circle size="small" title="文件" @click="triggerFileUpload">
        <el-icon><Folder /></el-icon>
      </el-button>
      <el-button text circle size="small" title="文件库" @click="$emit('openFiles')">
        <el-icon><Document /></el-icon>
      </el-button>
      <input ref="imageInput" type="file" accept="image/*" style="display:none" @change="handleImageSelect" />
      <input ref="fileInput" type="file" style="display:none" @change="handleFileSelect" />
    </div>
    <div class="input-area">
      <el-input
        v-model="messageText"
        type="textarea"
        :rows="3"
        resize="none"
        placeholder="输入消息... (Ctrl+Enter 发送)"
        @keydown.ctrl.enter="handleSendMessage"
        @keyup.enter.exact="handleSendMessage"
        @input="handleInputChange"
        :disabled="sending || sendDisabled"
        class="message-input"
      />
      <div v-if="sendDisabled" class="send-disabled-tip">
        <el-icon><Lock /></el-icon>
        <span>对方未回复，暂不可继续发送</span>
      </div>
    </div>
    <div class="input-actions">
      <div class="input-hint">
        <el-icon><Position /></el-icon>
        <span>Ctrl + Enter 发送</span>
      </div>
      <el-button type="primary" @click="handleSendMessage" :loading="sending" :disabled="sendDisabled || !messageText.trim()" class="send-button">发送</el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Picture, Folder, Position, Document, Lock } from '@element-plus/icons-vue'
import { uploadChatFile, sendMessage, sendTypingStatus, type Message } from '@/api/message'

const props = defineProps<{ conversationId: number; chatWs: WebSocket | null; wsConnected: boolean; sendDisabled?: boolean }>()
const sendDisabled = computed(() => false)
const emit = defineEmits<{ sent: [Message?]; openFiles: [] }>()

const messageText = ref('')
const sending = ref(false)
const imageInput = ref<HTMLInputElement>()
const fileInput = ref<HTMLInputElement>()
const uploading = ref(false)

const handleSendMessage = async () => {
  if (!messageText.value.trim() || sending.value) return
  const content = messageText.value.trim()
  messageText.value = ''
  sending.value = true
  try {
    const newMessage = await sendMessage({ conversation: props.conversationId, content, message_type: 'text' })
    emit('sent', newMessage)
  } catch (error: any) {
    ElMessage.error(error?.message || '发送失败')
    messageText.value = content
  } finally {
    sending.value = false
  }
}

let inputTimer: number | null = null
const handleInputChange = () => {
  if (props.chatWs && props.wsConnected) {
    sendTypingStatus(props.chatWs, props.conversationId, true)
    if (inputTimer) clearTimeout(inputTimer)
    inputTimer = window.setTimeout(() => {
      if (props.chatWs && props.wsConnected) {
        sendTypingStatus(props.chatWs, props.conversationId, false)
      }
    }, 2000)
  }
}

const triggerImageUpload = () => {
  if (uploading.value) {
    ElMessage.warning('正在上传中，请稍候...')
    return
  }
  imageInput.value?.click()
}

const triggerFileUpload = () => {
  if (uploading.value) {
    ElMessage.warning('正在上传中，请稍候...')
    return
  }
  fileInput.value?.click()
}

const handleImageSelect = async (event: Event) => {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (!file.type.startsWith('image/')) {
    ElMessage.error('请选择图片文件')
    return
  }
  if (file.size > 10 * 1024 * 1024) {
    ElMessage.error('图片大小不能超过 10MB')
    return
  }
  await uploadFile(file, 'image')
  input.value = ''
}

const handleFileSelect = async (event: Event) => {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (file.size > 20 * 1024 * 1024) {
    ElMessage.error('文件大小不能超过 20MB')
    return
  }
  await uploadFile(file, 'file')
  input.value = ''
}

const uploadFile = async (file: File, type: 'image' | 'file') => {
  uploading.value = true
  try {
    ElMessage.info({ message: `正在上传${type === 'image' ? '图片' : '文件'}...`, duration: 800 })
    const uploadResult = await uploadChatFile({ conversationId: props.conversationId, file })
    const mediaUrl = uploadResult.url
    const displayName = file.name
    const newMessage = await sendMessage({ conversation: props.conversationId, content: displayName, message_type: type, media_url: mediaUrl })
    emit('sent', newMessage)
    ElMessage.success(`${type === 'image' ? '图片' : '文件'}发送成功`)
  } catch (error: any) {
    ElMessage.error(error?.message || '上传失败')
  } finally {
    uploading.value = false
  }
}
</script>

<style scoped>
.chat-input-wrapper { background: #fff; border-top: 1px solid #e4e7ed; padding: 8px 18px 12px; position: sticky; bottom: 0; z-index: 2; }
.input-toolbar { display: flex; gap: 8px; align-items: center; margin-bottom: 8px; }
.input-area { margin-bottom: 8px; }
.message-input :deep(.el-textarea__inner) { font-size: 14px; }
.send-disabled-tip { margin-top: 6px; display: flex; align-items: center; gap: 6px; color: #f56c6c; font-size: 12px; }
.input-actions { display: flex; justify-content: space-between; align-items: center; }
.input-hint { display: flex; align-items: center; gap: 6px; color: #909399; }
.send-button { min-width: 96px; }
</style>
