<template>
  <div class="news-management">
    <div class="header-row">
      <h2 class="module-title">新闻管理</h2>
      <div class="header-actions">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索新闻标题或作者"
          style="width: 300px"
          clearable
          @keyup.enter="handleSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-select v-model="filterCategory" placeholder="分类筛选" clearable @change="loadNews">
          <el-option label="全部" value="" />
          <el-option label="科技" value="tech" />
          <el-option label="科学" value="science" />
          <el-option label="人工智能" value="ai" />
          <el-option label="其他" value="other" />
        </el-select>
        <el-button type="danger" @click="clearExpired">清除过期新闻</el-button>
        <el-button type="primary" @click="createDialogVisible = true">创建新闻</el-button>
      </div>
    </div>

    <!-- 新闻表格 -->
    <el-table 
      :data="newsList" 
      v-loading="loading" 
      style="width: 100%"
      @selection-change="handleSelectionChange"
    >
      <el-table-column type="selection" width="55" />
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="title" label="标题" min-width="250" show-overflow-tooltip />
      <el-table-column prop="author" label="作者" width="120" />
      <el-table-column label="分类" width="100">
        <template #default="{ row }">
          <el-tag :type="getCategoryType(row.category)">
            {{ categoryMap[row.category] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="views_count" label="浏览量" width="100" />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.is_expired ? 'info' : 'success'">
            {{ row.is_expired ? '已过期' : '有效' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="180">
        <template #default="{ row }">
          {{ formatDateTime(row.created_at) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="viewNews(row)">查看</el-button>
          <el-button size="small" type="danger" @click="deleteNews(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 批量操作 -->
    <div class="batch-actions" v-if="selectedNews.length > 0">
      <span>已选择 {{ selectedNews.length }} 条</span>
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
        @size-change="loadNews"
        @current-change="loadNews"
      />
    </div>

    <!-- 创建新闻对话框 -->
    <el-dialog v-model="createDialogVisible" title="创建新闻" width="700px">
      <el-form :model="newsForm" label-width="100px">
        <el-form-item label="标题" required>
          <el-input v-model="newsForm.title" placeholder="请输入新闻标题" />
        </el-form-item>
        <el-form-item label="内容" required>
          <el-input 
            v-model="newsForm.content" 
            type="textarea" 
            :rows="6"
            placeholder="请输入新闻内容"
          />
        </el-form-item>
        <el-form-item label="来源链接">
          <el-input v-model="newsForm.source_url" placeholder="https://..." />
        </el-form-item>
        <el-form-item label="分类" required>
          <el-select v-model="newsForm.category" placeholder="请选择分类">
            <el-option label="科技" value="tech" />
            <el-option label="科学" value="science" />
            <el-option label="人工智能" value="ai" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
        <el-form-item label="作者">
          <el-input v-model="newsForm.author" placeholder="请输入作者" />
        </el-form-item>
        <el-form-item label="封面图片">
          <el-input v-model="newsForm.cover_image" placeholder="图片URL" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleCreateNews" :loading="submitting">创建</el-button>
      </template>
    </el-dialog>

    <!-- 新闻详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="新闻详情" width="700px">
      <div v-if="selectedNewsItem" class="news-detail">
        <h3>{{ selectedNewsItem.title }}</h3>
        <div class="news-meta">
          <span>作者: {{ selectedNewsItem.author || '未知' }}</span>
          <span>分类: {{ categoryMap[selectedNewsItem.category] }}</span>
          <span>浏览量: {{ selectedNewsItem.views_count }}</span>
          <span>发布时间: {{ formatDateTime(selectedNewsItem.created_at) }}</span>
        </div>
        <div class="news-content">
          {{ selectedNewsItem.content }}
        </div>
        <div v-if="selectedNewsItem.source_url" class="news-source">
          <a :href="selectedNewsItem.source_url" target="_blank">查看原文 →</a>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { 
  getAdminNews, 
  createAdminNews, 
  deleteAdminNews, 
  batchDeleteNews, 
  clearExpiredNews 
} from '@/api/admin'
import type { AdminNews } from '@/api/admin'

const newsList = ref<AdminNews[]>([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const searchKeyword = ref('')
const filterCategory = ref('')
const selectedNews = ref<AdminNews[]>([])
const createDialogVisible = ref(false)
const detailDialogVisible = ref(false)
const selectedNewsItem = ref<AdminNews | null>(null)
const submitting = ref(false)

const newsForm = ref<{
  title: string
  content: string
  source_url: string
  category: 'tech' | 'science' | 'ai' | 'other'
  author: string
  cover_image: string
}>({
  title: '',
  content: '',
  source_url: '',
  category: 'tech',
  author: '',
  cover_image: '',
})

const categoryMap: Record<string, string> = {
  tech: '科技',
  science: '科学',
  ai: '人工智能',
  other: '其他',
}

const getCategoryType = (category: string): string => {
  const typeMap: Record<string, string> = {
    tech: 'primary',
    science: 'success',
    ai: 'warning',
    other: 'info',
  }
  return typeMap[category] || 'info'
}

const formatDateTime = (dateStr: string) => {
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const loadNews = async () => {
  loading.value = true
  try {
    const params: any = {
      page: currentPage.value,
      page_size: pageSize.value,
    }
    
    if (searchKeyword.value) {
      params.search = searchKeyword.value
    }
    if (filterCategory.value) {
      params.category = filterCategory.value
    }
    
    const data = await getAdminNews(params)
    newsList.value = data.results
    total.value = data.count
  } catch (error: any) {
    ElMessage.error(error.message || '加载新闻列表失败')
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  currentPage.value = 1
  loadNews()
}

const handleSelectionChange = (selection: AdminNews[]) => {
  selectedNews.value = selection
}

const viewNews = (news: AdminNews) => {
  selectedNewsItem.value = news
  detailDialogVisible.value = true
}

const deleteNews = async (news: AdminNews) => {
  try {
    await ElMessageBox.confirm(`确定要删除新闻「${news.title}」吗？`, '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    
    await deleteAdminNews(news.id)
    ElMessage.success('删除成功')
    loadNews()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
    }
  }
}

const batchDelete = async () => {
  try {
    await ElMessageBox.confirm(`确定要删除选中的 ${selectedNews.value.length} 条新闻吗？`, '确认批量删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    
    const ids = selectedNews.value.map(n => n.id)
    const result = await batchDeleteNews(ids)
    ElMessage.success(result.message)
    loadNews()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '批量删除失败')
    }
  }
}

const clearExpired = async () => {
  try {
    await ElMessageBox.confirm('确定要清除所有过期新闻吗？', '确认清除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    
    const result = await clearExpiredNews()
    ElMessage.success(result.message)
    loadNews()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '清除失败')
    }
  }
}

const handleCreateNews = async () => {
  if (!newsForm.value.title || !newsForm.value.content) {
    ElMessage.warning('请填写标题和内容')
    return
  }
  
  submitting.value = true
  try {
    await createAdminNews(newsForm.value)
    ElMessage.success('创建成功')
    createDialogVisible.value = false
    // 重置表单
    newsForm.value = {
      title: '',
      content: '',
      source_url: '',
      category: 'tech',
      author: '',
      cover_image: '',
    }
    loadNews()
  } catch (error: any) {
    ElMessage.error(error.message || '创建失败')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadNews()
})
</script>

<style scoped>
.news-management {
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

.news-detail h3 {
  margin: 0 0 16px 0;
  font-size: 20px;
  font-weight: 600;
  color: #1a1a1a;
}

.news-meta {
  display: flex;
  gap: 20px;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 8px;
  margin-bottom: 16px;
  font-size: 14px;
  color: #666;
}

.news-content {
  line-height: 1.8;
  color: #333;
  margin-bottom: 16px;
  white-space: pre-wrap;
}

.news-source {
  padding-top: 16px;
  border-top: 1px solid #eee;
}

.news-source a {
  color: #409eff;
  text-decoration: none;
}

.news-source a:hover {
  text-decoration: underline;
}
</style>

