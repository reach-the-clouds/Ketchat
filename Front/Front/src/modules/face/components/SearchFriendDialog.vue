<template>
  <el-dialog
    v-model="visible"
    title="照片找朋友"
    width="640px"
    :close-on-click-modal="false"
    destroy-on-close
    :append-to-body="true"
  >
    <div class="dialog-content">
      <div class="config-row">
        <span class="label">识别阈值</span>
        <el-slider v-model="threshold" :min="0.3" :max="0.9" :step="0.01" :format-tooltip="formatTooltip" style="flex:1" />
        <el-tag type="info" style="margin-left: 8px">{{ threshold.toFixed(2) }}</el-tag>
      </div>

      <div class="upload-area">
        <el-upload
          drag
          :auto-upload="false"
          :limit="1"
          :on-change="handleUploadChange"
          :on-remove="handleRemove"
          accept="image/jpeg,image/png,image/jpg"
        >
          <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
          <div class="el-upload__text">拖拽图片到此或 <em>点击上传</em></div>
          <template #tip>
            <div class="el-upload__tip">仅支持 JPG/PNG，大小 ≤ 5MB</div>
          </template>
        </el-upload>
      </div>

      <div v-if="previewUrl" class="preview">
        <img :src="previewUrl" alt="预览" />
      </div>

      <div class="actions">
        <el-button type="primary" :loading="searching" :disabled="!file" @click="confirmSearch">开始识别</el-button>
        <el-button :disabled="searching" @click="reset">重置</el-button>
      </div>

      <el-divider />

      <div v-if="searched" class="result-section">
        <template v-if="result?.matched">
          <el-result icon="success" title="识别成功" :sub-title="`相似度：${(result.similarity * 100).toFixed(1)}%，距离：${result.distance?.toFixed(4)}`">
            <template #extra>
              <div class="user-card">
                <el-avatar :size="80" :src="result.avatar_url" />
                <div class="info">
                  <div class="username">{{ result.username }}</div>
                  <div class="nickname" v-if="result.nickname">{{ result.nickname }}</div>
                  <div class="email" v-if="result.email">{{ result.email }}</div>
                </div>
              </div>
            </template>
          </el-result>
        </template>
        <template v-else>
          <el-result icon="warning" title="未找到匹配的人脸" :sub-title="result?.message || '请尝试更清晰的正面照片或调低阈值'" />
        </template>
      </div>
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { verifyFace } from '@/api/face'

const props = defineProps<{ 
  modelValue: boolean,
  defaultThreshold?: number
}>()
const emit = defineEmits<{
  (e: 'update:modelValue', v: boolean): void
  (e: 'searched', result: any): void
}>()

const visible = computed({
  get: () => props.modelValue,
  set: (v: boolean) => emit('update:modelValue', v)
})

const threshold = ref(props.defaultThreshold ?? 0.6)
const file = ref<File | null>(null)
const previewUrl = ref<string | null>(null)
const searching = ref(false)
const searched = ref(false)
const result = ref<any | null>(null)

const formatTooltip = (val: number) => `${val.toFixed(2)}`

const handleUploadChange = async (_file: any) => {
  const raw: File | undefined = _file.raw
  if (!raw) return
  if (!validateImageFile(raw)) return
  try {
    const compressed = await compressImageFile(raw)
    file.value = compressed
  } catch (e) {
    file.value = raw
  }
  previewUrl.value = URL.createObjectURL(file.value!)
}

const handleRemove = () => {
  reset()
}

const confirmSearch = async () => {
  try {
    await ElMessageBox.confirm(
      '将上传照片进行识别，确定继续？',
      '确认操作',
      { confirmButtonText: '开始', cancelButtonText: '取消', type: 'warning' }
    )
    await doSearch()
  } catch (err) {
    // 用户取消
  }
}

const doSearch = async () => {
  if (!file.value) { ElMessage.warning('请先上传图片'); return }
  searching.value = true
  searched.value = false
  result.value = null
  try {
    const form = new FormData()
    form.append('face_image', file.value)
    form.append('threshold', String(threshold.value))
    const res = await verifyFace(form)
    result.value = res
    searched.value = true
    if (res.matched) {
      ElMessage.success(res.message || '识别成功')
    } else {
      ElMessage.info(res.message || '未匹配到用户')
    }
    emit('searched', res)
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.error || '识别失败，请稍后重试')
  } finally {
    searching.value = false
  }
}

const reset = () => {
  file.value = null
  previewUrl.value = null
  searched.value = false
  result.value = null
}

const validateImageFile = (file: File): boolean => {
  const allowed = ['image/jpeg', 'image/png', 'image/jpg']
  if (!allowed.includes(file.type)) {
    ElMessage.error('仅支持 JPG/PNG 图片')
    return false
  }
  if (file.size > 5 * 1024 * 1024) {
    ElMessage.error('图片大小不能超过 5MB')
    return false
  }
  return true
}

const compressImageFile = (file: File, maxDim = 1280, quality = 0.85): Promise<File> => {
  return new Promise((resolve, reject) => {
    try {
      const img = new Image()
      img.onload = () => {
        const { width, height } = img
        const ratio = Math.min(1, maxDim / Math.max(width, height))
        const targetW = Math.round(width * ratio)
        const targetH = Math.round(height * ratio)
        const canvas = document.createElement('canvas')
        canvas.width = targetW
        canvas.height = targetH
        const ctx = canvas.getContext('2d')
        if (!ctx) { resolve(file); return }
        ctx.drawImage(img, 0, 0, targetW, targetH)
        canvas.toBlob((blob) => {
          if (!blob) { resolve(file); return }
          const compressed = new File([blob], file.name.replace(/\.[^.]+$/, '.jpg'), { type: 'image/jpeg' })
          resolve(compressed)
        }, 'image/jpeg', quality)
      }
      img.onerror = () => reject(new Error('图片加载失败'))
      img.src = URL.createObjectURL(file)
    } catch (e) {
      resolve(file)
    }
  })
}
</script>

<style scoped>
.dialog-content { }
.config-row { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.label { width: 80px; color: #606266; }
.upload-area { margin: 12px 0; }
.preview { display: flex; justify-content: center; padding: 10px; }
.preview img { max-width: 100%; max-height: 300px; border-radius: 8px; }
.actions { display: flex; gap: 10px; justify-content: center; }
.result-section { margin-top: 10px; }
.user-card { display: flex; align-items: center; gap: 16px; justify-content: center; }
.user-card .info { display: flex; flex-direction: column; gap: 4px; }
.username { font-weight: 600; font-size: 18px; }
</style>