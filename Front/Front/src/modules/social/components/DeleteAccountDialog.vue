<template>
  <el-dialog v-model="visible" title="注销账户" width="500px" :close-on-click-modal="false">
    <el-alert title="警告：此操作不可逆！" type="warning" :closable="false" style="margin-bottom: 20px;" />
    <el-form :model="form" label-width="100px">
      <el-form-item label="确认密码">
        <el-input v-model="form.password" type="password" show-password @keyup.enter="submit" />
      </el-form-item>
      <RealtimeFaceVerify @verified="onVerified" />
      <el-form-item>
        <el-checkbox v-model="confirm">我已了解注销账户的后果，并确认要注销此账户</el-checkbox>
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="danger" @click="submit" :loading="loading" :disabled="!confirm || !form.password || !verified">确认注销</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { deleteAccount } from '@/api/auth'
import RealtimeFaceVerify from '@/modules/face/components/RealtimeFaceVerify.vue'
import { useRouter } from 'vue-router'

const props = defineProps<{ modelValue: boolean }>()
const emit = defineEmits<{ (e: 'update:modelValue', v: boolean): void, (e: 'deleted'): void }>()
const router = useRouter()

const visible = ref(props.modelValue)
watch(() => props.modelValue, v => visible.value = v)
watch(visible, v => emit('update:modelValue', v))

const form = ref({ password: '' })
const verified = ref(false)
const loading = ref(false)
const confirm = ref(false)

const onVerified = () => { verified.value = true }

const submit = async () => {
  if (!confirm.value) { ElMessage.warning('请先确认了解注销账户的后果'); return }
  if (!form.value.password) { ElMessage.warning('请输入密码以确认注销'); return }
  try {
    await ElMessageBox.confirm('您确定要注销账户吗？此操作不可逆，所有数据将被永久删除！', '最终确认', { confirmButtonText: '确定注销', cancelButtonText: '我再想想', type: 'error', confirmButtonClass: 'el-button--danger' })
  } catch { return }
  loading.value = true
  try {
    const res = await deleteAccount(form.value)
    ElMessage.success(res.message || '账户已成功注销')
    emit('deleted')
    setTimeout(() => { localStorage.clear(); router.push('/login') }, 1500)
    visible.value = false
  } catch (e: any) {
    ElMessage.error(e.message || '注销账户失败')
  } finally { loading.value = false }
}
</script>
