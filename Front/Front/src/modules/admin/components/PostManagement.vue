<template>
  <div class="post-management">
    <div class="header-row">
      <h2 class="module-title">帖子管理</h2>
      <div class="header-actions">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索帖子内容或用户名"
          style="width: 300px"
          clearable
          @keyup.enter="handleSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-select v-model="filterVisibility" placeholder="可见性筛选" clearable @change="loadPosts">
          <el-option label="全部" value="" />
          <el-option label="公开" value="public" />
          <el-option label="仅好友" value="friends" />
          <el-option label="私密" value="private" />
        </el-select>
      </div>
    </div>

    <!-- 帖子表格 -->
    <el-table 
      :data="postsList" 
      v-loading="loading" 
      style="width: 100%"
      @selection-change="handleSelectionChange"
    >
      <el-table-column type="selection" width="55" />
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column label="用户" min-width="180">
        <template #default="{ row }">
          <div class="user-cell">
            <el-avatar :src="row.user.avatar_url" :size="32">
              {{ row.user.username[0].toUpperCase() }}
            </el-avatar>
            <div class="user-info">
              <div class="username">{{ row.user.username }}</div>
              <div class="nickname">{{ row.user.nickname || '-' }}</div>
            </div>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="content" label="内容" min-width="250" show-overflow-tooltip />
      <el-table-column label="可见性" width="100">
        <template #default="{ row }">
          <el-tag :type="getVisibilityType(row.visibility)">
            {{ visibilityMap[row.visibility] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="统计" width="150">
        <template #default="{ row }">
          <div class="stats-cell">
            <span>点赞 {{ row.likes_count }}</span>
            <span>评论 {{ row.comments_count }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="发布时间" width="180">
        <template #default="{ row }">
          {{ formatDateTime(row.created_at) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="danger" @click="deletePost(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 批量操作 -->
    <div class="batch-actions" v-if="selectedPosts.length > 0">
      <span>已选择 {{ selectedPosts.length }} 条</span>
      <el-button size="small" type="danger" @click="batchDelete">批量删除</el-button>
    </div>

    <!-- 分页 -->
    <div class="pagination-container">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :page-sizes="[10, 20, 50, 100]"
        :total="total"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="loadPosts"
        @current-change="loadPosts"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { getAdminPosts, deleteAdminPost, batchDeletePosts } from '@/api/admin'
import type { AdminPost } from '@/api/admin'

const postsList = ref<AdminPost[]>([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const searchKeyword = ref('')
const filterVisibility = ref('')
const selectedPosts = ref<AdminPost[]>([])

const visibilityMap: Record<string, string> = {
  public: '公开',
  friends: '仅好友',
  private: '私密',
}

const getVisibilityType = (visibility: string): string => {
  const typeMap: Record<string, string> = {
    public: 'success',
    friends: 'warning',
    private: 'info',
  }
  return typeMap[visibility] || 'info'
}

const formatDateTime = (dateStr: string) => {
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const loadPosts = async () => {
  loading.value = true
  try {
    const params: any = {
      page: currentPage.value,
      page_size: pageSize.value,
    }
    
    if (searchKeyword.value) {
      params.search = searchKeyword.value
    }
    if (filterVisibility.value) {
      params.visibility = filterVisibility.value
    }
    
    const data = await getAdminPosts(params)
    postsList.value = data.results
    total.value = data.count
  } catch (error: any) {
    ElMessage.error(error.message || '加载帖子列表失败')
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  currentPage.value = 1
  loadPosts()
}

const handleSelectionChange = (selection: AdminPost[]) => {
  selectedPosts.value = selection
}

const deletePost = async (post: AdminPost) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除用户 ${post.user.username} 的帖子吗？`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    
    await deleteAdminPost(post.id)
    ElMessage.success('删除成功')
    loadPosts()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
    }
  }
}

const batchDelete = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedPosts.value.length} 条帖子吗？`,
      '确认批量删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    
    const ids = selectedPosts.value.map(p => p.id)
    const result = await batchDeletePosts(ids)
    ElMessage.success(result.message)
    loadPosts()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '批量删除失败')
    }
  }
}

onMounted(() => {
  loadPosts()
})
</script>

<style scoped>
.post-management {
  width: 100%;
}

.header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.module-title {
  margin: 0;
  font-size: 24px;
  font-weight: 600;
  color: #1a1a1a;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.user-cell {
  display: flex;
  align-items: center;
  gap: 12px;
}

.user-info {
  flex: 1;
}

.username {
  font-weight: 500;
  color: #1a1a1a;
  margin-bottom: 2px;
}

.nickname {
  font-size: 12px;
  color: #999;
}

.stats-cell {
  display: flex;
  gap: 12px;
  font-size: 14px;
  color: #666;
}

.batch-actions {
  margin-top: 16px;
  padding: 12px 16px;
  background: #f8f9fa;
  border-radius: 8px;
  display: flex;
  align-items: center;
  gap: 12px;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}
</style>

