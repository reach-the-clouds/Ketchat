<template>
  <div class="post-feed">
    <!-- 发布动态 -->
    <el-card class="publish-card" shadow="hover">
      <div class="publish-area">
        <el-input
          v-model="newPostContent"
          type="textarea"
          :rows="3"
          placeholder="分享新鲜事..."
          maxlength="500"
          show-word-limit
        />
        <div class="publish-actions">
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :show-file-list="false"
            :on-change="handleImageSelect"
            accept="image/*"
          >
            <el-button :icon="Picture" text>添加图片</el-button>
          </el-upload>
          
          <div class="right-actions">
            <el-select v-model="newPostVisibility" style="width: 120px;">
              <el-option label="公开" value="public" />
              <el-option label="仅好友" value="friends" />
              <el-option label="私密" value="private" />
            </el-select>
            <el-button 
              type="primary" 
              :loading="publishing"
              :disabled="!newPostContent.trim()"
              @click="publishPost"
            >
              发布
            </el-button>
          </div>
        </div>
        
        <!-- 图片预览 -->
        <div v-if="selectedImage" class="image-preview">
          <img :src="selectedImage.url" alt="preview" />
          <el-button 
            :icon="Close" 
            circle 
            size="small"
            @click="removeImage"
          />
          
        </div>
      </div>
    </el-card>

    <!-- 切换Tab -->
    <el-card class="tabs-card" shadow="never">
      <el-tabs v-model="activeTab" @tab-change="loadPosts">
        <el-tab-pane label="文章" name="all">
          <template #label>
            <span><el-icon><Promotion /></el-icon> 文章</span>
          </template>
        </el-tab-pane>
        <el-tab-pane label="好友" name="timeline">
          <template #label>
            <span><el-icon><User /></el-icon> 好友</span>
          </template>
        </el-tab-pane>
        <el-tab-pane label="我的" name="mine">
          <template #label>
            <span><el-icon><Edit /></el-icon> 我的</span>
          </template>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 动态列表 -->
    <div v-loading="loading" class="posts-list">
      <PostItem
        v-for="post in posts"
        :key="post.id"
        :post="post"
        @like="handleLike"
        @unlike="handleUnlike"
        @comment="handleComment"
        @delete="handleDelete"
      />
      
      <el-empty v-if="!loading && posts.length === 0" description="暂无动态" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Picture, Close, Promotion, User, Edit } from '@element-plus/icons-vue'
import { getPosts, getTimeline, getMyPosts, createPost, likePost, unlikePost, deletePost, uploadImage } from '@/api/social'
import type { Post } from '@/api/social'
import PostItem from './PostItem.vue'

const posts = ref<Post[]>([])
const loading = ref(false)
const publishing = ref(false)
const activeTab = ref('all')

// 发布动态
const newPostContent = ref('')
const newPostVisibility = ref<'public' | 'friends' | 'private'>('public')
const selectedImage = ref<{ file: File, url: string } | null>(null)
const tagSuggestions = ref<Array<any>>([])
const uploadRef = ref()

const handleImageSelect = (file: any) => {
  selectedImage.value = {
    file: file.raw,
    url: URL.createObjectURL(file.raw)
  }
  tagSuggestions.value = []
}

const removeImage = () => {
  selectedImage.value = null
  if (uploadRef.value) {
    uploadRef.value.clearFiles()
  }
  tagSuggestions.value = []
}

