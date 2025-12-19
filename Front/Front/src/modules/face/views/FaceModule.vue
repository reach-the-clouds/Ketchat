<template>
  <div class="face-module">
    <!-- 简洁的功能区 -->
    <div class="face-actions">
      <el-card class="action-card">
        <template #header>
          <div class="card-header">
            <span>人脸验证</span>
            <el-tag v-if="faceData" type="success" size="small">已激活</el-tag>
            <el-tag v-else type="info" size="small">未激活</el-tag>
          </div>
        </template>
        
        <div class="button-group">
          <el-button 
            type="primary" 
            size="large" 
            @click="openActivateDialog"
            :loading="loading"
          >
            {{ faceData ? '更新人脸' : '激活人脸验证' }}
          </el-button>
          
          <el-button 
            type="success" 
            size="large" 
            @click="openSearchDialog"
          >
            照片找朋友
          </el-button>
          
          <el-button 
            v-if="faceData" 
            type="danger" 
            size="large" 
            @click="handleDelete"
          >
            删除人脸
          </el-button>
        </div>
      </el-card>
    </div>

    <!-- 激活/更新人脸弹窗 -->
    <el-dialog v-if="false"
      v-model="activateDialogVisible" 
      :title="faceData ? '更新人脸识别' : '激活人脸识别'" 
      width="600px"
      :close-on-click-modal="false"
      destroy-on-close
      @closed="stopCamera"
      :append-to-body="true"
      :modal="true"
    >
      <div class="dialog-content">
        <div class="camera-area">
          <video 
            ref="videoRef" 
            v-show="cameraActive && !capturedPhoto" 
            autoplay 
            playsinline
            class="video-preview"
          ></video>
          
          <img 
            v-if="capturedPhoto" 
            :src="capturedPhoto || undefined" 
            class="photo-preview"
            alt="人脸照片"
          />
          
          <div v-if="!cameraActive && !capturedPhoto" class="placeholder">
            <el-icon :size="60" color="#909399"><VideoCamera /></el-icon>
            <p>点击下方按钮启动摄像头</p>
          </div>
        </div>

        <!-- 摄像头错误提示与上传备选输入 -->
        <el-alert 
          v-if="cameraError" 
          :title="cameraError" 
          type="warning" 
          show-icon 
          style="margin-bottom: 10px;"
        />
        <input 
          type="file" 
          ref="captureFileInputRef" 
          accept="image/jpeg,image/png,image/jpg" 
          @change="handleCaptureFileChange"
          style="display: none;"
        />

        <div class="controls">
          <el-button 
            v-if="!cameraActive && !capturedPhoto"
            type="primary" 
            @click="startCamera" 
            :loading="cameraLoading"
          >
            启动摄像头
          </el-button>
          <el-button 
            v-if="!cameraActive && !capturedPhoto"
            @click="triggerCaptureFileInput"
          >
            上传照片
          </el-button>
          
          <template v-if="cameraActive && !capturedPhoto">
            <el-button type="success" @click="capturePhoto">拍照</el-button>
            <el-button @click="stopCamera">关闭摄像头</el-button>
          </template>
          
          <template v-if="capturedPhoto">
            <el-alert 
              title="请确认人脸照片" 
              type="info" 
              :closable="false"
              style="margin-bottom: 15px;"
            >
              <p>照片将用于激活人脸识别功能，请确保人脸清晰可见。</p>
            </el-alert>
            <el-button type="primary" size="large" @click="confirmSave" :loading="saving">
              确认激活
            </el-button>
            <el-button size="large" @click="resetCapture" :disabled="saving">
              重新拍照
            </el-button>
          </template>
        </div>
      </div>
    </el-dialog>
    <ActivateFaceDialog
      v-model="activateDialogVisible"
      :hasFace="!!faceData"
      @saved="loadFaceData"
    />

    <!-- 照片找朋友弹窗 -->
    <el-dialog v-if="false"
      v-model="searchDialogVisible" 
      title="照片找朋友" 
      width="500px"
      :close-on-click-modal="false"
      destroy-on-close
      :append-to-body="true"
      :modal="true"
    >
      <div class="dialog-content">
        <div class="upload-area" @click="triggerFileInput">
          <input 
            type="file" 
            ref="fileInputRef" 
            accept="image/jpeg,image/png,image/jpg" 
            @change="handleFileChange"
            style="display: none;"
          />
          
          <img 
            v-if="searchImageUrl" 
            :src="searchImageUrl || undefined" 
            class="preview-image"
            alt="上传的照片"
          />
          
          <div v-else class="upload-placeholder">
            <el-icon :size="50" color="#409eff"><Upload /></el-icon>
            <p>点击上传照片</p>
            <p class="hint">支持 JPG、PNG 格式，最大 5MB</p>
          </div>
        </div>

        <!-- 阈值滑条 -->
        <div style="margin-top: 12px;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
            <span>匹配阈值（越低越严格）</span>
            <el-tag size="small">{{ searchThreshold.toFixed(2) }}</el-tag>
          </div>
          <el-slider 
            v-model="searchThreshold" 
            :min="0.3" 
            :max="0.9" 
            :step="0.01" 
            show-input 
            :show-input-controls="false"
          />
        </div>

        <el-button 
          type="primary" 
          :loading="searching" 
          :disabled="!searchFile"
          @click="handleSearch"
          style="width: 100%; margin-top: 20px;"
          size="large"
        >
          {{ searching ? '识别中...' : '开始查找' }}
        </el-button>

        <!-- 查找结果 -->
        <div v-if="searchResult" class="result-section">
          <el-divider>查找结果</el-divider>
          
          <el-result 
            v-if="searchResult.matched" 
            icon="success" 
            title="找到匹配用户"
          >
            <template #extra>
              <div class="user-card">
                <el-avatar :size="80" :src="searchResult.avatar_url">
                  {{ searchResult.username?.charAt(0).toUpperCase() }}
                </el-avatar>
                <div class="user-info-detail">
                  <div class="info-row">
                    <span class="label">用户名:</span>
                    <span class="value">{{ searchResult.username }}</span>
                  </div>
                  <div class="info-row" v-if="searchResult.nickname">
                    <span class="label">昵称:</span>
                    <span class="value">{{ searchResult.nickname }}</span>
                  </div>
                  <div class="info-row" v-if="searchResult.email">
                    <span class="label">邮箱:</span>
                    <span class="value">{{ searchResult.email }}</span>
                  </div>
                  <div class="info-row" v-if="searchResult.bio">
                    <span class="label">简介:</span>
                    <span class="value">{{ searchResult.bio }}</span>
                  </div>
                  <div class="info-row">
                    <span class="label">匹配度:</span>
                    <el-tag type="success" size="small">
                      {{ (searchResult.similarity * 100).toFixed(1) }}%
                    </el-tag>
                  </div>
                </div>
                <div class="user-actions">
                  <el-button type="primary" size="small">
                    查看资料
                  </el-button>
                  <el-button type="success" size="small">
                    添加好友
                  </el-button>
                </div>
              </div>
            </template>
          </el-result>
          
          <el-result 
            v-else
            title="未找到匹配用户"
            sub-title="请尝试上传更清晰的照片"
          />
        </div>
      </div>
    </el-dialog>
    <SearchFriendDialog
      v-model="searchDialogVisible"
      :defaultThreshold="0.6"
      @searched="handleSearched"
    />

  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { VideoCamera, Upload } from '@element-plus/icons-vue'
