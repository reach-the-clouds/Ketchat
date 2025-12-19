<template>
  <el-card class="post-item" shadow="hover">
    <!-- 用户信息头部 -->
    <div class="post-header">
      <div class="user-info">
        <el-avatar :size="40" :src="post.user.avatar_url || '/default-avatar.png'" />
        <div class="user-details">
          <div class="username">{{ post.user.nickname || post.user.username }}</div>
          <div class="post-time">{{ formatTime(post.created_at) }}</div>
        </div>
      </div>
      
      <el-dropdown v-if="isMyPost" trigger="click">
        <el-button :icon="MoreFilled" circle text />
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item @click="openEdit">
              <el-icon><Edit /></el-icon> 编辑
            </el-dropdown-item>
            <el-dropdown-item @click="handleDelete">
              <el-icon><Delete /></el-icon> 删除
            </el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>

    <!-- 动态内容 -->
    <div class="post-content">
      {{ post.content }}
    </div>

    <!-- 图片（如果有） -->
    <div v-if="post.media_metadata_id" class="post-images">
      <el-image 
        :src="post.media_url || ''" 
        fit="cover"
        lazy
      >
        <template #error>
          <div class="image-error">图片加载失败</div>
        </template>
      </el-image>
      
    </div>

    <!-- 互动统计 -->
    <div class="post-stats">
      <span><el-icon><Star /></el-icon> {{ post.likes_count }} 点赞</span>
      <span><el-icon><ChatDotRound /></el-icon> {{ post.comments_count }} 评论</span>
    </div>

    <!-- 操作按钮 -->
    <div class="post-actions">
      <el-button 
        :type="post.is_liked ? 'primary' : ''" 
        :icon="post.is_liked ? StarFilled : Star"
        text
        @click="toggleLike"
      >
        {{ post.is_liked ? '已赞' : '点赞' }}
      </el-button>
      <el-button :icon="ChatDotRound" text @click="showComments">
        评论
      </el-button>
      <el-button :icon="Share" text>
        分享
      </el-button>
    </div>

    <!-- 评论区域 -->
    <div v-if="post.comments_count > 0 || showCommentSection" class="comments-section">
      <div class="comments-header">
        <span class="comments-title">评论 ({{ post.comments_count }})</span>
        <el-button 
          type="primary" 
          text 
          size="small"
          @click="toggleComments"
        >
          {{ showAllComments ? '收起评论' : '展开评论' }}
        </el-button>
      </div>

      <!-- 评论列表 -->
      <transition name="el-fade-in">
        <div v-show="showAllComments" class="comments-list-wrapper">
          <div v-loading="loadingComments" class="comments-list">
            <!-- 评论项 -->
            <div 
              v-for="comment in comments" 
              :key="comment.id"
              class="comment-item-full"
            >
              <el-avatar 
                :size="36" 
                :src="comment.user.avatar_url || '/default-avatar.png'" 
                class="comment-avatar"
              />
              <div class="comment-body">
                <div class="comment-header-line">
                  <span class="comment-username">
                    {{ comment.user.nickname || comment.user.username }}
                  </span>
                  <span class="comment-time">{{ formatTime(comment.created_at) }}</span>
                </div>
                <div class="comment-text">{{ comment.content }}</div>
              </div>
            </div>
            
            <el-empty 
              v-if="!loadingComments && comments.length === 0" 
              description="暂无评论，快来抢沙发吧~" 
              :image-size="80"
            />
          </div>
        </div>
      </transition>
    </div>

    <!-- 快速评论输入框 -->
    <div class="quick-comment-input">
      <el-input
        v-model="quickCommentText"
        placeholder="写下你的评论..."
        size="small"
        @keyup.enter="submitQuickComment"
      >
        <template #append>
          <el-button 
            :icon="Position" 
            @click="submitQuickComment"
            :loading="quickCommenting"
            :disabled="!quickCommentText.trim()"
          >
            发送
          </el-button>
        </template>
      </el-input>
    </div>
    <el-dialog v-model="editDialogVisible" title="编辑动态" width="600px">
      <div class="edit-form">
        <el-input v-model="editForm.content" type="textarea" :rows="5" placeholder="编辑内容" maxlength="500" show-word-limit />
        <div class="edit-actions">
          <el-upload :auto-upload="false" :show-file-list="false" :on-change="onEditImageSelect" accept="image/*">
            <el-button text>更换图片</el-button>
          </el-upload>
          <el-select v-model="editForm.visibility" style="width: 140px;">
            <el-option label="公开" value="public" />
            <el-option label="仅好友" value="friends" />
            <el-option label="私密" value="private" />
          </el-select>
          <el-button type="warning" plain :disabled="!canRemoveImage" @click="removeEditImage">移除图片</el-button>
        </div>
        <div v-if="editImagePreview" class="edit-image-preview">
          <img :src="editImagePreview" alt="preview" />
        </div>
      </div>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="editing" @click="submitEdit">保存</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  MoreFilled, Edit, Delete, Star, StarFilled, 
  ChatDotRound, Share, Position 
} from '@element-plus/icons-vue'
import type { Post, Comment } from '@/api/social'
import { getPostComments, commentPost, updatePost, uploadImage } from '@/api/social'

