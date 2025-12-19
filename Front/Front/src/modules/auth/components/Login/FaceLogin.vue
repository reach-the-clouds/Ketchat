<template>
  <div class="face-login-form">
    <div class="camera-container">
      <video v-show="cameraActive" ref="videoRef" autoplay playsinline class="camera-video"></video>
      <div v-if="cameraActive" class="circle-guide"></div>
      <canvas ref="canvasRef" style="display:none"></canvas>
      <div v-if="!cameraActive" class="camera-placeholder"><p>点击下方按钮开启摄像头</p></div>
    </div>
    <transition name="fade">
      <div v-if="error" class="error-message">{{ error }}</div>
    </transition>
    <div class="face-login-actions">
      <button v-if="!cameraActive" @click="startCamera" type="button" class="btn-secondary" :disabled="loading">
        开启摄像头
      </button>
      <button v-if="cameraActive && !isScanning" @click="startScanLogin" type="button" class="btn-primary"
              :disabled="loading">开始识别
      </button>
      <button v-if="cameraActive && isScanning" @click="stopScanLogin" type="button" class="btn-secondary"
              :disabled="loading">停止识别
      </button>
    </div>
    <div v-if="livenessTips.length" class="tips">{{ livenessTips.join('，') }}</div>
  </div>
</template>

<script setup lang="ts">
import {ref, onUnmounted} from 'vue'
import {faceLogin} from '@/api/auth'
import {livenessCheck} from '@/api/face'

const emit = defineEmits<{ (e: 'success', res: any): void }>()
const env: any = import.meta.env
const LIVE_THRESHOLD = Number(env.VITE_FACE_LIVENESS_THRESHOLD ?? 0.4)
const LOGIN_THRESHOLD = Number(env.VITE_FACE_LOGIN_THRESHOLD ?? LIVE_THRESHOLD)
const FALLBACK_ON_401 = String(env.VITE_FACE_LOGIN_FALLBACK_ON_LIVENESS_401 ?? 'true') === 'true'
const videoRef = ref<HTMLVideoElement | null>(null)
const canvasRef = ref<HTMLCanvasElement | null>(null)
const cameraActive = ref(false)
const mediaStream = ref<MediaStream | null>(null)
const loading = ref(false)
const error = ref('')
const isScanning = ref(false)
const livenessTips = ref<string[]>([])
let scanTimer: number | null = null
const startCamera = async () => {
  error.value = ''
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: {
        width: {ideal: 640},
        height: {ideal: 480},
        facingMode: 'user'
      }
    })
    mediaStream.value = stream
    if (videoRef.value) {
      videoRef.value.srcObject = stream;
      cameraActive.value = true
    }
  } catch (e: any) {
    error.value = e?.message || '无法访问摄像头'
  }
}
const stopCamera = () => {
  if (mediaStream.value) {
    mediaStream.value.getTracks().forEach(t => t.stop());
    mediaStream.value = null
  }
  if (videoRef.value) {
    videoRef.value.srcObject = null
  }
  cameraActive.value = false
}
const getCircleFrameBlob = async (): Promise<Blob | null> => {
  const video = videoRef.value
  const canvas = canvasRef.value
  if (!video || !canvas) return null
  const vw = video.videoWidth || 640
  const vh = video.videoHeight || 480
  const size = Math.floor(Math.min(vw, vh) * 0.7)
  const sx = Math.floor((vw - size) / 2)
  const sy = Math.floor((vh - size) / 2)
  canvas.width = size
  canvas.height = size
  const ctx = canvas.getContext('2d')
  if (!ctx) return null
  ctx.drawImage(video, sx, sy, size, size, 0, 0, size, size)
  return await new Promise(resolve => canvas.toBlob(b => resolve(b), 'image/jpeg', 0.85))
}
const startScanLogin = async () => {
  if (!cameraActive.value) {
    await startCamera()
  }
  if (isScanning.value) return
  isScanning.value = true
  livenessTips.value = []
  if (scanTimer) window.clearInterval(scanTimer)
  scanTimer = window.setInterval(async () => {
    try {
      const blob = await getCircleFrameBlob()
      if (!blob) return
      const form = new FormData()
      form.append('face_image', blob, 'frame.jpg')
      form.append('threshold', String(LIVE_THRESHOLD))
      try {
        const res: any = await livenessCheck(form, {skipAuth: true, skipErrorHandler: true})
        const ok = !!res?.ok
        if (!ok) {
          const r = res?.result || {}
          const tips: string[] = []
          const blinks = Number(r?.blinks || 0)
          const mouthOpen = !!r?.mouth_open
          const hasMotion = !!r?.has_motion
          if (blinks < 1) tips.push('请眨眼')
          if (!mouthOpen) tips.push('可以试着张嘴或做轻微表情')
          if (!hasMotion) tips.push('轻微移动头部对齐镜头')
          tips.push('保持正面、光线充足')
          livenessTips.value = tips
          return
        }
      } catch (e: any) {
        const status = e?.response?.status
        if (status === 401) {
          if (FALLBACK_ON_401) {
            const file = new File([blob], 'face.jpg', {type: 'image/jpeg'})
            loading.value = true
            try {
              const loginResponse = await faceLogin(file, LOGIN_THRESHOLD)
              emit('success', loginResponse)
            } catch (err: any) {
              error.value = err?.message || '识别失败'
            } finally {
              loading.value = false
            }
            stopScanLogin()
            return
          } else {
            error.value = '活体检测未授权'
            return
          }
        }
        return
      }
      livenessTips.value = []
      const file = new File([blob], 'face.jpg', {type: 'image/jpeg'})
      loading.value = true
      try {
        const loginResponse = await faceLogin(file, 0.4)
        emit('success', loginResponse)
      } catch (e: any) {
        error.value = e?.message || '识别失败'
      } finally {
        loading.value = false
      }
      stopScanLogin()
    } catch {
    }
  }, 450)
}
const stopScanLogin = () => {
  if (scanTimer) {
    window.clearInterval(scanTimer);
    scanTimer = null
  }
  isScanning.value = false
}
onUnmounted(() => {
  stopScanLogin();
  stopCamera()
})
</script>

