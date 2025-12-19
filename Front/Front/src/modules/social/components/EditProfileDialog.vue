<template>
  <el-dialog
    v-model="visible"
    title="编辑资料"
    width="600px"
    :close-on-click-modal="false"
  >
    <el-form :model="form" label-width="80px">
      <el-form-item label="昵称">
        <el-input v-model="form.nickname" placeholder="请输入昵称" />
      </el-form-item>

      <el-form-item label="性别">
        <el-select v-model="form.gender" placeholder="请选择性别">
          <el-option label="男" value="male" />
          <el-option label="女" value="female" />
          <el-option label="保密" value="other" />
        </el-select>
      </el-form-item>

      <el-form-item label="生日">
        <el-date-picker
          v-model="form.birthday"
          type="date"
          placeholder="选择生日"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item label="所在地">
        <el-input v-model="form.location" placeholder="请输入所在地" />
      </el-form-item>

      <el-form-item label="个人简介">
        <el-input v-model="form.bio" type="textarea" :rows="4" maxlength="200" show-word-limit />
      </el-form-item>

      <el-form-item label="头像">
        <div class="avatar-upload-section">
          <div class="avatar-preview-large">
            <el-avatar :size="100" :src="previewAvatarSrc" :key="previewAvatarSrc" />
          </div>
          <div class="upload-actions">
            <el-upload :auto-upload="false" :show-file-list="false" :on-change="onSelect" accept="image/*">
              <el-button type="primary" :loading="uploading">{{ uploading ? '上传中...' : '选择头像' }}</el-button>
            </el-upload>
            <div v-if="file" class="selected-file-info">已选择: {{ file.name }}</div>
          </div>
        </div>
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="close">取消</el-button>
      <el-button type="primary" @click="save" :loading="saving">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { uploadAvatar, updateUserProfile } from '@/api/auth'

const props = defineProps<{ modelValue: boolean, profile: { nickname: string, gender: 'male'|'female'|'other', birthday: string, location: string, bio: string, avatar_url: string } }>()
const emit = defineEmits<{ (e: 'update:modelValue', v: boolean): void, (e: 'saved', v: any): void }>()

const visible = ref(props.modelValue)
watch(() => props.modelValue, v => visible.value = v)
watch(visible, v => emit('update:modelValue', v))

const form = ref({ ...props.profile })
watch(() => props.profile, p => form.value = { ...p })

const file = ref<File | null>(null)
const uploading = ref(false)
const saving = ref(false)
const avatarBust = ref(0)
const previewAvatarSrc = computed(() => {
  const url = form.value.avatar_url
  if (!url) return '/default-avatar.png'
  const sep = url.includes('?') ? '&' : '?'
  return `${url}${sep}t=${avatarBust.value}`
})

const onSelect = (f: any) => {
  const raw = f.raw
  if (!raw || !raw.type?.startsWith('image/')) { ElMessage.error('请选择图片文件'); return }
  if (raw.size > 2 * 1024 * 1024) { ElMessage.error('头像大小不能超过2MB'); return }
  file.value = raw
  upload()
}

const upload = async () => {
  if (!file.value) return
  uploading.value = true
  try {
    const res = await uploadAvatar(file.value)
    form.value.avatar_url = res.avatar_url
    avatarBust.value++
  } catch (e: any) {
    ElMessage.error(e.message || '上传失败')
  } finally {
    uploading.value = false
  }
}

const close = () => { visible.value = false }

const save = async () => {
  saving.value = true
  try {
    const res = await updateUserProfile(form.value)
    ElMessage.success('保存成功')
    emit('saved', res)
    try { window.dispatchEvent(new CustomEvent('profile-updated', { detail: res.profile })) } catch {}
    visible.value = false
  } catch (e: any) {
    ElMessage.error(e.message || '保存失败')
  } finally { saving.value = false }
}
</script>

<style scoped>
.avatar-upload-section { display: flex; align-items: center; gap: 20px; }
.avatar-preview-large { flex-shrink: 0; }
.upload-actions { flex: 1; display: flex; flex-direction: column; gap: 10px; }
.selected-file-info { font-size: 14px; color: #606266; }
</style>