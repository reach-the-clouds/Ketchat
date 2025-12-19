<template>
  <div class="logs-management">
    <div class="filters">
      <el-form :inline="true" :model="filters">
        <el-form-item label="时间范围">
          <el-date-picker
              v-model="dateRange"
              type="datetimerange"
              range-separator="至"
              start-placeholder="开始"
              end-placeholder="结束"
              value-format="YYYY-MM-DDTHH:mm:ssZ"
          />
        </el-form-item>
        <el-form-item label="操作类型">
          <el-input v-model="filters.action_type" placeholder="如 ERROR, HTTP 500" clearable/>
        </el-form-item>
        <el-form-item label="用户ID">
          <el-input v-model.number="filters.user_id" placeholder="用户ID" clearable/>
        </el-form-item>
        <el-form-item label="IP">
          <el-input v-model="filters.ip" placeholder="IP地址" clearable/>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="filters.search" placeholder="描述关键词" clearable/>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="loadLogs">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="charts">
      <el-card>
        <div class="chart-row">
          <div class="color-strip" :style="{ background: selectedColor || '#e4e7ed' }"></div>
          <div class="chart-right">
            <div class="chart-title">日志类型分布</div>
            <div class="selection-info" v-if="selectedType">
              <span class="selection-dot" :style="{ background: selectedColor }"></span>
              <span class="selection-text">{{ selectedType }} · {{ selectedCount }}</span>
              
              <el-link v-if="!showChart" type="primary" @click="backToChart">返回图表</el-link>
              <div v-if="!showChart" class="recent-control">
                最近
                <el-input-number v-model="recentLimit" :min="5" :max="100" :step="5" size="small"
                                 @change="reloadRecent"/>
                条
              </div>
            </div>
            <div v-if="showChart" class="chart-wrapper">
              <div ref="chartRef" class="chart-container"></div>
            </div>
            <transition name="fade-slide">
              <div v-if="!showChart" key="detail">
                <el-table :data="logs" v-loading="loading" border @selection-change="handleSelectionChange">
                  <el-table-column type="selection" width="50"/>
                  <el-table-column prop="created_at" label="时间" width="180">
                    <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
                  </el-table-column>
                  <el-table-column prop="action_type" label="类型" width="200"/>
                  <el-table-column label="用户" width="160">
                    <template #default="{ row }">
                      <div v-if="row.user && row.user.id">#{{ row.user.id }} {{ row.user.username || '' }}</div>
                      <div v-else>匿名</div>
                    </template>
                  </el-table-column>
                  <el-table-column prop="ip_address" label="IP" width="140"/>
                  <el-table-column prop="user_agent" label="UA" width="240">
                    <template #default="{ row }">{{ row.user_agent || '' }}</template>
                  </el-table-column>
                  <el-table-column prop="description" label="描述"/>
                </el-table>

                <div class="batch-actions" v-if="selected.length > 0">
                  <span>已选择 {{ selected.length }} 条</span>
                  <el-button size="small" type="danger" @click="deleteSelected">删除选中</el-button>
                </div>

                <div class="batch-actions">
                  <el-button size="small" type="danger" :disabled="loading" @click="clearAll">清空全部日志</el-button>
                </div>

                <div class="pagination-container">
                  <el-pagination
                      v-model:current-page="currentPage"
                      v-model:page-size="pageSize"
                      :page-sizes="[10,20,50,100]"
                      :total="total"
                      layout="total, sizes, prev, pager, next, jumper"
                      @size-change="loadLogs"
                      @current-change="loadLogs"
                  />
                </div>
              </div>
            </transition>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import {ref, onMounted, computed, nextTick} from 'vue'
import * as echarts from 'echarts'
import {ElMessage, ElMessageBox} from 'element-plus'
import {getAdminLogs, deleteAdminLogs, clearAdminLogs, getAdminLogStats, type AdminLog} from '@/api/logs'