import { getMyFaces, registerFace, deleteFace, verifyFace, livenessCheck, suggestTagsForImage } from '@/api/face'
import ActivateFaceDialog from '@/modules/face/components/ActivateFaceDialog.vue'
import SearchFriendDialog from '@/modules/face/components/SearchFriendDialog.vue'

// 人脸数据
const loading = ref(false)
const faceData = ref<any>(null)

// 激活/更新弹窗
const activateDialogVisible = ref(false)
const videoRef = ref<HTMLVideoElement | null>(null)
let mediaStream: MediaStream | null = null
const cameraActive = ref(false)
const cameraLoading = ref(false)
const capturedPhoto = ref<string | null>(null)
const saving = ref(false)
const cameraError = ref<string | null>(null)
const captureFileInputRef = ref<HTMLInputElement | null>(null)

// 照片找朋友弹窗
const searchDialogVisible = ref(false)
const fileInputRef = ref<HTMLInputElement | null>(null)
const searchFile = ref<File | null>(null)
const searchImageUrl = ref<string | null>(null)
const searching = ref(false)
const searchResult = ref<any>(null)
const searchThreshold = ref(0.6)

// 新组件回调：识别结果
const handleSearched = (res: any) => {
  // 可在此处记录或进一步处理结果
}

// 加载人脸数据
const loadFaceData = async () => {
  loading.value = true
  try {
    const response = await getMyFaces()
    // DRF 可能返回数组或分页格式 {results: [...]}
    const faceList = Array.isArray(response) ? response : (response.results || [])
    faceData.value = faceList[0] || null
  } catch (error: any) {
    console.error('加载失败', error)
  } finally {
    loading.value = false
  }
}

