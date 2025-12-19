<template>
  <el-dialog v-model="visible" title="修改密码" width="520px" :close-on-click-modal="false">
    <div v-if="step === 1">
      <el-form :model="form" label-width="100px">
        <el-form-item label="旧密码">
          <el-input v-model="form.old_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码">
          <el-input v-model="form.new_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="form.new_password_confirm" type="password" show-password />
        </el-form-item>
      </el-form>
    </div>
    <div v-else>
      <div style="margin-bottom:8px;color:#606266;">请进行本人实时人脸验证，验证通过后将提交密码修改。</div>
      <RealtimeFaceVerify ref="rtRef" @verified="onVerified" />
      <div style="display:flex;gap:12px;margin-top:10px;">
        <el-button @click="fallbackVerifySelf" :loading="fallbackLoading">拍照验证本人</el-button>
        <el-tag v-if="fallbackMsg" type="info">{{ fallbackMsg }}</el-tag>
      </div>
    </div>
    <template #footer>
      <el-button @click="close">取消</el-button>
      <el-button v-if="step===1" type="primary" @click="next">下一步：人脸验证</el-button>
      <el-button v-else type="primary" @click="submit" :loading="loading">确认修改</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { verifySelf } from '@/api/face'
import { changePassword } from '@/api/auth'
import RealtimeFaceVerify from '@/modules/face/components/RealtimeFaceVerify.vue'

const props = defineProps<{ modelValue: boolean }>()
const emit = defineEmits<{ (e: 'update:modelValue', v: boolean): void, (e: 'changed'): void }>()

const visible = ref(props.modelValue)
watch(() => props.modelValue, v => visible.value = v)
watch(visible, v => emit('update:modelValue', v))

const form = ref({ old_password: '', new_password: '', new_password_confirm: '' })
const step = ref(1)
const loading = ref(false)
const verified = ref(false)
const rtRef = ref<any>(null)
const fallbackLoading = ref(false)
const fallbackMsg = ref('')

const onVerified = () => { verified.value = true }

const next = () => {
  if (!form.value.old_password || !form.value.new_password || !form.value.new_password_confirm) {
    ElMessage.warning('请完整填写密码信息')
    return
  }
  if (form.value.new_password.length < 6) {
    ElMessage.warning('新密码至少6个字符')
    return
  }
  if (form.value.new_password !== form.value.new_password_confirm) {
    ElMessage.warning('两次密码输入不一致')
    return
  }
  step.value = 2
}

const close = () => {
  visible.value = false
  step.value = 1
  verified.value = false
  form.value = { old_password: '', new_password: '', new_password_confirm: '' }
}

const submit = async () => {
  if (!verified.value) {
    ElMessage.warning('请先完成本人实时人脸验证')
    return
  }
  loading.value = true
  try {
    const res = await changePassword(form.value)
    ElMessage.success(res.message || '密码修改成功')
    emit('changed')
    visible.value = false
  } catch (e: any) {
    ElMessage.error(e.message || '密码修改失败')
  } finally { loading.value = false }
}

const fallbackVerifySelf = async () => {
  fallbackMsg.value = ''
  if (!rtRef.value) { fallbackMsg.value = '摄像头未启动'; return }
  fallbackLoading.value = true
  try {
    const file: File | null = await rtRef.value.captureSnapshot()
    if (!file) { fallbackMsg.value = '拍照失败'; return }
    const form = new FormData()
    form.append('face_image', file)
    form.append('threshold', String(0.62))
    const res: any = await verifySelf(form)
    if (res.matched) {
      verified.value = true
      fallbackMsg.value = '本人验证通过'
    } else {
      fallbackMsg.value = '本人验证失败'
    }
  } catch (e: any) {
    fallbackMsg.value = e.message || '验证失败'
  } finally {
    fallbackLoading.value = false
  }
}
</script>