const logs = ref<AdminLog[]>([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const dateRange = ref<string[] | null>(null)
const filters = ref<{ action_type?: string; user_id?: number | null; ip?: string; search?: string }>({
  action_type: '',
  user_id: null,
  ip: '',
  search: ''
})
const selected = ref<AdminLog[]>([])

const formatDateTime = (s: string) => {
  return new Date(s).toLocaleString()
}

const buildParams = () => {
  const params: any = {
    page: currentPage.value,
    page_size: pageSize.value
  }
  if (dateRange && dateRange.value && dateRange.value.length === 2) {
    params.start_time = dateRange.value[0]
    params.end_time = dateRange.value[1]
  }
  if (filters.value.action_type) params.action_type = filters.value.action_type
  if (filters.value.user_id) params.user_id = filters.value.user_id
  if (filters.value.ip) params.ip = filters.value.ip
  if (filters.value.search) params.search = filters.value.search
  return params
}

const loadLogs = async () => {
  loading.value = true
  try {
    const data = await getAdminLogs(buildParams())
    logs.value = data.results
    total.value = data.count
  } catch (error: any) {
    ElMessage.error(error.message || '加载失败')
  } finally {
    loading.value = false
  }
}

const resetFilters = () => {
  dateRange.value = null
  filters.value = {action_type: '', user_id: null, ip: '', search: ''}
  currentPage.value = 1
  loadLogs()
  loadStats()
}

const chartRef = ref<HTMLElement>()
let chart: any = null
const logStats = ref<Array<{ action_type: string | null; count: number }>>([])
const selectedType = ref<string>('')
const selectedColor = ref<string>('')
const selectedCount = computed(() => {
  const t = selectedType.value
  const i = logStats.value.find(x => (x.action_type || '未知') === t)
  return i ? i.count : 0
})
const showChart = ref(true)
const defaultPageSize = ref(20)
const recentLimit = ref(10)

const buildStatParams = () => {
  const params: any = {}
  if (dateRange && dateRange.value && dateRange.value.length === 2) {
    params.start_time = dateRange.value[0]
    params.end_time = dateRange.value[1]
  }
  if (filters.value.action_type) params.action_type = filters.value.action_type
  if (filters.value.user_id) params.user_id = filters.value.user_id as number
  if (filters.value.ip) params.ip = filters.value.ip
  if (filters.value.search) params.search = filters.value.search
  return params
}

const initChart = async () => {
  if (chartRef.value) {
    chart = echarts.init(chartRef.value)
  }
}

const renderChart = async () => {
  if (!chartRef.value) return
  try {
    const existing = (echarts as any).getInstanceByDom?.(chartRef.value)
    if (existing && existing !== chart) { chart = existing }
  } catch {}
  if (!chart) await initChart()
  const data = logStats.value.map(i => ({name: i.action_type || '未知', value: i.count}))
  if (chart) {
    chart.setOption({
      tooltip: {trigger: 'item'},
      legend: {top: 'bottom'},
      series: [
        {
          type: 'pie',
          radius: ['30%', '60%'],
          avoidLabelOverlap: true,
          label: {show: true, formatter: '{b}: {c}'},
          data,
          animation: true,
          animationDuration: 600,
          emphasis: {scale: true, scaleSize: 6}
        }
      ]
    })
    try { chart.off('click') } catch {}
    chart.on('click', (params: any) => {
      selectedType.value = params.name
      selectedColor.value = params.color
      filters.value.action_type = params.name
      currentPage.value = 1
      pageSize.value = recentLimit.value
      loadLogs()
      chart.dispatchAction({type: 'highlight', seriesIndex: 0, name: params.name})
      showChart.value = false
    })
  }
}

const loadStats = async () => {
  try {
    const res = await getAdminLogStats(buildStatParams())
    logStats.value = res.results || []
    await renderChart()
  } catch (error: any) {
    ElMessage.error(error.message || '统计加载失败')
  }
}

const clearSelection = async () => {
  selectedType.value = ''
  selectedColor.value = ''
  filters.value.action_type = ''
  currentPage.value = 1
  loadLogs()
  showChart.value = true
  await nextTick()
  try {
    if (chart) { chart.dispose() }
    if (chartRef.value) { chart = echarts.init(chartRef.value) }
  } catch {}
  try { if (chart) chart.dispatchAction({type: 'downplay', seriesIndex: 0}) } catch {}
  await loadStats()
}

const backToChart = async () => {
  showChart.value = true
  pageSize.value = defaultPageSize.value
  selectedType.value = ''
  selectedColor.value = ''
  filters.value.action_type = ''
  await nextTick()
  try {
    if (chart) { chart.dispose() }
    if (chartRef.value) { chart = echarts.init(chartRef.value) }
  } catch {}
  try { if (chart) chart.dispatchAction({ type: 'downplay', seriesIndex: 0 }) } catch {}
  await loadStats()
}

const reloadRecent = () => {
  currentPage.value = 1
  pageSize.value = recentLimit.value
  loadLogs()
}

onMounted(async () => {
  await loadLogs()
  await loadStats()
})

const handleSelectionChange = (rows: AdminLog[]) => {
  selected.value = rows
}

const deleteSelected = async () => {
  if (selected.value.length === 0) return
  try {
    await ElMessageBox.confirm('确定删除选中的日志记录吗？', '删除日志', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    const ids = selected.value.map(i => i.id)
    await deleteAdminLogs(ids)
    ElMessage.success('已删除选中日志')
    selected.value = []
    loadLogs()
  } catch (error: any) {
    if (error !== 'cancel') ElMessage.error(error.message || '删除失败')
  }
}

const clearAll = async () => {
  try {
    await ElMessageBox.confirm('此操作将清空所有日志，确定继续吗？', '清空日志', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await clearAdminLogs()
    ElMessage.success('已清空日志')
    selected.value = []
    currentPage.value = 1
    loadLogs()
  } catch (error: any) {
    if (error !== 'cancel') ElMessage.error(error.message || '清空失败')
  }
}
</script>

<style scoped>
.logs-management {
  padding: 12px;
}

.filters {
  margin-bottom: 12px;
}

.charts {
  margin-bottom: 12px;
}

.chart-title {
  font-size: 14px;
  margin-bottom: 8px;
  color: #606266;
}

.chart-container {
  width: 100%;
  height: 300px;
}

.chart-row {
  display: flex;
  align-items: stretch;
}

.color-strip {
  width: 8px;
  border-radius: 4px;
  margin-right: 12px;
  transition: background .3s;
}

.chart-right {
  flex: 1;
}

.selection-info {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.selection-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  display: inline-block;
}

.recent-control {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-left: 12px;
}

.fade-slide-enter-active, .fade-slide-leave-active {
  transition: opacity .25s ease, transform .25s ease;
}

.fade-slide-enter-from, .fade-slide-leave-to {
  opacity: 0;
  transform: translateX(10px);
}

.pagination-container {
  margin-top: 12px;
  display: flex;
  justify-content: flex-end;
}

.batch-actions {
  margin: 12px 0;
  display: flex;
  gap: 12px;
  align-items: center;
}
</style>
