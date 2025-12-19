<template>
  <el-dialog 
    v-model="visible" 
    :title="hasFace ? '更新人脸' : '激活人脸'" 
    width="520px"
    :close-on-click-modal="false"
    destroy-on-close
    :append-to-body="true"
    :modal="true"
    @closed="stopCamera"
    class="face-dialog"
  >
    <div class="face-dialog-content">
      <!-- 摄像头预览区域 -->
      <div class="video-container">
        <video 
          ref="videoRef" 
          autoplay 
          playsinline
          muted
          class="video-stream"
        ></video>
        <canvas ref="overlayRef" class="overlay-canvas"></canvas>

        <!-- 状态层 -->
        <!-- 启动中 -->
        <div v-if="isConnecting" class="status-overlay loading">
          <div class="spinner"></div>
          <p class="status-text">启动摄像头中...</p>
        </div>

        <!-- 检测中 -->
        <div v-if="isDetecting && !faceDetected && !isCapturingBlink" class="status-overlay detecting">
          <div class="pulse-ring"></div>
          <p class="status-text">检测人脸中</p>
        </div>

        <!-- 人脸已检测 -->
        <div v-if="faceDetected && !isCapturingBlink && !isVerifying" class="status-overlay success">
          <div class="checkmark">✓</div>
          <p class="status-text">检测到人脸</p>
          <p class="status-subtext">准备采集数据...</p>
        </div>
        
        <!-- 采集中 -->
        <div v-if="isCapturingBlink" class="status-overlay capturing">
          <div class="blink-counter">
            <div class="counter-circle">
              <span class="counter-number">{{ blinkFrameCount }}</span>
              <span class="counter-total">/{{ blinkFramesTarget }}</span>
            </div>
          </div>
          <p class="status-text">采集数据中</p>
          <p class="status-subtext">请自然眨眼或微笑</p>
        </div>

        <!-- 验证中 -->
        <div v-if="isVerifying" class="status-overlay verifying">
          <div class="verify-spinner"></div>
          <p class="status-text">{{ livenessMessage || '验证中...' }}</p>
          <div class="verify-progress">
            <div class="progress-bar" :style="{ width: livenessProgress + '%' }"></div>
          </div>
        </div>

        <!-- 错误状态 -->
        <div v-if="error" class="status-overlay error-state">
          <div class="error-icon">⚠️</div>
          <p class="status-text">检测失败</p>
          <p class="error-message">{{ error }}</p>
          <ul v-if="livenessTips.length" class="error-tips">
            <li v-for="t in livenessTips" :key="t">{{ t }}</li>
          </ul>
        </div>
      </div>

      <!-- 提示卡片 -->
      <div class="tips-card">
        <div v-if="!isDetecting && !faceDetected" class="tip-item">
          <span class="tip-icon">📸</span>
          <span class="tip-text">对准摄像头，系统自动检测</span>
        </div>
        
        <div v-else-if="isDetecting && !faceDetected" class="tip-item">
          <span class="tip-icon">👁️</span>
          <span class="tip-text">等待人脸检测...</span>
        </div>
        
        <div v-else-if="faceDetected && !isCapturingBlink && !isVerifying" class="tip-item">
          <span class="tip-icon">✨</span>
          <span class="tip-text">即将采集视频，请准备</span>
        </div>
        
        <div v-else-if="isCapturingBlink" class="tip-item">
          <span class="tip-icon">👀</span>
          <span class="tip-text">自然眨眼或微笑</span>
        </div>

        <div v-if="livenessTips.length" class="tip-item">
          <span class="tip-icon">💡</span>
          <span class="tip-text">{{ livenessTips.join('，') }}</span>
        </div>
      </div>

      <!-- 操作按钮区域 -->
      <div class="action-buttons">
        <!-- 初始状态：启动摄像头 -->
        <el-button 
          v-if="!isDetecting && !error"
          type="primary" 
          size="large"
          @click="startCamera" 
          :loading="isConnecting"
          class="btn-primary"
        >
          <span v-if="!isConnecting">启动摄像头</span>
          <span v-else>正在启动...</span>
        </el-button>

        <!-- 检测中：开始识别（连续扫描） -->
        <template v-if="isDetecting && !error">
          <el-button 
            type="success" 
            size="large"
            @click="startScan"
            class="btn-primary"
            :disabled="isScanning"
          >
            <span v-if="!isScanning">开始识别</span>
            <span v-else>识别中...</span>
          </el-button>
          <el-button 
            plain
            size="large"
            @click="stopCamera"
            class="btn-secondary"
          >
            取消
          </el-button>
        </template>

        <!-- 单一取消按钮 -->
        <template v-if="!error">
          <el-button 
            plain
            size="large"
            @click="stopCamera"
            class="btn-secondary"
            style="width: 100%;"
          >
            取消
          </el-button>
        </template>

        <!-- 错误状态 -->
        <template v-if="error && !isVerifying">
          <el-button 
            type="primary" 
            size="large"
            @click="stopCamera"
            class="btn-primary"
            style="width: 100%;"
          >
            返回重试
          </el-button>
        </template>
      </div>
    </div>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed, onBeforeUnmount } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading, SuccessFilled } from '@element-plus/icons-vue'