const props = defineProps<{
  post: Post
}>()

const emit = defineEmits<{
  like: [postId: number]
  unlike: [postId: number]
  comment: [postId: number]
  delete: [postId: number]
}>()

// 评论相关状态
const comments = ref<Comment[]>([])
const showAllComments = ref(false)
const showCommentSection = ref(false)
const loadingComments = ref(false)
const quickCommentText = ref('')
const quickCommenting = ref(false)
 
const editDialogVisible = ref(false)
const editing = ref(false)
const editForm = ref<{ content: string; visibility: 'public' | 'friends' | 'private'; removeImage: boolean; newImageFile: File | null }>({ content: '', visibility: 'public', removeImage: false, newImageFile: null })
const editImagePreview = ref<string | null>(null)


// 判断是否是自己的动态
const isMyPost = computed(() => {
  const currentUser = localStorage.getItem('user')
  if (currentUser) {
    const user = JSON.parse(currentUser)
    return user.id === props.post.user.id
  }
  return false
})

// 格式化时间
const formatTime = (time: string) => {
  const now = new Date()
  const postTime = new Date(time)
  const diff = now.getTime() - postTime.getTime()
  
  const minutes = Math.floor(diff / 60000)
  const hours = Math.floor(diff / 3600000)
  const days = Math.floor(diff / 86400000)
  
  if (minutes < 1) return '刚刚'
  if (minutes < 60) return `${minutes}分钟前`
  if (hours < 24) return `${hours}小时前`
  if (days < 7) return `${days}天前`
  
  return postTime.toLocaleDateString()
}

// 切换点赞
const toggleLike = () => {
  if (props.post.is_liked) {
    emit('unlike', props.post.id)
  } else {
    emit('like', props.post.id)
  }
}

// 展开/收起评论
const toggleComments = async () => {
  showAllComments.value = !showAllComments.value
  if (showAllComments.value && comments.value.length === 0) {
    await loadComments()
  }
}

// 加载评论列表
const loadComments = async () => {
  loadingComments.value = true
  try {
    const data = await getPostComments(props.post.id)
    comments.value = data || []
  } catch (error: any) {
    ElMessage.error(error.message || '加载评论失败')
  } finally {
    loadingComments.value = false
  }
}

// 快速评论
const submitQuickComment = async () => {
  if (!quickCommentText.value.trim() || quickCommenting.value) return
  
  quickCommenting.value = true
  try {
    await commentPost(props.post.id, quickCommentText.value.trim())
    ElMessage.success('评论成功！')
    quickCommentText.value = ''
    
    // 刷新评论列表
    await loadComments()
    showCommentSection.value = true
    showAllComments.value = true
    
    // 更新动态的评论数
    props.post.comments_count++
    emit('comment', props.post.id)
  } catch (error: any) {
    ElMessage.error(error.message || '评论失败')
  } finally {
    quickCommenting.value = false
  }
}

// 显示评论（兼容旧的点击"评论"按钮）
const showComments = async () => {
  showCommentSection.value = true
  showAllComments.value = true
  if (comments.value.length === 0) {
    await loadComments()
  }
}

const openEdit = () => {
  editForm.value.content = props.post.content || ''
  editForm.value.visibility = props.post.visibility
  editForm.value.removeImage = false
  editForm.value.newImageFile = null
  editImagePreview.value = null
  editDialogVisible.value = true
}

const onEditImageSelect = (file: any) => {
  editForm.value.newImageFile = file.raw
  editImagePreview.value = URL.createObjectURL(file.raw)
  editForm.value.removeImage = false
}

