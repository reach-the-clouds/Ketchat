<template>
  <div class="realtime-verify">
    <div class="controls">
      <el-button size="small" type="primary" @click="start">开始实时验证</el-button>
      <el-button size="small" @click="stop">停止</el-button>
      <el-tag :type="verified ? 'success' : (connected ? 'warning' : 'info')" size="small">
        {{ verified ? '已验证' : (connected ? '验证中...' : '未开始') }}
      </el-tag>
    </div>
    <div class="video-wrap">
      <video ref="videoRef" autoplay playsinline></video>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onBeforeUnmount } from 'vue'

const emit = defineEmits<{ (e: 'verified', value: boolean): void }>()

const videoRef = ref<HTMLVideoElement | null>(null)
const connected = ref(false)
const verified = ref(false)
let stream: MediaStream | null = null
let ws: WebSocket | null = null
let timer: number | null = null

const start = async () => {
  verified.value = false
  const token = localStorage.getItem('access_token')
  if (!token) return
  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: 640, height: 480 } })
    if (videoRef.value) videoRef.value.srcObject = stream
  } catch {
    return
  }
  const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws'
  const host = window.location.hostname || '127.0.0.1'
  const port = window.location.port || '8000'
  ws = new WebSocket(`${scheme}://${host}:${port}/ws/face/realtime/?token=${encodeURIComponent(token)}`)
  ws.onopen = () => { connected.value = true; startLoop(); try { ws!.send(JSON.stringify({ type: 'config', tolerance: 0.62 })) } catch {} }
  ws.onclose = () => { connected.value = false; stopLoop() }
  ws.onerror = () => { connected.value = false; stopLoop() }
  ws.onmessage = (ev) => {
    try {
      const data = JSON.parse(ev.data)
      if (data.type === 'error' && data.message === 'no_registered_face') {
        // 未注册本人脸，无法验证
        verified.value = false
        return
      }
      if (data.type === 'face_matched') {
        verified.value = true
        emit('verified', true)
      } else if (data.type === 'frame_result' && data.data && data.data.match) {
        const userStr = localStorage.getItem('user')
        const rawId = userStr ? JSON.parse(userStr)?.id : null
        const myId = rawId != null ? Number(rawId) : null
        if (myId != null && Number(data.data.match.user_id) === myId) {
          verified.value = true
          emit('verified', true)
        }
      }
    } catch {}
  }
}

const stop = () => {
  if (ws) { try { ws.close() } catch {} ws = null }
  connected.value = false
  stopLoop()
  if (stream) { stream.getTracks().forEach(t => t.stop()); stream = null }
}

const startLoop = () => {
  if (timer) return
  timer = window.setInterval(() => {
    if (!ws || ws.readyState !== WebSocket.OPEN) return
    const video = videoRef.value
    if (!video) return
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth || 640
    canvas.height = video.videoHeight || 480
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    ctx.translate(canvas.width, 0)
    ctx.scale(-1, 1)
    ctx.drawImage(video, 0, 0)
    const dataUrl = canvas.toDataURL('image/jpeg', 0.6)
    try { ws.send(JSON.stringify({ type: 'frame', frame_data: dataUrl })) } catch {}
  }, 350)
}

const stopLoop = () => {
  if (timer) { window.clearInterval(timer); timer = null }
}

onBeforeUnmount(() => stop())

const captureSnapshot = async (): Promise<File | null> => {
  const video = videoRef.value
  if (!video) return null
  const canvas = document.createElement('canvas')
  canvas.width = video.videoWidth || 640
  canvas.height = video.videoHeight || 480
  const ctx = canvas.getContext('2d')
  if (!ctx) return null
  ctx.translate(canvas.width, 0)
  ctx.scale(-1, 1)
  ctx.drawImage(video, 0, 0)
  const blob: Blob | null = await new Promise(resolve => canvas.toBlob(b => resolve(b), 'image/jpeg', 0.85))
  if (!blob) return null
  return new File([blob], 'snapshot.jpg', { type: 'image/jpeg' })
}

defineExpose({ start, stop, captureSnapshot })
</script>

<style scoped>
.realtime-verify { margin-top: 8px; }
.controls { display: flex; gap: 10px; align-items: center; }
.video-wrap { margin-top: 8px; background: #000; border-radius: 6px; overflow: hidden; }
.video-wrap video { width: 100%; height: 220px; object-fit: cover; transform: scaleX(-1); }
</style>