import { registerFace, livenessCheck, verifySelf } from '@/api/face'

const props = defineProps<{ 
  modelValue: boolean,
  hasFace: boolean
}>()
const emit = defineEmits<{
  (e: 'update:modelValue', v: boolean): void
  (e: 'saved'): void
}>()

const visible = computed({
  get: () => props.modelValue,
  set: (v: boolean) => emit('update:modelValue', v)
})

// 状态
const videoRef = ref<HTMLVideoElement | null>(null)
const overlayRef = ref<HTMLCanvasElement | null>(null)
let mediaStream: MediaStream | null = null

const isConnecting = ref(false)
const isDetecting = ref(false)
const faceDetected = ref(false)
const isVerifying = ref(false)
const saving = ref(false)
const error = ref<string | null>(null)
const capturedPhoto = ref<string | null>(null)

const livenessMessage = ref('')
const livenessProgress = ref(0)
const livenessTips = ref<string[]>([])

// 眨眼采集相关
const isCapturingBlink = ref(false)
const blinkFrames = ref<string[]>([])
const blinkFrameCount = ref(0)
const blinkFramesTarget = 30  // 需要采集30帧（约1秒）
let blinkCapturingTimer: ReturnType<typeof setInterval> | null = null

const stats = ref({
  faces_detected: 0,
  confidence: 0,
})

// 活体检测状态
let livenessCheckInterval: ReturnType<typeof setInterval> | null = null
let faceTrackTimer: ReturnType<typeof setInterval> | null = null
let detector: any = null
const isScanning = ref(false)
let scanTimer: ReturnType<typeof setInterval> | null = null

// 启动摄像头
const startCamera = async () => {
  isConnecting.value = true
  error.value = null

  try {
    // 获取摄像头
    mediaStream = await navigator.mediaDevices.getUserMedia({
      video: { width: 1280, height: 720, facingMode: 'user' }
    })

    if (videoRef.value) {
      videoRef.value.srcObject = mediaStream
      // 等待视频就绪
      await new Promise<void>((resolve) => {
        const checkReady = () => {
          if (videoRef.value && videoRef.value.readyState >= 2) {
            resolve()
          } else {
            setTimeout(checkReady, 100)
          }
        }
        checkReady()
      })
    }

    isDetecting.value = true

    if (overlayRef.value && videoRef.value) {
      overlayRef.value.width = videoRef.value.videoWidth
      overlayRef.value.height = videoRef.value.videoHeight
    }

    const FaceDetectorCtor = (window as any).FaceDetector
    if (FaceDetectorCtor) {
      detector = new FaceDetectorCtor({ fastMode: true })
      startFaceTrack()
    } else {
      drawGuideBox()
    }

    // 自动开始连续扫描识别
    startScan()
  } catch (err: any) {
    error.value = err.message || '摄像头启动失败'
    if (error.value) {
      ElMessage.error(error.value)
    }
  } finally {
    isConnecting.value = false
  }
}

