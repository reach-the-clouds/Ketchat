<template>
  <div class="discover-view">
    <!-- 顶部分类标签 -->
  <div class="category-tabs">
      <div
        v-for="cat in categories"
        :key="cat.value"
        :class="['category-tab', { active: currentCategory === cat.value }]"
        @click="handleCategoryChange(cat.value)"
      >
        <span class="tab-label">{{ cat.label }}</span>
      </div>
      <div style="margin-left:auto; display:flex; align-items:center; gap:12px;">
        <span v-if="lastUpdated" style="font-size:12px;color:#909399;">最近更新：{{ lastUpdated }}</span>
        <el-button size="small" type="danger" plain @click="handleExit">退出</el-button>
        <el-button size="small" @click="refresh" :disabled="loading">刷新</el-button>
        <el-button size="small" type="primary" plain @click="loadAll" :disabled="loading || !hasMore">加载全部</el-button>
      </div>
    </div>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-container">
      <el-icon class="is-loading" :size="40"><Loading /></el-icon>
      <p>加载中...</p>
    </div>

    <!-- 新闻列表 -->
    <div v-else-if="newsList.length > 0" class="news-grid">
      <!-- 热门新闻（大卡片） -->
      <div v-if="hotNews && currentCategory === 'all'" class="hot-news-card" @click="handleNewsClick(hotNews)">
        <div class="hot-badge">热门</div>
        <div v-if="hotNews.cover_image" class="hot-news-cover">
          <img :src="hotNews.cover_image" :alt="hotNews.title" />
        </div>
        <div class="hot-news-content">
          <h2 class="hot-news-title">{{ hotNews.title }}</h2>
          <p class="hot-news-preview">{{ hotNews.content_preview }}</p>
          <div class="hot-news-meta">
            <span class="category-tag">{{ getCategoryName(hotNews.category) }}</span>
            <span class="meta-item">
              <el-icon><View /></el-icon>
              {{ hotNews.views_count }}
            </span>
            <span class="meta-item">{{ formatTime(hotNews.created_at) }}</span>
          </div>
        </div>
      </div>

      <!-- 普通新闻卡片 -->
      <div
        v-for="news in displayNewsList"
        :key="news.id"
        :class="['news-card', { new: isNew(news.id) }]"
        @click="handleNewsClick(news)"
      >
        <div v-if="news.cover_image" class="news-cover">
          <img :src="news.cover_image" :alt="news.title" />
        </div>
        <div class="news-content">
          <h3 class="news-title">{{ news.title }}</h3>
          <p class="news-preview">{{ news.content_preview }}</p>
          <div class="news-meta">
            <span class="category-tag">{{ getCategoryName(news.category) }}</span>
            <span class="meta-item">
              <el-icon><View /></el-icon>
              {{ news.views_count }}
            </span>
            <span class="meta-item">{{ formatTime(news.created_at) }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 分类分页 -->
    <div v-if="!loading && currentCategory !== 'all' && totalCount > 0" class="pagination-bar">
      <el-pagination
        background
        layout="prev, pager, next"
        :current-page="page"
        :page-size="pageSize"
        :total="totalCount"
        @current-change="handlePageChange"
      />
    </div>

    <!-- 加载更多（仅全部分类显示） -->
    <div v-if="!loading && currentCategory === 'all' && newsList.length > 0" class="load-more">
      <el-button v-if="hasMore" type="primary" plain @click="loadMore">加载更多</el-button>
      <span v-else class="no-more">已无更多内容</span>
    </div>

    <!-- 空状态（仅当无数据且非加载中时显示） -->
    <div v-if="!loading && newsList.length === 0" class="empty-state">
      <el-icon :size="80" color="#c0c4cc"><DocumentDelete /></el-icon>
      <p>暂无新闻内容</p>
      <el-button type="primary" @click="loadNews">刷新</el-button>
    </div>

    <!-- 新闻详情对话框 -->
    <el-dialog
      v-model="newsDetailVisible"
      :title="selectedNews?.title"
      width="800px"
      class="news-dialog"
    >
      <div v-if="selectedNews" class="news-detail">
        <div class="news-detail-meta">
          <span class="category-tag large">{{ getCategoryName(selectedNews.category) }}</span>
          <span v-if="selectedNews.author" class="author">作者：{{ selectedNews.author }}</span>
          <span class="time">{{ formatFullTime(selectedNews.created_at) }}</span>
          <span class="views">
            <el-icon><View /></el-icon>
            {{ selectedNews.views_count }} 次浏览
          </span>
        </div>
        <div v-if="selectedNews.cover_image" class="news-detail-cover">
          <img :src="selectedNews.cover_image" :alt="selectedNews.title" />
        </div>
        <div class="news-detail-content" v-html="formatContent(selectedNews.content)"></div>
        <div v-if="selectedNews.source_url" class="news-source">
          <el-button type="primary" link @click="openSource(selectedNews.source_url)">
            查看原文 <el-icon><Link /></el-icon>
          </el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { Loading, View, DocumentDelete, Link } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { getNewsList, getNewsListWithCount, getNewsDetail, getHotNews, getCategoryName, getNewsCategories, type NewsListItem, type News } from '@/api/news'
import { useRouter } from 'vue-router'

const loading = ref(false)
const newsList = ref<NewsListItem[]>([])
const hotNews = ref<NewsListItem | null>(null)
const currentCategory = ref('all')
const newsDetailVisible = ref(false)
const selectedNews = ref<News | null>(null)
const newlyAddedIds = ref<Set<number>>(new Set())
const page = ref(1)
const pageSize = ref(20)
const hasMore = ref(true)
const lastUpdated = ref<string | null>(null)
const totalCount = ref(0)
const router = useRouter()

// 分类列表
const categories = ref([
  { value: 'all', label: '全部' },
  { value: 'tech', label: '科技' },
  { value: 'ai', label: 'AI' },
  { value: 'science', label: '科学' },
  { value: 'other', label: '其他' },
])

// 显示的新闻列表（排除热门新闻）
const displayNewsList = computed(() => {
  if (currentCategory.value === 'all' && hotNews.value) {
    return newsList.value.filter(n => n.id !== hotNews.value?.id)
  }
  return newsList.value
})

// 加载新闻列表
const loadNews = async (reset: boolean = false) => {
  loading.value = true
  try {
    const params: any = {}
    if (currentCategory.value !== 'all') {
      params.category = currentCategory.value
    }
    params.page = page.value
    params.page_size = pageSize.value
    
    if (reset) {
      page.value = 1
      hasMore.value = true
      newsList.value = []
    }

    const prev = new Set(newsList.value.map((n: NewsListItem) => n.id))
    let currentBatch: NewsListItem[] = []
    if (currentCategory.value === 'all') {
      const data = await getNewsList(params)
      if (reset) {
        newsList.value = data
      } else {
        newsList.value = [...newsList.value, ...data]
      }
      currentBatch = data
      // 分页状态（仅全部分类使用加载更多）
      hasMore.value = data.length >= pageSize.value
      if (hasMore.value) {
        page.value += 1
      }
    } else {
      const { results, count } = await getNewsListWithCount(params)
      newsList.value = results
      totalCount.value = count
      hasMore.value = false
      currentBatch = results
    }

    const added = currentBatch
      .filter((n: NewsListItem) => !prev.has(n.id))
      .map((n: NewsListItem) => n.id)
    newlyAddedIds.value = new Set(added)
    if (added.length > 0) {
      setTimeout(() => { newlyAddedIds.value = new Set() }, 5000)
    }

    // 已在分支中处理分页状态

    // 分类计数已移除

    // 加载热门新闻（仅在全部分类时）
    if (currentCategory.value === 'all') {
      try {
        const hotData = await getHotNews()
        if (hotData && hotData.length > 0) {
          hotNews.value = hotData[0] || null
        }
      } catch (error) {
        console.error('加载热门新闻失败:', error)
      }
    }

    // 更新时间
    lastUpdated.value = new Date().toLocaleString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  } catch (error: any) {
    ElMessage.error(error.message || '加载新闻失败')
  } finally {
    loading.value = false
  }
}

// 切换分类
const handleCategoryChange = (category: string) => {
  currentCategory.value = category
  page.value = 1
  loadNews(true)
}

// 刷新（重置并重新加载第一页）
const refresh = () => {
  loadNews(true)
}

// 加载更多（下一页）
const loadMore = () => {
  if (!loading.value && hasMore.value) {
    loadNews(false)
  }
}

// 分类分页事件
const handlePageChange = (p: number) => {
  page.value = p
  loadNews(false)
}

// 退出按钮
const handleExit = () => {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.push('/')
  }
}