// 打开激活弹窗
const openActivateDialog = () => {
  activateDialogVisible.value = true
  capturedPhoto.value = null
}

// 启动摄像头
const startCamera = async () => {
  cameraLoading.value = true
  
  try {
    // 检查浏览器是否支持 mediaDevices API
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      throw new Error('浏览器不支持摄像头访问（需要 HTTPS 或 localhost）')
    }
    
    mediaStream = await navigator.mediaDevices.getUserMedia({
      video: { width: 1280, height: 720, facingMode: 'user' }
    })
    if (videoRef.value) {
      videoRef.value.srcObject = mediaStream
      cameraActive.value = true
      cameraError.value = null
    }
  } catch (error: any) {
    console.error('Camera access error:', error)
    
    // 根据错误类型给出准确提示
    if (error.message && error.message.includes('浏览器不支持')) {
      cameraError.value = ' 浏览器安全限制：当前访问方式不支持摄像头\n\n解决方法：\n1. 使用 HTTPS 访问（推荐）\n2. 使用 http://localhost 或 http://127.0.0.1 访问\n3. 使用"上传照片"功能'
      ElMessage.error({
        message: '浏览器不支持摄像头访问（需要 HTTPS 或 localhost）',
        duration: 5000
      })
    } else if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
      cameraError.value = '摄像头权限被拒绝，请点击浏览器地址栏的摄像头图标允许访问'
      ElMessage.error('请允许访问摄像头权限')
    } else if (error.name === 'NotFoundError' || error.name === 'DevicesNotFoundError') {
      cameraError.value = '未检测到摄像头设备，请使用"上传照片"功能'
      ElMessage.error('未检测到摄像头')
    } else if (error.name === 'NotReadableError' || error.name === 'TrackStartError') {
      cameraError.value = '摄像头正在被其他应用使用，请关闭其他应用或使用"上传照片"'
      ElMessage.error('摄像头被占用')
    } else if (error.name === 'SecurityError') {
      cameraError.value = '安全限制：请使用 HTTPS 访问或使用"上传照片"功能'
      ElMessage.error('请使用HTTPS访问')
    } else {
      cameraError.value = '无法访问摄像头，请使用"上传照片"功能'
      ElMessage.error('摄像头访问失败')
    }
  } finally {
    cameraLoading.value = false
  }
}

// 停止摄像头
const stopCamera = () => {
  if (mediaStream) {
    mediaStream.getTracks().forEach(track => track.stop())
    mediaStream = null
  }
  if (videoRef.value) {
    videoRef.value.srcObject = null
  }
  cameraActive.value = false
  capturedPhoto.value = null
}

// 拍照
const capturePhoto = () => {
  if (!videoRef.value) return
  
  const canvas = document.createElement('canvas')
  canvas.width = videoRef.value.videoWidth
  canvas.height = videoRef.value.videoHeight
  const ctx = canvas.getContext('2d')
  
  if (ctx) {
    ctx.translate(canvas.width, 0)
    ctx.scale(-1, 1)
    ctx.drawImage(videoRef.value, 0, 0)
    capturedPhoto.value = canvas.toDataURL('image/jpeg', 0.8)
    stopCamera()
  }
}

// 重新拍照
const resetCapture = () => {
  capturedPhoto.value = null
  startCamera()
}

