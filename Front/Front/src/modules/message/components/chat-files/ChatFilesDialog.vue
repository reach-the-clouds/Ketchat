<template>
  <el-dialog v-model="localVisible" title="本会话文件" width="520px" @close="handleClose">
    <div v-loading="loading" style="max-height: 420px; overflow-y: auto;">
      <div v-if="list.length === 0" style="color:#909399">暂无文件</div>
      <div v-else>
        <div v-for="item in list" :key="item.id" style="display:flex;align-items:center;justify-content:space-between;padding:8px 0;border-bottom:1px solid #f0f2f5;">
          <div style="display:flex;flex-direction:column;gap:4px;max-width:70%">
            <span style="font-size:14px;color:#303133;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{{ item.filename }}</span>
            <span style="font-size:12px;color:#909399">{{ formatFileMeta(item) }}</span>
          </div>
          <div style="display:flex;gap:8px">
            <el-button size="small" @click="previewFile(item)">预览</el-button>
            <el-button size="small" type="primary" @click="downloadFile(item)">下载</el-button>
          </div>
        </div>
      </div>
    </div>
    <template #footer>
      <el-button @click="localVisible=false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { getConversationFiles } from '@/api/message'

const props = defineProps<{
  visible: boolean
  conversationId: number
}>()

const emit = defineEmits<{
  'update:visible': [boolean]
}>()

const localVisible = ref<boolean>(props.visible)
watch(() => props.visible, (v) => { localVisible.value = v })
watch(localVisible, (v) => emit('update:visible', v))

const list = ref<any[]>([])
const loading = ref(false)

watch(localVisible, async (v) => {
  if (v) {
    loading.value = true
    try {
      list.value = await getConversationFiles(props.conversationId)
    } catch {
      list.value = []
    } finally {
      loading.value = false
    }
  }
})

const formatFileMeta = (item: any) => {
  const size = item.size || 0
  const kb = Math.ceil(size / 1024)
  const mime = item.mime_type || 'application/octet-stream'
  return `${mime} · ${kb}KB`
}

const previewFile = async (item: any) => {
  const token = localStorage.getItem('access_token')
  const res = await fetch(`/api/chat/file/${item.id}/`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {}
  })
  if (!res.ok) {
    ElMessage.error('预览失败')
    return
  }
  const blob = await res.blob()
  const objectUrl = URL.createObjectURL(blob)
  window.open(objectUrl, '_blank')
  setTimeout(() => URL.revokeObjectURL(objectUrl), 60 * 1000)
}

const downloadFile = async (item: any) => {
  try {
    const token = localStorage.getItem('access_token')
    const res = await fetch(`/api/chat/file/${item.id}/`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {}
    })
    if (!res.ok) throw new Error('下载失败')
    const blob = await res.blob()
    const objectUrl = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = objectUrl
    a.download = item.filename || `file_${item.id}`
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(objectUrl)
  } catch (e: any) {
    ElMessage.error(e?.message || '下载失败')
  }
}

const handleClose = () => {
  localVisible.value = false
}
</script>

<style scoped>
</style>