const startFaceTrack = () => {
  if (!overlayRef.value || !videoRef.value || !detector) return
  const ctx = overlayRef.value.getContext('2d')
  if (!ctx) return
  faceTrackTimer = setInterval(async () => {
    if (!videoRef.value) return
    ctx.clearRect(0, 0, overlayRef.value!.width, overlayRef.value!.height)
    try {
      const faces = await detector.detect(videoRef.value)
      if (faces && faces.length > 0) {
        const b = faces[0].boundingBox
        drawRect(ctx, b.x, b.y, b.width, b.height)
        faceDetected.value = true
      } else {
        drawGuideBox()
        faceDetected.value = false
      }
    } catch {
      drawGuideBox()
    }
  }, 150)
}

const drawGuideBox = () => {
  if (!overlayRef.value) return
  const ctx = overlayRef.value.getContext('2d')
  if (!ctx) return
  const w = overlayRef.value.width
  const h = overlayRef.value.height
  const bw = Math.floor(w * 0.5)
  const bh = Math.floor(h * 0.5)
  const x = Math.floor((w - bw) / 2)
  const y = Math.floor((h - bh) / 2)
  ctx.clearRect(0, 0, w, h)
  drawRect(ctx, x, y, bw, bh, true)
}

const drawRect = (ctx: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, guide = false) => {
  const c = guide ? 'rgba(255,255,255,0.7)' : '#22c55e'
  ctx.strokeStyle = c
  ctx.lineWidth = 2
  ctx.strokeRect(x, y, w, h)
  const l = 16
  ctx.beginPath()
  ctx.moveTo(x, y); ctx.lineTo(x + l, y)
  ctx.moveTo(x, y); ctx.lineTo(x, y + l)
  ctx.moveTo(x + w, y); ctx.lineTo(x + w - l, y)
  ctx.moveTo(x + w, y); ctx.lineTo(x + w, y + l)
  ctx.moveTo(x, y + h); ctx.lineTo(x + l, y + h)
  ctx.moveTo(x, y + h); ctx.lineTo(x, y + h - l)
  ctx.moveTo(x + w, y + h); ctx.lineTo(x + w - l, y + h)
  ctx.moveTo(x + w, y + h); ctx.lineTo(x + w, y + h - l)
  ctx.stroke()
}

const getCurrentFrameBlob = async (): Promise<Blob | null> => {
  if (!videoRef.value) return null
  const canvas = document.createElement('canvas')
  canvas.width = videoRef.value.videoWidth
  canvas.height = videoRef.value.videoHeight
  const ctx = canvas.getContext('2d')
  if (!ctx) return null
  ctx.drawImage(videoRef.value, 0, 0)
  return await new Promise<Blob | null>((resolve) => {
    canvas.toBlob((b) => resolve(b), 'image/jpeg', 0.7)
  })
}