<style scoped>
.face-login-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.camera-container {
  width: 100%;
  aspect-ratio: 4/3;
  border-radius: 16px;
  overflow: hidden;
  background: #f5f5f5;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  border: 2px solid #e0e0e0;
}

.camera-video {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.circle-guide {
  position: absolute;
  inset: 0;
  display: flex;
  justify-content: center;
  align-items: center;
  pointer-events: none;
}

.circle-guide::after {
  content: '';
  width: 70%;
  aspect-ratio: 1 / 1;
  border-radius: 50%;
  border: 3px solid rgba(255, 255, 255, 0.8);
  box-shadow: 0 0 20px rgba(0, 0, 0, 0.3) inset;
}

.camera-placeholder {
  text-align: center;
  color: #999;
}

.face-login-actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.btn-secondary {
  padding: 14px 20px;
  background: #f5f5f5;
  color: #667eea;
  border: 2px solid #e0e0e0;
  border-radius: 10px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.btn-secondary:hover:not(:disabled) {
  background: #eeeeee;
  border-color: #667eea;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.2);
}

.btn-secondary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-primary {
  padding: 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 10px;
  font-size: 16px;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.3s;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  position: relative;
  overflow: hidden;
}

.btn-primary::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.3), transparent);
  transition: left 0.5s;
}

.btn-primary:hover:not(:disabled)::before {
  left: 100%;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-3px);
  box-shadow: 0 8px 25px rgba(102, 126, 234, 0.5);
}

.btn-primary:active:not(:disabled) {
  transform: translateY(-1px);
}

.btn-primary:disabled {
  opacity: 0.7;
  cursor: not-allowed;
  background: linear-gradient(135deg, #9e9e9e 0%, #757575 100%);
}

.error-message {
  color: #e74c3c;
  font-size: 13px;
  padding: 12px 16px;
  background: linear-gradient(135deg, #fff5f5 0%, #ffe5e5 100%);
  border: 1px solid #ffcdd2;
  border-radius: 10px;
  text-align: center;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-weight: 500;
}

.tips {
  text-align: center;
  font-size: 13px;
  color: #666;
}
</style>
