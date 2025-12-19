<template>
  <div class="comment-list">
    <!-- 评论输入框 -->
    <div class="comment-input">
      <el-input
        v-model="newComment"
        type="textarea"
        :rows="3"
        placeholder="写下你的评论..."
        maxlength="200"
        show-word-limit
      />
      <el-button 
        type="primary" 
        :loading="commenting"
        :disabled="!newComment.trim()"
        @click="submitComment"
      >
        发表评论
      </el-button>
    </div>

    <!-- 评论列表 -->
    <div v-loading="loading" class="comments">
      <div 
        v-for="comment in comments" 
        :key="comment.id"
        class="comment-item"
      >
        <el-avatar 
          :size="32" 
          :src="comment.user.avatar_url || '/default-avatar.png'" 
        />
        <div class="comment-content">
          <div class="comment-header">
            <span class="comment-username">
              {{ comment.user.nickname || comment.user.username }}
            </span>
            <span class="comment-time">{{ formatTime(comment.created_at) }}</span>
          </div>
          <div class="comment-text">{{ comment.content }}</div>
          
          <!-- 回复按钮 -->
          <div class="comment-actions">
            <el-button 
              type="primary" 
              text 
              size="small"
              @click="replyTo(comment)"
            >
              回复
            </el-button>
            <el-button 
              v-if="isMyComment(comment)"
              type="danger" 
              text 
              size="small"
              @click="deleteComment(comment.id)"
            >
              删除
            </el-button>
          </div>

          <!-- 回复列表 -->
          <div v-if="comment.replies_count > 0" class="replies">
            <div 
              v-for="reply in comment.replies" 
              :key="reply.id"
              class="reply-item"
            >
              <span class="reply-user">
                {{ reply.user.nickname || reply.user.username }}:
              </span>
              <span class="reply-content">{{ reply.content }}</span>
            </div>
            <el-button 
              v-if="!comment.showAllReplies && comment.replies_count > 3"
              type="primary" 
              text 
              size="small"
              @click="loadReplies(comment)"
            >
              查看全部{{ comment.replies_count }}条回复
            </el-button>
          </div>
        </div>
      </div>

      <el-empty v-if="!loading && comments.length === 0" description="暂无评论" />
    </div>

    <!-- 回复对话框 -->
    <el-dialog
      v-model="replyDialogVisible"
      title="回复评论"
      width="500px"
      :append-to-body="true"
    >
      <div v-if="replyingTo" class="replying-to">
        <div class="original-comment">
          <strong>{{ replyingTo.user.nickname || replyingTo.user.username }}:</strong>
          {{ replyingTo.content }}
        </div>
      </div>
      <el-input
        v-model="replyContent"
        type="textarea"
        :rows="4"
        placeholder="写下你的回复..."
        maxlength="200"
        show-word-limit
      />
      <template #footer>
        <el-button @click="replyDialogVisible = false">取消</el-button>
        <el-button 
          type="primary" 
          :loading="replying"
          :disabled="!replyContent.trim()"
          @click="submitReply"
        >
          发送
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getPostComments, commentPost, deleteComment as deleteCommentAPI, getCommentReplies } from '@/api/social'
import type { Comment } from '@/api/social'

const props = defineProps<{
  postId: number
}>()

const emit = defineEmits<{
  commented: []
}>()

const comments = ref<any[]>([])
const loading = ref(false)
const commenting = ref(false)
const newComment = ref('')

// 回复相关
const replyDialogVisible = ref(false)
const replyingTo = ref<Comment | null>(null)
const replyContent = ref('')
const replying = ref(false)

// 加载评论
const loadComments = async () => {
  loading.value = true
  try {
    const data = await getPostComments(props.postId)
    comments.value = data || []
  } catch (error: any) {
    ElMessage.error(error.message || '加载评论失败')
  } finally {
    loading.value = false
  }
}

// 发表评论
const submitComment = async () => {
  if (!newComment.value.trim()) return
  
  commenting.value = true
  try {
    await commentPost(props.postId, newComment.value)
    ElMessage.success('评论成功！')
    newComment.value = ''
    loadComments()
    emit('commented')
  } catch (error: any) {
    ElMessage.error(error.message || '评论失败')
  } finally {
    commenting.value = false
  }
}

