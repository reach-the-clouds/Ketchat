<template>
  <el-dialog v-model="visible" title="注销账户" width="520px" :close-on-click-modal="false">
    <el-alert title="警告：此操作不可逆！" type="warning" :closable="false" style="margin-bottom: 16px" />
    <el-form :model="form" label-width="100px">
      <el-form-item label="确认密码">
        <el-input v-model="form.password" type="password" show-password @keyup.enter="submit" />
      </el-form-item>
      <el-form-item label="验证方式">
        <el-radio-group v-model="method">
          <el-radio label="email">邮箱验证码</el-radio>
          <el-radio label="face">实时人脸</el-radio>
        </el-radio-group>
      </el-form-item>
      <template v-if="method==='email'">
        <el-form-item label="收件邮箱">
          <el-input v-model="email" placeholder="将向此邮箱发送验证码" disabled />
        </el-form-item>
        <el-form-item label="验证码">
          <div style="display:flex;gap:8px;width:100%">
            <el-input v-model="emailCode" maxlength="6" placeholder="请输入6位验证码" />
            <el-button :disabled="sending || cooldown>0 || !email" @click="sendCode" :loading="sending">{{ cooldown>0 ? `${cooldown}s` : '发送验证码' }}</el-button>
            <el-button type="success" :disabled="!emailCode || verifying" @click="verifyEmail" :loading="verifying">验证</el-button>
          </div>
        </el-form-item>
        <el-alert v-if="emailVerified" title="邮箱已验证" type="success" :closable="false" style="margin-bottom: 8px" />
      </template>
      <template v-else>
        <RealtimeFaceVerify @verified="onFaceVerified" />
        <el-alert v-if="faceVerified" title="人脸已验证（10秒内有效）" type="success" :closable="false" style="margin-top: 8px" />
      </template>
      <el-form-item>
        <el-checkbox v-model="confirm">我已了解注销账户的后果，并确认要注销此账户</el-checkbox>
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="close">取消</el-button>
      <el-button type="danger" @click="submit" :loading="loading" :disabled="!canSubmit">确认注销</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { sendVerificationCode, verifyCode, deleteAccount } from '@/api/auth'
import RealtimeFaceVerify from '@/modules/face/components/RealtimeFaceVerify.vue'
import { getUserInfo } from '@/api/auth'
import { useRouter } from 'vue-router'

const props = defineProps<{ modelValue: boolean }>()
const emit = defineEmits<{ (e: 'update:modelValue', v: boolean): void, (e: 'deleted'): void }>()
const router = useRouter()

const visible = ref(props.modelValue)
watch(() => props.modelValue, v => visible.value = v)
watch(visible, v => emit('update:modelValue', v))

const form = ref({ password: '' })
const method = ref<'email'|'face'>('email')
const confirm = ref(false)
const loading = ref(false)

const email = ref('')
const emailCode = ref('')
const emailVerified = ref(false)
const sending = ref(false)
const verifying = ref(false)
const cooldown = ref(0)
let timer: any = null

const faceVerified = ref(false)
const onFaceVerified = () => { faceVerified.value = true }

onMounted(async () => {
  try {
    const me: any = await getUserInfo()
    email.value = me?.email || ''
  } catch {}
})

const startCooldown = (sec: number) => {
  cooldown.value = sec
  if (timer) clearInterval(timer)
  timer = setInterval(() => {
    cooldown.value--
    if (cooldown.value <= 0) { clearInterval(timer); timer = null }
  }, 1000)
}

const sendCode = async () => {
  if (!email.value) { ElMessage.warning('当前账户未绑定邮箱'); return }
  sending.value = true
  try {
    const res: any = await sendVerificationCode({ email: email.value })
    if (res && res.debug_code) emailCode.value = String(res.debug_code)
    startCooldown(60)
    ElMessage.success(res.message || '验证码已发送')
  } catch (e: any) {
    ElMessage.error(e?.message || '发送验证码失败')
  } finally { sending.value = false }
}

const verifyEmail = async () => {
  if (!email.value || !emailCode.value) { ElMessage.warning('请先填写验证码'); return }
  verifying.value = true
  try {
    await verifyCode({ email: email.value, code: emailCode.value })
    emailVerified.value = true
    ElMessage.success('邮箱已验证，5分钟内有效')
  } catch (e: any) {
    ElMessage.error(e?.message || '验证码错误')
  } finally { verifying.value = false }
}

const canSubmit = computed(() => {
  const pwdOk = !!form.value.password
  const verOk = method.value === 'email' ? emailVerified.value : faceVerified.value
  return pwdOk && verOk && confirm.value
})

const close = () => {
  visible.value = false
  form.value.password = ''
  confirm.value = false
  emailCode.value = ''
  emailVerified.value = false
  faceVerified.value = false
}

const submit = async () => {
  if (!canSubmit.value) return
  try {
    await ElMessageBox.confirm('您确定要注销账户吗？此操作不可逆，所有数据将被永久删除！', '最终确认', { confirmButtonText: '确定注销', cancelButtonText: '我再想想', type: 'error', confirmButtonClass: 'el-button--danger' })
  } catch { return }
  loading.value = true
  try {
    const res = await deleteAccount({ password: form.value.password })
    ElMessage.success(res.message || '账户已成功注销')
    emit('deleted')
    setTimeout(() => { localStorage.clear(); router.push('/login') }, 1200)
    visible.value = false
  } catch (e: any) {
    ElMessage.error(e?.message || '注销账户失败')
  } finally { loading.value = false }
}
</script>

<style scoped>
.el-dialog__footer { display: flex; justify-content: flex-end; gap: 8px }
</style>