const loadAll = async () => {
  if (loading.value) return
  while (hasMore.value) {
    await loadNews(false)
  }
}

// 已移除分类统计计数逻辑

// 点击新闻
const handleNewsClick = async (news: NewsListItem) => {
  try {
    const detail = await getNewsDetail(news.id)
    selectedNews.value = detail
    newsDetailVisible.value = true
  } catch (error: any) {
    ElMessage.error(error.message || '加载新闻详情失败')
  }
}

// 打开原文链接
const openSource = (url?: string) => {
  if (url) {
    window.open(url, '_blank')
  }
}

// 格式化时间
const formatTime = (dateString: string) => {
  const date = new Date(dateString)
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const hours = Math.floor(diff / (1000 * 60 * 60))
  
  if (hours < 1) {
    const minutes = Math.floor(diff / (1000 * 60))
    return `${minutes}分钟前`
  }
  if (hours < 24) return `${hours}小时前`
  
  return date.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' })
}

// 格式化完整时间
const formatFullTime = (dateString: string) => {
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

// 格式化内容（简单的换行处理）
const formatContent = (content: string) => {
  return content.replace(/\n/g, '<br/>')
}

onMounted(() => {
  loadNews(true)
})

const isNew = (id: number) => newlyAddedIds.value.has(id)


</script>

<style scoped>
.discover-view {
  min-height: 100%;
  padding: 0;
}

/* 分类标签 */
.category-tabs {
  display: flex;
  gap: 12px;
  padding: 16px 0;
  border-bottom: 1px solid #e5e5e5;
  background: white;
  position: sticky;
  top: 0;
  z-index: 10;
  margin-bottom: 24px;
}

.category-tab {
  padding: 10px 16px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 6px;
  background: #f5f5f5;
  color: #666;
  font-size: 14px;
}


.category-tab:hover {
  background: #e6f0ff;
  color: #0052cc;
}

.category-tab.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  font-weight: 600;
  border-radius: 6px;
}