const startScan = async () => {
  if (isScanning.value) return
  isScanning.value = true
  livenessMessage.value = '识别中...'
  livenessProgress.value = 0
  if (scanTimer) clearInterval(scanTimer)
  scanTimer = setInterval(async () => {
    try {
      const blob = await getCurrentFrameBlob()
      if (!blob) return
      const form = new FormData()
      form.append('face_image', blob, 'frame.jpg')
      form.append('threshold', '0.6')
      const res: any = await livenessCheck(form, { skipErrorHandler: true })
      const score = Number(res?.result?.liveness_score || 0)
      livenessProgress.value = Math.min(100, Math.round(score * 100))
      const bbox = res?.result?.bbox
      const ctx = overlayRef.value?.getContext('2d')
      if (ctx && overlayRef.value) {
        ctx.clearRect(0, 0, overlayRef.value.width, overlayRef.value.height)
        if (bbox && typeof bbox.x === 'number') {
          const vx = bbox.x
          const vy = bbox.y
          const vw = bbox.w
          const vh = bbox.h
          drawRect(ctx, vx, vy, vw, vh)
          faceDetected.value = true
        } else {
          drawGuideBox()
          faceDetected.value = false
        }
      }
      const ok = Boolean(res?.ok)
      if (!ok) {
        const result = res?.result || {}
        const tips: string[] = []
        const blinks = Number(result?.blinks || 0)
        const mouthOpen = !!result?.mouth_open
        const hasMotion = !!result?.has_motion
        if (blinks < 1) tips.push('请眨眼')
        if (!mouthOpen) tips.push('可以试着张嘴或做轻微表情')
        if (!hasMotion) tips.push('轻微移动头部对齐镜头')
        tips.push('保持正面、光线充足')
        livenessTips.value = tips
        return
      } else {
        livenessTips.value = []
      }
      if (!props.hasFace) {
        // 首次激活：直接注册当前帧为人脸
        const formReg = new FormData()
        formReg.append('face_image', blob, 'register.jpg')
        formReg.append('verify_liveness', 'true')
        try {
          const reg: any = await registerFace(formReg, { skipErrorHandler: true })
          if (reg && reg.data) {
            isScanning.value = false
            livenessMessage.value = '激活成功'
            emit('saved')
            stopCamera()
            visible.value = false
          }
        } catch (err: any) {
          const msg = err?.response?.data?.error || err?.message || '激活失败'
          error.value = msg
          ElMessage.error(msg)
          if (scanTimer) { clearInterval(scanTimer); scanTimer = null }
          isScanning.value = false
          return
        }
      } else {
        // 已有绑定：进行本人验证
        const vf = new FormData()
        vf.append('face_image', blob, 'verify.jpg')
        vf.append('threshold', '0.45')
        try {
          const verify: any = await verifySelf(vf)
          if (verify && (verify.matched === true)) {
            isScanning.value = false
            livenessMessage.value = '识别成功'
            emit('saved')
            stopCamera()
            visible.value = false
          }
        } catch (err: any) {
          const msg = err?.response?.data?.error || err?.message || '识别失败'
          error.value = msg
          ElMessage.error(msg)
          if (scanTimer) { clearInterval(scanTimer); scanTimer = null }
          isScanning.value = false
          return
        }
      }
    } catch (e: any) {
      // 其他错误：显示一次并停止扫描
      const msg = e?.response?.data?.error || e?.message || '识别失败'
      error.value = msg
      ElMessage.error(msg)
      if (scanTimer) { clearInterval(scanTimer); scanTimer = null }
      isScanning.value = false
      return
    }
  }, 800)
}

// 拍照
const capturePhoto = async () => {
  if (!videoRef.value) return
  
  try {
    const canvas = document.createElement('canvas')
    canvas.width = videoRef.value.videoWidth
    canvas.height = videoRef.value.videoHeight
    
    const ctx = canvas.getContext('2d')
    if (!ctx) throw new Error('无法获取画布')
    
    ctx.drawImage(videoRef.value, 0, 0)
    capturedPhoto.value = canvas.toDataURL('image/jpeg', 0.85)
    
    // 检测人脸
    await detectFace()
  } catch (err: any) {
    const errorMsg = err.message || '拍照失败'
    error.value = errorMsg
    ElMessage.error(errorMsg)
  }
}