const publishPost = async () => {
  if (!newPostContent.value.trim()) return
  
  publishing.value = true
  try {
    // 如果有图片，先上传图片获取media_metadata_id
    let mediaId = null
    if (selectedImage.value) {
      try {
        const uploadResponse = await uploadImage(selectedImage.value.file)
        mediaId = uploadResponse.media_metadata_id
      } catch (uploadError: any) {
        ElMessage.error(uploadError.message || '图片上传失败')
        publishing.value = false
        return
      }
    }
    
    let contentText = newPostContent.value

    const newPost = await createPost({
      content: contentText,
      visibility: newPostVisibility.value,
      media_metadata_id: mediaId
    })
    
    ElMessage.success('发布成功！')
    
    // 将新发布的动态添加到列表顶部
    if (newPost) {
      posts.value.unshift(newPost)
    }
    
    // 清空输入
    newPostContent.value = ''
    removeImage()
    tagSuggestions.value = []
    
    // 如果当前不在"我的"标签页，可以刷新列表
    if (activeTab.value !== 'mine') {
      // 新动态已添加到顶部，不需要重新加载
      // loadPosts()
    }
  } catch (error: any) {
    ElMessage.error(error.message || '发布失败')
  } finally {
    publishing.value = false
  }
}

// 加载动态
const loadPosts = async () => {
  loading.value = true
  try {
    let result
    if (activeTab.value === 'timeline') {
      result = await getTimeline()
    } else if (activeTab.value === 'mine') {
      result = await getMyPosts()
    } else {
      result = await getPosts()
    }
    posts.value = result || []
  } catch (error: any) {
    ElMessage.error(error.message || '加载失败')
  } finally {
    loading.value = false
  }
}

// 点赞/取消点赞
const handleLike = async (postId: number) => {
  try {
    await likePost(postId)
    const post = posts.value.find(p => p.id === postId)
    if (post) {
      post.is_liked = true
      post.likes_count++
    }
    ElMessage.success('点赞成功')
  } catch (error: any) {
    ElMessage.error(error.message || '点赞失败')
  }
}

const handleUnlike = async (postId: number) => {
  try {
    await unlikePost(postId)
    const post = posts.value.find(p => p.id === postId)
    if (post) {
      post.is_liked = false
      post.likes_count--
    }
  } catch (error: any) {
    ElMessage.error(error.message || '取消点赞失败')
  }
}

// 评论
const handleComment = (postId: number) => {
  // 打开评论对话框
  const post = posts.value.find(p => p.id === postId)
  if (post) {
    post.comments_count++
  }
}

// 删除动态
const handleDelete = async (postId: number) => {
  try {
    await deletePost(postId)
    posts.value = posts.value.filter(p => p.id !== postId)
    ElMessage.success('删除成功')
  } catch (error: any) {
    ElMessage.error(error.message || '删除失败')
  }
}

onMounted(() => {
  loadPosts()
  const onUserUpdated = (e: any) => {
    try {
      const d = e?.detail || {}
      const uid = d.user_id
      const avatar = d.avatar_url
      const nick = d.nickname
      if (posts.value && posts.value.length > 0) {
        for (const p of posts.value as any[]) {
          if (p.user && p.user.id === uid) {
            if (avatar) p.user.avatar_url = avatar
            if (nick) p.user.nickname = nick
          }
          if (Array.isArray(p.recent_comments)) {
            for (const c of p.recent_comments) {
              if (c.user && c.user.id === uid) {
                if (avatar) c.user.avatar_url = avatar
                if (nick) c.user.nickname = nick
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
.post-feed {
  max-width: 100%;
}

.publish-card {
  margin-bottom: 20px;
}

.publish-area {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.publish-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.right-actions {
  display: flex;
  gap: 10px;
  align-items: center;
}

.image-preview {
  position: relative;
  display: inline-block;
}

.image-preview img {
  max-width: 200px;
  max-height: 200px;
  border-radius: 8px;
}

.image-preview .el-button {
  position: absolute;
  top: -8px;
  right: -8px;
}



.tabs-card {
  margin-bottom: 20px;
}

.tabs-card :deep(.el-card__body) {
  padding: 0;
}

.tabs-card :deep(.el-tabs__header) {
  margin: 0;
  padding: 0 20px;
}

.tabs-card :deep(.el-tabs__nav-wrap) {
  padding: 10px 0;
}

.posts-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
</style>