/* 已移除计数徽标样式 */

/* 加载状态 */
.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 80px 20px;
  color: #909399;
  gap: 16px;
}

.news-card.new {
  box-shadow: 0 0 0 2px #67c23a inset;
}

/* 新闻网格 */
.news-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 16px;
  padding-bottom: 32px;
}

/* 热门新闻卡片 */
.hot-news-card {
  grid-column: 1 / -1;
  background: white;
  border-radius: 16px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  position: relative;
  display: grid;
  grid-template-columns: 1fr 1fr;
  min-height: 300px;
}

.hot-news-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.hot-badge {
  position: absolute;
  top: 16px;
  left: 16px;
  background: linear-gradient(135deg, #ff6b6b 0%, #ff4757 100%);
  color: white;
  padding: 6px 16px;
  border-radius: 20px;
  font-size: 14px;
  font-weight: 600;
  z-index: 1;
  box-shadow: 0 2px 8px rgba(255, 71, 87, 0.3);
}

.hot-news-cover {
  position: relative;
  overflow: hidden;
  background: #f5f5f5;
}

.hot-news-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s;
}

.hot-news-card:hover .hot-news-cover img {
  transform: scale(1.05);
}

.hot-news-content {
  padding: 32px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.hot-news-title {
  font-size: 28px;
  font-weight: 700;
  color: #1f1f1f;
  margin: 0 0 16px 0;
  line-height: 1.4;
}

.hot-news-preview {
  font-size: 16px;
  color: #666;
  line-height: 1.6;
  margin: 0 0 20px 0;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.hot-news-meta {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

/* 普通新闻卡片 */
.news-card {
  background: white;
  border-radius: 12px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  display: flex;
  flex-direction: column;
  min-height: 340px;
}

.news-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 16px rgba(0, 0, 0, 0.1);
}

.news-cover {
  width: 100%;
  aspect-ratio: 4 / 3;
  overflow: hidden;
  background: #f5f5f5;
}

.news-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s;
}

.news-card:hover .news-cover img {
  transform: scale(1.05);
}

.news-content {
  padding: 16px;
  flex: 1;
  display: flex;
  flex-direction: column;
}

.news-title {
  font-size: 18px;
  font-weight: 600;
  color: #1f1f1f;
  margin: 0 0 12px 0;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.news-preview {
  font-size: 14px;
  color: #666;
  line-height: 1.6;
  margin: 0 0 16px 0;
  flex: 1;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.news-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 13px;
}

.category-tag {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 600;
}

.category-tag.large {
  padding: 6px 16px;
  font-size: 14px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
  color: #999;
}

/* 空状态 */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 80px 20px;
  color: #909399;
  gap: 20px;
}

.empty-state p {
  font-size: 16px;
  margin: 0;
}

/* 加载更多 */
.load-more {
  display: flex;
  justify-content: center;
  padding: 16px 0 32px;
}

.no-more {
  color: #909399;
  font-size: 13px;
}

.pagination-bar {
  display: flex;
  justify-content: center;
  padding: 16px 0 24px;
}

/* 新闻详情对话框 */
.news-dialog :deep(.el-dialog__header) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px 24px;
}

.news-dialog :deep(.el-dialog__title) {
  color: white;
  font-weight: 600;
  font-size: 20px;
}

.news-dialog :deep(.el-dialog__close) {
  color: white;
}

.news-detail {
  padding: 20px 0;
}

.news-detail-meta {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 20px;
  padding-bottom: 20px;
  border-bottom: 1px solid #e5e5e5;
  font-size: 14px;
  color: #666;
}

.news-detail-meta .author {
  font-weight: 500;
}

.news-detail-meta .views {
  display: flex;
  align-items: center;
  gap: 4px;
}

.news-detail-cover {
  width: 100%;
  max-height: 400px;
  overflow: hidden;
  border-radius: 12px;
  margin-bottom: 24px;
}

.news-detail-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.news-detail-content {
  font-size: 16px;
  line-height: 1.8;
  color: #333;
  margin-bottom: 24px;
}

.news-detail-content :deep(p) {
  margin: 16px 0;
}

.news-source {
  padding-top: 20px;
  border-top: 1px solid #e5e5e5;
  text-align: center;
}

/* 响应式 */
@media (max-width: 768px) {
  .news-grid {
    grid-template-columns: 1fr;
  }

  .hot-news-card {
    grid-template-columns: 1fr;
    min-height: auto;
  }

  .hot-news-content {
    padding: 20px;
  }

  .hot-news-title {
    font-size: 22px;
  }
}
</style>