// 检测人脸
const detectFace = async () => {
  if (!capturedPhoto.value) return
  
  saving.value = true
  try {
    // 从 data URL 转换为 blob
    const response = await fetch(capturedPhoto.value)
    const blob = await response.blob()
    
    // 创建临时 canvas 来加载图片检测
    const img = new Image()
    const imgUrl = URL.createObjectURL(blob)
    
    await new Promise<void>((resolve, reject) => {
      img.onload = () => resolve()
      img.onerror = () => reject(new Error('图片加载失败'))
      img.src = imgUrl
    })
    
    // 图片加载成功，开始采集眨眼帧
    faceDetected.value = true
    
    // 启动眨眼帧采集
    startBlinkFrameCapture()
    
  } catch (err: any) {
    const errorMsg = err.message || '人脸检测失败'
    error.value = errorMsg
    ElMessage.error(errorMsg)
    capturedPhoto.value = null
  } finally {
    saving.value = false
  }
}

// 开始采集眨眼帧
const startBlinkFrameCapture = () => {
  if (!videoRef.value) return
  
  isCapturingBlink.value = true
  blinkFrames.value = []
  blinkFrameCount.value = 0
  livenessMessage.value = '请在摄像头前自然眨眼...'
  livenessProgress.value = 0
  
  const canvas = document.createElement('canvas')
  canvas.width = videoRef.value.videoWidth
  canvas.height = videoRef.value.videoHeight
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  
  // 每33ms采集一帧（30fps）
  blinkCapturingTimer = setInterval(() => {
    if (!videoRef.value) return
    
    ctx.drawImage(videoRef.value, 0, 0)
    const frameData = canvas.toDataURL('image/jpeg', 0.7)
    blinkFrames.value.push(frameData)
    blinkFrameCount.value++
    
    // 更新进度
    livenessProgress.value = Math.round((blinkFrameCount.value / blinkFramesTarget) * 80)
    
    // 采集足够帧数后停止
    if (blinkFrameCount.value >= blinkFramesTarget) {
      stopBlinkFrameCapture()
    }
  }, 33)
}

// 停止采集眨眼帧并发送到后端验证
const stopBlinkFrameCapture = () => {
  if (blinkCapturingTimer) {
    clearInterval(blinkCapturingTimer)
    blinkCapturingTimer = null
  }
  
  isCapturingBlink.value = false
  livenessProgress.value = 90
  livenessMessage.value = '正在验证活体特征...'
  
  // 发送帧到后端进行活体检测
  submitBlinkFramesForVerification()
}

// 发送采集的帧到后端验证
const submitBlinkFramesForVerification = async () => {
  if (blinkFrames.value.length === 0) {
    error.value = '未采集到有效帧'
    ElMessage.error('未采集到有效帧')
    return
  }
  
  isVerifying.value = true
  
  try {
    // 将第一帧和最后一帧作为代表性帧发送（减少数据量）
    // 后端会接收这些帧进行眨眼检测
    const firstFrame = blinkFrames.value[0]
    if (!firstFrame) throw new Error('未采集到有效的视频帧')
    
    const response = await fetch(firstFrame)
    const blob = await response.blob()
    const file = new File([blob], 'face_activate.jpg', { type: 'image/jpeg' })
    
    const formData = new FormData()
    formData.append('face_image', file)
    formData.append('verify_liveness', 'true')
    formData.append('frame_count', String(blinkFrames.value.length))  // 告诉后端我们采集了多少帧
    
    // 调用后端注册API
    const result = await registerFace(formData)
    
    livenessProgress.value = 100
    livenessMessage.value = '✅ 活体验证通过！'
    
    ElMessage.success(result.message || '人脸激活成功！')
    
    // 等待显示完成提示后关闭
    await new Promise(resolve => setTimeout(resolve, 1000))
    
    stopCamera()
    visible.value = false
    emit('saved')
    
  } catch (err: any) {
    const errorData = err.response?.data
    
    if (errorData?.details) {
      const details = errorData.details
      let failureReason = '活体检测失败原因：\n'
      
      if (details.blinks === 0) {
        failureReason += '• 未检测到眨眼，请再试一次，自然眨眼\n'
      }
      if (!details.has_motion) {
        failureReason += '• 面部运动不足，请稍微转动头部或做出面部表情\n'
      }
      if (details.message === '未检测到活体特征') {
        failureReason += '• 请确保为真实人脸，不能使用照片或视频\n'
      }
      const tips: string[] = []
      if (details.blinks === 0) tips.push('请眨眼')
      if (!details.has_motion) tips.push('轻微移动头部对齐镜头')
      tips.push('保持正面、光线充足')
      livenessTips.value = tips
      
      error.value = failureReason
      ElMessage.error({
        message: failureReason,
        duration: 5000
      })
    } else {
      const errorMsg = errorData?.error || err.message || '激活失败'
      error.value = errorMsg
      ElMessage.error(errorMsg)
    }
    
    // 重置状态，允许重试
    isVerifying.value = false
    faceDetected.value = false
    blinkFrames.value = []
    blinkFrameCount.value = 0
  }
}