// 回复评论
const replyTo = (comment: Comment) => {
  replyingTo.value = comment
  replyContent.value = ''
  replyDialogVisible.value = true
}

// 提交回复
const submitReply = async () => {
  if (!replyContent.value.trim() || !replyingTo.value) return
  
  replying.value = true
  try {
    await commentPost(props.postId, replyContent.value, replyingTo.value.id)
    ElMessage.success('回复成功！')
    replyDialogVisible.value = false
    replyContent.value = ''
    replyingTo.value = null
    loadComments()
    emit('commented')
  } catch (error: any) {
    ElMessage.error(error.message || '回复失败')
  } finally {
    replying.value = false
  }
}

// 加载回复
const loadReplies = async (comment: any) => {
  try {
    const data = await getCommentReplies(comment.id)
    comment.replies = data || []
    comment.showAllReplies = true
  } catch (error: any) {
    ElMessage.error(error.message || '加载回复失败')
  }
}

// 删除评论
const deleteComment = async (commentId: number) => {
  try {
    await deleteCommentAPI(commentId)
    ElMessage.success('删除成功')
    loadComments()
  } catch (error: any) {
    ElMessage.error(error.message || '删除失败')
  }
}

// 判断是否是自己的评论
const isMyComment = (comment: Comment) => {
  const currentUser = localStorage.getItem('user')
  if (currentUser) {
    const user = JSON.parse(currentUser)
    return user.id === comment.user.id
  }
  return false
}

// 格式化时间
const formatTime = (time: string) => {
  const now = new Date()
  const commentTime = new Date(time)
  const diff = now.getTime() - commentTime.getTime()
  
  const minutes = Math.floor(diff / 60000)
  const hours = Math.floor(diff / 3600000)
  const days = Math.floor(diff / 86400000)
  
  if (minutes < 1) return '刚刚'
  if (minutes < 60) return `${minutes}分钟前`
  if (hours < 24) return `${hours}小时前`
  if (days < 7) return `${days}天前`
  
  return commentTime.toLocaleDateString()
}

onMounted(() => {
  loadComments()
  const onUserUpdated = (e: any) => {
    try {
      const d = e?.detail || {}
      const uid = d.user_id
      const avatar = d.avatar_url
      const nick = d.nickname
      if (comments.value && comments.value.length > 0) {
        for (const c of comments.value as any[]) {
          if (c.user && c.user.id === uid) {
            if (avatar) c.user.avatar_url = avatar
            if (nick) c.user.nickname = nick
          }
          if (Array.isArray(c.replies)) {
            for (const r of c.replies) {
              if (r.user && r.user.id === uid) {
                if (avatar) r.user.avatar_url = avatar
                if (nick) r.user.nickname = nick
              }
            }
          }
        }
      }
    } catch {}
  }
  try { window.addEventListener('user-updated', onUserUpdated as any) } catch {}
})
</script>

<style scoped>
.comment-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.comment-input {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.comment-input .el-button {
  align-self: flex-end;
}

.comments {
  display: flex;
  flex-direction: column;
  gap: 16px;
  max-height: 500px;
  overflow-y: auto;
}

.comment-item {
  display: flex;
  gap: 12px;
}

.comment-content {
  flex: 1;
}

.comment-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.comment-username {
  font-weight: 600;
  font-size: 14px;
  color: #303133;
}

.comment-time {
  font-size: 12px;
  color: #909399;
}

.comment-text {
  font-size: 14px;
  color: #606266;
  line-height: 1.5;
  margin-bottom: 8px;
}

.comment-actions {
  display: flex;
  gap: 12px;
}

.replies {
  margin-top: 12px;
  padding-left: 12px;
  border-left: 2px solid #f0f0f0;
}

.reply-item {
  margin-bottom: 8px;
  font-size: 13px;
}

.reply-user {
  font-weight: 600;
  color: #409EFF;
  margin-right: 4px;
}

.reply-content {
  color: #606266;
}

.replying-to {
  margin-bottom: 16px;
}

.original-comment {
  padding: 12px;
  background-color: #f5f7fa;
  border-radius: 4px;
  font-size: 13px;
  color: #606266;
}
</style>