const removeEditImage = () => {
  editForm.value.newImageFile = null
  editImagePreview.value = null
  editForm.value.removeImage = true
}

const canRemoveImage = computed(() => !!props.post.media_metadata_id || !!editForm.value.newImageFile)

const submitEdit = async () => {
  if (editing.value) return
  editing.value = true
  try {
    let mediaId: number | null | undefined = undefined
    if (editForm.value.newImageFile) {
      const resp = await uploadImage(editForm.value.newImageFile)
      mediaId = resp.media_metadata_id
    } else if (editForm.value.removeImage) {
      mediaId = null
    }
    const payload: any = { content: editForm.value.content, visibility: editForm.value.visibility }
    if (mediaId !== undefined) payload.media_metadata_id = mediaId
    const updated: any = await updatePost(props.post.id, payload)
    if (updated) {
      props.post.content = updated.content
      props.post.visibility = updated.visibility
      props.post.media_metadata_id = updated.media_metadata_id
      props.post.media_url = updated.media_url
    }
    ElMessage.success('已保存')
    editDialogVisible.value = false
  } catch (error: any) {
    ElMessage.error(error.message || '保存失败')
  } finally {
    editing.value = false
  }
}
// 评论成功回调（兼容）
const handleCommented = () => {
  loadComments()
  emit('comment', props.post.id)
}

 

// 删除动态
const handleDelete = () => {
  ElMessageBox.confirm(
    '确定要删除这条动态吗？',
    '确认删除',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(() => {
    emit('delete', props.post.id)
  }).catch(() => {})
}
</script>

<style scoped>
.post-item {
  margin-bottom: 16px;
}

.post-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.user-details {
  display: flex;
  flex-direction: column;
}

.username {
  font-weight: 600;
  font-size: 15px;
  color: #303133;
}

.post-time {
  font-size: 12px;
  color: #909399;
}

.post-content {
  margin-bottom: 12px;
  font-size: 14px;
  line-height: 1.6;
  color: #606266;
  white-space: pre-wrap;
  word-break: break-word;
}

.post-images {
  margin-bottom: 12px;
}

.post-images .el-image {
  max-width: 100%;
  max-height: 500px;
  border-radius: 8px;
}

.image-error {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 200px;
  background-color: #f5f7fa;
  color: #909399;
  border-radius: 8px;
}



.post-stats {
  display: flex;
  gap: 20px;
  padding: 12px 0;
  border-top: 1px solid #f0f0f0;
  border-bottom: 1px solid #f0f0f0;
  font-size: 13px;
  color: #909399;
}

.post-stats span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.post-actions {
  display: flex;
  justify-content: space-around;
  padding: 8px 0;
}

/* ===== 评论区域样式 ===== */
.comments-section {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #f0f0f0;
}

.comments-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.comments-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.comments-list-wrapper {
  margin-bottom: 12px;
}

.comments-list {
  max-height: 400px;
  overflow-y: auto;
  padding: 8px 0;
}

.comment-item-full {
  display: flex;
  gap: 12px;
  padding: 12px;
  margin-bottom: 8px;
  background: #f8f9fa;
  border-radius: 8px;
  transition: background-color 0.3s ease;
}

.comment-item-full:hover {
  background: #f0f2f5;
}

.comment-avatar {
  flex-shrink: 0;
}

.comment-body {
  flex: 1;
  min-width: 0;
}

.comment-header-line {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.comment-username {
  font-size: 14px;
  font-weight: 600;
  color: #409EFF;
}

.comment-time {
  font-size: 12px;
  color: #909399;
}

.comment-text {
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
  word-break: break-word;
  white-space: pre-wrap;
}

/* 快速评论输入框 */
.quick-comment-input {
  margin-top: 12px;
}

.quick-comment-input :deep(.el-input-group__append) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  padding: 0;
}

.quick-comment-input :deep(.el-input-group__append .el-button) {
  color: white;
  border: none;
  background: transparent;
  margin: 0;
}

.quick-comment-input :deep(.el-input-group__append .el-button:hover) {
  background: rgba(255, 255, 255, 0.2);
}

/* 滚动条样式 */
.comments-list::-webkit-scrollbar {
  width: 6px;
}

.comments-list::-webkit-scrollbar-track {
  background: transparent;
}

.comments-list::-webkit-scrollbar-thumb {
  background: #dcdfe6;
  border-radius: 3px;
}

.comments-list::-webkit-scrollbar-thumb:hover {
  background: #c0c4cc;
}
</style>