// 停止摄像头
const stopCamera = () => {
  if (blinkCapturingTimer) {
    clearInterval(blinkCapturingTimer)
    blinkCapturingTimer = null
  }
  
  if (livenessCheckInterval) {
    clearInterval(livenessCheckInterval)
    livenessCheckInterval = null
  }
  if (scanTimer) {
    clearInterval(scanTimer)
    scanTimer = null
    isScanning.value = false
  }
  if (faceTrackTimer) {
    clearInterval(faceTrackTimer)
    faceTrackTimer = null
  }
  
  if (mediaStream) {
    mediaStream.getTracks().forEach(track => track.stop())
    mediaStream = null
  }
  
  if (videoRef.value) {
    videoRef.value.srcObject = null
  }
  
  isDetecting.value = false
  faceDetected.value = false
  isCapturingBlink.value = false
  capturedPhoto.value = null
  blinkFrames.value = []
  blinkFrameCount.value = 0
  livenessTips.value = []
}

onBeforeUnmount(() => {
  stopCamera()
})
</script>

<style scoped lang="scss">
// 对话框容器
.face-dialog {
  :deep(.el-dialog__header) {
    border-bottom: 1px solid #f0f0f0;
  }

  :deep(.el-dialog__title) {
    font-size: 18px;
    font-weight: 600;
    color: #1f2937;
  }
}

