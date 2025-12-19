<template>
  <div class="dashboard">
    <h2 class="module-title">数据概览</h2>

    <!-- 统计卡片 -->
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon" style="background: #e3f2fd">
          <el-icon color="#2196f3" :size="28"><User /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-label">总用户数</div>
          <div class="stat-value">{{ stats.total_users }}</div>
          <div class="stat-sub">活跃: {{ stats.active_users }}</div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon" style="background: #fff3e0">
          <el-icon color="#ff9800" :size="28"><Document /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-label">总帖子数</div>
          <div class="stat-value">{{ stats.total_posts }}</div>
          <div class="stat-sub">今日新增: {{ stats.new_posts_today }}</div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon" style="background: #e8f5e9">
          <el-icon color="#4caf50" :size="28"><ChatLineSquare /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-label">总评论数</div>
          <div class="stat-value">{{ stats.total_comments }}</div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon" style="background: #f3e5f5">
          <el-icon color="#9c27b0" :size="28"><Reading /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-label">总新闻数</div>
          <div class="stat-value">{{ stats.total_news }}</div>
        </div>
      </div>
    </div>

    <!-- 用户增长趋势图 -->
    <div class="chart-container">
      <h3>用户增长趋势（最近7天）</h3>
      <div class="trend-chart">
        <div 
          v-for="item in trends" 
          :key="item.date" 
          class="trend-item"
        >
          <div class="trend-bar-container">
            <div 
              class="trend-bar" 
              :style="{ height: getTrendHeight(item.count) + '%' }"
            ></div>
          </div>
          <div class="trend-label">{{ formatDate(item.date) }}</div>
          <div class="trend-count">{{ item.count }}</div>
        </div>
      </div>
    </div>

    <!-- 内容分布 -->
    <div class="distribution-grid">
      <div class="distribution-card">
        <h3>帖子可见性分布</h3>
        <div class="distribution-list">
          <div 
            v-for="item in contentStats.post_visibility_stats" 
            :key="item.visibility"
            class="distribution-item"
          >
            <span class="dist-label">{{ visibilityMap[item.visibility] }}</span>
            <span class="dist-value">{{ item.count }}</span>
          </div>
        </div>
      </div>

      <div class="distribution-card">
        <h3>新闻分类分布</h3>
        <div class="distribution-list">
          <div 
            v-for="item in contentStats.news_category_stats" 
            :key="item.category"
            class="distribution-item"
          >
            <span class="dist-label">{{ categoryMap[item.category] }}</span>
            <span class="dist-value">{{ item.count }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { User, Document, ChatLineSquare, Reading } from '@element-plus/icons-vue'
import { getSystemStats, getUserTrends, getContentStats } from '@/api/admin'
import type { SystemStats, UserTrend, ContentStats } from '@/api/admin'

const stats = ref<SystemStats>({
  total_users: 0,
  active_users: 0,
  total_posts: 0,
  total_comments: 0,
  total_news: 0,
  total_messages: 0,
  new_users_today: 0,
  new_posts_today: 0,
})

const trends = ref<UserTrend[]>([])

const contentStats = ref<ContentStats>({
  post_visibility_stats: [],
  news_category_stats: [],
})

const visibilityMap: Record<string, string> = {
  public: '公开',
  friends: '仅好友',
  private: '私密',
}

const categoryMap: Record<string, string> = {
  tech: '科技',
  science: '科学',
  ai: '人工智能',
  other: '其他',
}

const maxTrendCount = computed(() => {
  return Math.max(...trends.value.map(t => t.count), 1)
})

const getTrendHeight = (count: number) => {
  return (count / maxTrendCount.value) * 100
}

const formatDate = (dateStr: string) => {
  const date = new Date(dateStr)
  return `${date.getMonth() + 1}/${date.getDate()}`
}

const loadStats = async () => {
  try {
    stats.value = await getSystemStats()
  } catch (error: any) {
    ElMessage.error(error.message || '加载统计数据失败')
  }
}

const loadTrends = async () => {
  try {
    const data = await getUserTrends()
    trends.value = data.trends
  } catch (error: any) {
    ElMessage.error(error.message || '加载趋势数据失败')
  }
}

const loadContentStats = async () => {
  try {
    contentStats.value = await getContentStats()
  } catch (error: any) {
    ElMessage.error(error.message || '加载内容统计失败')
  }
}

onMounted(() => {
  loadStats()
  loadTrends()
  loadContentStats()
})
</script>

<style scoped>
.dashboard {
  width: 100%;
}

.module-title {
  margin: 0 0 24px 0;
  font-size: 24px;
  font-weight: 600;
  color: #1a1a1a;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 20px;
  margin-bottom: 30px;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  transition: transform 0.2s, box-shadow 0.2s;
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
}

.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-info {
  flex: 1;
}

.stat-label {
  font-size: 14px;
  color: #666;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 28px;
  font-weight: 600;
  color: #1a1a1a;
  margin-bottom: 4px;
}

.stat-sub {
  font-size: 12px;
  color: #999;
}

.chart-container {
  background: white;
  border-radius: 12px;
  padding: 24px;
  margin-bottom: 30px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.chart-container h3 {
  margin: 0 0 24px 0;
  font-size: 18px;
  font-weight: 600;
  color: #1a1a1a;
}

.trend-chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  height: 200px;
  padding: 0 20px;
}

.trend-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.trend-bar-container {
  width: 100%;
  height: 150px;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}

.trend-bar {
  width: 60%;
  background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
  border-radius: 4px 4px 0 0;
  min-height: 4px;
  transition: height 0.3s ease;
}

.trend-label {
  font-size: 12px;
  color: #666;
}

.trend-count {
  font-size: 14px;
  font-weight: 600;
  color: #1a1a1a;
}

.distribution-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 20px;
}

.distribution-card {
  background: white;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.distribution-card h3 {
  margin: 0 0 20px 0;
  font-size: 18px;
  font-weight: 600;
  color: #1a1a1a;
}

.distribution-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.distribution-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 8px;
}

.dist-label {
  font-size: 14px;
  color: #666;
}

.dist-value {
  font-size: 16px;
  font-weight: 600;
  color: #1a1a1a;
}
</style>