// 确认保存人脸
const confirmSave = async () => {
  try {
    await ElMessageBox.confirm(
      faceData.value 
        ? '确定要更新您的人脸识别信息吗？更新后将使用新的人脸数据进行识别。' 
        : '确定要激活人脸识别吗？激活后该人脸将与您的账户绑定。',
      '确认操作',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await handleSave()
  } catch (error) {
    if (error !== 'cancel') {
      console.error(error)
    }
  }
}

// 保存人脸
const handleSave = async () => {
  if (!capturedPhoto.value) return
  
  saving.value = true
  try {
    const file = dataURLtoFile(capturedPhoto.value, 'face_capture.jpg')
    const liveForm = new FormData()
    liveForm.append('face_image', file)
    liveForm.append('threshold', String(0.4))
    const live = await livenessCheck(liveForm)
    const ok = !!live?.ok
    const result = live?.result || {}
    if (!ok) {
      const tips: string[] = []
      const blinks = Number(result?.blinks || 0)
      const mouthOpen = !!result?.mouth_open
      const hasMotion = !!result?.has_motion
      const score = Number(result?.liveness_score || 0)
      if (blinks < 1) tips.push('请眨眼')
      if (!mouthOpen) tips.push('可以试着张嘴或做轻微表情')
      if (!hasMotion) tips.push('轻微移动头部对齐镜头')
      tips.push('保持正面、光线充足')
      ElMessage.error(`未通过活体验证（分数 ${score.toFixed(2)}），${tips.join('，')}`)
      return
    }
    const formData = new FormData()
    formData.append('face_image', file)
    
    const response = await registerFace(formData)
    ElMessage.success(response.message)
    activateDialogVisible.value = false
    loadFaceData()
  } catch (error: any) {
    ElMessage.error(error.response?.data?.error || '保存失败')
  } finally {
    saving.value = false
  }
}

// Base64转File
const dataURLtoFile = (dataurl: string, filename: string): File => {
  const arr = dataurl.split(',')
  const mimeMatch = arr[0]?.match(/:(.*?);/)
  const mime = mimeMatch ? mimeMatch[1] : 'image/jpeg'
  const bstr = atob(arr[1] || '')
  let n = bstr.length
  const u8arr = new Uint8Array(n)
  while (n--) {
    u8arr[n] = bstr.charCodeAt(n)
  }
  return new File([u8arr], filename, { type: mime })
}

// 删除人脸
const handleDelete = async () => {
  try {
    await ElMessageBox.confirm('确定要删除人脸数据吗？', '确认删除', {
      type: 'warning'
    })
    
    if (faceData.value?.id) {
      await deleteFace(faceData.value.id)
      ElMessage.success('删除成功')
      loadFaceData()
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// 打开查找弹窗
const openSearchDialog = () => {
  searchDialogVisible.value = true
  searchFile.value = null
  searchImageUrl.value = null
  searchResult.value = null
  searchThreshold.value = 0.6
}

// 触发文件选择
const triggerFileInput = () => {
  fileInputRef.value?.click()
}

// 处理文件选择
const handleFileChange = (event: Event) => {
  const input = event.target as HTMLInputElement
  if (input.files && input.files[0]) {
    const file = input.files[0]
    if (!validateImageFile(file)) return
    // 压缩图片以提升上传与识别速度
    compressImageFile(file, 1280, 0.8).then((compressed) => {
      searchFile.value = compressed
      searchImageUrl.value = URL.createObjectURL(compressed)
    }).catch(() => {
      // 压缩失败则使用原图
      searchFile.value = file
      searchImageUrl.value = URL.createObjectURL(file)
    })
    searchResult.value = null
  }
}

// 查找朋友
const handleSearch = async () => {
  if (!searchFile.value) return
  searching.value = true
  searchResult.value = null
  try {
    let threshold = searchThreshold.value
    let suggestions = await suggestTagsForImage(searchFile.value, threshold)
    if ((!suggestions?.suggestions || suggestions.suggestions.length === 0) && threshold < 0.85) {
      threshold = Math.min(0.85, threshold + 0.1)
      suggestions = await suggestTagsForImage(searchFile.value, threshold)
    }
    const list: Array<{ user_id: number; username: string; nickname?: string | null; avatar_url?: string | null; distance: number; similarity: number }> = suggestions?.suggestions || []
    if (list.length > 0) {
      const best = list[0]!
      searchResult.value = {
        matched: true,
        username: best.username,
        nickname: best.nickname,
        avatar_url: best.avatar_url,
        similarity: best.similarity
      }
      ElMessage.success('找到匹配好友！')
    } else {
      searchResult.value = { matched: false }
      ElMessage.warning('未找到匹配好友')
    }
  } catch (error: any) {
    ElMessage.error(error.response?.data?.error || error.message || '查找失败')
  } finally {
    searching.value = false
  }
}

// 触发激活弹窗内的文件选择
const triggerCaptureFileInput = () => {
  captureFileInputRef.value?.click()
}

// 处理激活弹窗上传文件
const handleCaptureFileChange = async (event: Event) => {
  const input = event.target as HTMLInputElement
  if (input.files && input.files[0]) {
    const file = input.files[0]
    if (!validateImageFile(file)) return
    try {
      const compressed = await compressImageFile(file, 1280, 0.85)
      const dataUrl = await fileToDataURL(compressed)
      capturedPhoto.value = dataUrl
    } catch (e) {
      const dataUrl = await fileToDataURL(file)
      capturedPhoto.value = dataUrl
    }
  }
}

// 校验图片类型与大小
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

// 客户端压缩图片为JPEG
const compressImageFile = (file: File, maxDim = 1280, quality = 0.8): Promise<File> => {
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
        if (!ctx) {
          resolve(file)
          return
        }
        ctx.drawImage(img, 0, 0, targetW, targetH)
        canvas.toBlob((blob) => {
          if (!blob) {
            resolve(file)
            return
          }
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

// File 转 Base64 DataURL
const fileToDataURL = (file: File): Promise<string> => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result))
    reader.onerror = reject
    reader.readAsDataURL(file)
  })
}

onMounted(() => {
  loadFaceData()
})

onBeforeUnmount(() => {
  stopCamera()
})
</script>

<style scoped lang="scss">
.face-module {
  max-width: 800px;
  margin: 0 auto;
}

.face-actions {
  .action-card {
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 18px;
      font-weight: 600;
    }
    
    .button-group {
      display: flex;
      flex-wrap: wrap;
      gap: 15px;
      justify-content: center;
      padding: 20px 0;
    }
  }
}

.dialog-content {
  .camera-area {
    width: 100%;
    height: 360px;
    background: #000;
    border-radius: 8px;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 20px;
    
    .video-preview {
      width: 100%;
      height: 100%;
      object-fit: cover;
      transform: scaleX(-1);
    }
    
    .photo-preview {
      width: 100%;
      height: 100%;
      object-fit: contain;
    }
    
    .placeholder {
      text-align: center;
      color: #fff;
      
      p {
        margin-top: 10px;
        font-size: 14px;
      }
    }
  }
  
  .controls {
    display: flex;
    gap: 10px;
    justify-content: center;
    flex-wrap: wrap;
  }
  
  .upload-area {
    width: 100%;
    height: 280px;
    border: 2px dashed #dcdfe6;
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.3s;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
    
    &:hover {
      border-color: #409eff;
    }
    
    .preview-image {
      width: 100%;
      height: 100%;
      object-fit: contain;
    }
    
    .upload-placeholder {
      text-align: center;
      
      p {
        margin-top: 10px;
        font-size: 14px;
        color: #606266;
        
        &.hint {
          font-size: 12px;
          color: #909399;
        }
      }
    }
  }
  
  .result-section {
    margin-top: 20px;
    
    .user-card {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 20px;
      padding: 30px;
      background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
      border-radius: 12px;
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
      
      .user-info-detail {
        width: 100%;
        background: white;
        padding: 20px;
        border-radius: 8px;
        
        .info-row {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 10px 0;
          border-bottom: 1px solid #f0f0f0;
          
          &:last-child {
            border-bottom: none;
          }
          
          .label {
            font-weight: 600;
            color: #606266;
            font-size: 14px;
          }
          
          .value {
            color: #303133;
            font-size: 14px;
            text-align: right;
            flex: 1;
            margin-left: 10px;
          }
        }
      }
      
      .user-actions {
        display: flex;
        gap: 10px;
        width: 100%;
        justify-content: center;
      }
    }
  }
}
</style>