.face-dialog-content {
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

// 视频容器
.video-container {
  position: relative;
  width: 100%;
  aspect-ratio: 1 / 1;
  background: linear-gradient(135deg, #1f2937 0%, #111827 100%);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);

  .video-stream {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }
  .overlay-canvas {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
  }
}

.status-overlay { display: none !important }

// 状态层叠加
.status-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  gap: 16px;
  color: white;
  font-size: 14px;

  &.loading {
    background: rgba(0, 0, 0, 0.4);
    backdrop-filter: blur(2px);
  }

  &.detecting {
    background: rgba(59, 130, 246, 0.15);
    backdrop-filter: blur(2px);
  }

  &.success {
    background: rgba(34, 197, 94, 0.15);
    backdrop-filter: blur(2px);
  }

  &.capturing {
    background: rgba(168, 85, 247, 0.15);
    backdrop-filter: blur(2px);
  }

  &.verifying {
    background: rgba(59, 130, 246, 0.2);
    backdrop-filter: blur(2px);
  }

  &.error-state {
    background: rgba(239, 68, 68, 0.2);
    backdrop-filter: blur(2px);
  }

  .status-text {
    font-size: 16px;
    font-weight: 600;
    margin: 0;
  }

  .status-subtext {
    font-size: 12px;
    opacity: 0.85;
    margin: 0;
  }
}

// 动画效果
.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid rgba(255, 255, 255, 0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

.pulse-ring {
  width: 60px;
  height: 60px;
  border: 2px solid #3b82f6;
  border-radius: 50%;
  animation: pulse 2s ease-in-out infinite;
}

.checkmark {
  width: 60px;
  height: 60px;
  background: linear-gradient(135deg, #22c55e, #16a34a);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 32px;
  font-weight: bold;
  animation: scaleIn 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.blink-counter {
  display: flex;
  justify-content: center;
  align-items: center;

  .counter-circle {
    width: 80px;
    height: 80px;
    background: radial-gradient(circle at 30% 30%, rgba(255, 255, 255, 0.3), rgba(168, 85, 247, 0.2));
    border: 2px solid rgba(168, 85, 247, 0.5);
    border-radius: 50%;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    gap: 2px;
    animation: bounce 1s ease-in-out infinite;

    .counter-number {
      font-size: 28px;
      font-weight: 700;
    }

    .counter-total {
      font-size: 12px;
      opacity: 0.8;
    }
  }
}

.verify-spinner {
  width: 48px;
  height: 48px;
  border: 3px solid rgba(255, 255, 255, 0.2);
  border-top-color: #3b82f6;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

.verify-progress {
  width: 120px;
  height: 3px;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 2px;
  overflow: hidden;

  .progress-bar {
    height: 100%;
    background: linear-gradient(90deg, #3b82f6, #8b5cf6);
    border-radius: 2px;
    transition: width 0.3s ease;
  }
}

.error-icon {
  font-size: 40px;
  animation: shake 0.5s ease-in-out;
}

.error-message {
  font-size: 12px;
  opacity: 0.9;
  max-width: 80%;
  text-align: center;
  line-height: 1.4;
}

// 提示卡片
.tips-card {
  background: linear-gradient(135deg, #f3f4f6 0%, #e5e7eb 100%);
  border-radius: 8px;
  padding: 12px 16px;
  min-height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;

  .tip-item {
    display: flex;
    align-items: center;
    gap: 12px;
    color: #374151;
    font-size: 14px;

    .tip-icon {
      font-size: 18px;
      flex-shrink: 0;
    }

    .tip-text {
      font-weight: 500;
    }
  }
}

// 操作按钮
.action-buttons {
  display: flex;
  flex-direction: column;
  gap: 8px;

  .btn-primary {
    background: linear-gradient(135deg, #3b82f6, #1d4ed8) !important;
    border: none !important;
    color: white !important;
    font-weight: 600;
    transition: all 0.3s ease;

    &:hover {
      transform: translateY(-2px);
      box-shadow: 0 8px 16px rgba(59, 130, 246, 0.3);
    }

    &:active {
      transform: translateY(0);
    }
  }

  .btn-secondary {
    border: 1px solid #d1d5db !important;
    color: #6b7280 !important;
    background: white !important;
    font-weight: 600;
    transition: all 0.3s ease;

    &:hover {
      background: #f9fafb !important;
      border-color: #9ca3af !important;
    }
  }
}

// 动画关键帧
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@keyframes pulse {
  0%, 100% {
    transform: scale(1);
    opacity: 1;
  }
  50% {
    transform: scale(1.2);
    opacity: 0.5;
  }
}

@keyframes scaleIn {
  from {
    transform: scale(0);
    opacity: 0;
  }
  to {
    transform: scale(1);
    opacity: 1;
  }
}

@keyframes bounce {
  0%, 100% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.1);
  }
}

@keyframes shake {
  0%, 100% {
    transform: translateX(0);
  }
  25% {
    transform: translateX(-8px);
  }
  75% {
    transform: translateX(8px);
  }
}

// 统计信息（保留用以兼容）
.stats {
  display: flex;
  justify-content: space-around;
  padding: 12px;
  background: #f0f2f5;
  border-radius: 6px;
  margin-bottom: 15px;
  font-size: 13px;
  color: #606266;

  span {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}

.controls {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
</style>
