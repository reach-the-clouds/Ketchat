<template>
  <div class="user-management">
    <div class="header-row">
      <h2 class="module-title">用户管理</h2>
      <div class="header-actions">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索用户名、邮箱或手机号"
          style="width: 300px"
          clearable
          @keyup.enter="handleSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-select v-model="filterRole" placeholder="角色筛选" clearable @change="loadUsers">
          <el-option label="全部" value="" />
          <el-option label="管理员" value="admin" />
          <el-option label="普通用户" value="user" />
        </el-select>
        <el-select v-model="filterActive" placeholder="状态筛选" clearable @change="loadUsers">
          <el-option label="全部" value="" />
          <el-option label="已启用" value="true" />
          <el-option label="已禁用" value="false" />
        </el-select>
      </div>
    </div>

    <!-- 用户表格 -->
    <el-table :data="users" v-loading="loading" style="width: 100%">
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column label="用户" min-width="200">
        <template #default="{ row }">
          <div class="user-cell">
            <el-avatar :src="row.profile?.avatar_url" :size="40">
              {{ row.username[0].toUpperCase() }}
            </el-avatar>
            <div class="user-info">
              <div class="username">{{ row.username }}</div>
              <div class="nickname">{{ row.profile?.nickname || '-' }}</div>
            </div>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="email" label="邮箱" min-width="180" />
      <el-table-column prop="phone" label="手机号" width="120" />
      <el-table-column label="角色" width="100">
        <template #default="{ row }">
          <el-tag :type="row.role === 'admin' ? 'danger' : 'primary'">
            {{ row.role === 'admin' ? '管理员' : '用户' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'">
            {{ row.is_active ? '已启用' : '已禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="统计" width="150">
        <template #default="{ row }">
          <div class="stats-cell">
            <span>帖子: {{ row.posts_count }}</span>
            <span>好友: {{ row.friends_count }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="date_joined" label="注册时间" width="180">
        <template #default="{ row }">
          {{ formatDateTime(row.date_joined) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="260" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="viewUserDetail(row)">查看</el-button>
          <el-button 
            size="small" 
            :type="row.is_active ? 'warning' : 'success'"
            @click="handleToggleUserActive(row)"
          >
            {{ row.is_active ? '禁用' : '启用' }}
          </el-button>
          <el-button 
            size="small" 
            type="danger"
            @click="handleDeleteUser(row)"
            :disabled="row.role === 'admin'"
          >
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination-container">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :page-sizes="[10, 20, 50, 100]"
        :total="total"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="loadUsers"
        @current-change="loadUsers"
      />
    </div>

    <!-- 用户详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="用户详情" width="600px">
      <div v-if="selectedUser" class="user-detail">
        <div class="detail-section">
          <h4>基本信息</h4>
          <div class="detail-grid">
            <div class="detail-item">
              <span class="label">ID:</span>
              <span>{{ selectedUser.id }}</span>
            </div>
            <div class="detail-item">
              <span class="label">用户名:</span>
              <span>{{ selectedUser.username }}</span>
            </div>
            <div class="detail-item">
              <span class="label">昵称:</span>
              <span>{{ selectedUser.profile?.nickname || '-' }}</span>
            </div>
            <div class="detail-item">
              <span class="label">邮箱:</span>
              <span>{{ selectedUser.email || '-' }}</span>
            </div>
            <div class="detail-item">
              <span class="label">手机号:</span>
              <span>{{ selectedUser.phone || '-' }}</span>
            </div>
            <div class="detail-item">
              <span class="label">性别:</span>
              <span>{{ genderMap[selectedUser.profile?.gender || 'other'] }}</span>
            </div>
            <div class="detail-item">
              <span class="label">所在地:</span>
              <span>{{ selectedUser.profile?.location || '-' }}</span>
            </div>
            <div class="detail-item">
              <span class="label">生日:</span>
              <span>{{ selectedUser.profile?.birthday || '-' }}</span>
            </div>
          </div>
        </div>

        <div class="detail-section">
          <h4>统计信息</h4>
          <div class="detail-grid">
            <div class="detail-item">
              <span class="label">帖子数:</span>
              <span>{{ selectedUser.posts_count }}</span>
            </div>
            <div class="detail-item">
              <span class="label">评论数:</span>
              <span>{{ selectedUser.comments_count }}</span>
            </div>
            <div class="detail-item">
              <span class="label">好友数:</span>
              <span>{{ selectedUser.friends_count }}</span>
            </div>
            <div class="detail-item">
              <span class="label">消息数:</span>
              <span>{{ selectedUser.messages_count }}</span>
            </div>
          </div>
        </div>

        <div class="detail-section">
          <h4>账号信息</h4>
          <div class="detail-grid">
            <div class="detail-item">
              <span class="label">注册时间:</span>
              <span>{{ formatDateTime(selectedUser.date_joined) }}</span>
            </div>
            <div class="detail-item">
              <span class="label">最后登录:</span>
              <span>{{ selectedUser.last_login ? formatDateTime(selectedUser.last_login) : '-' }}</span>
            </div>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { getAdminUsers, getAdminUserDetail, toggleAdminUserActive, deleteAdminUser } from '@/api/admin'
import type { AdminUser } from '@/api/admin'

const users = ref<AdminUser[]>([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const searchKeyword = ref('')
const filterRole = ref('')
const filterActive = ref('')
const detailDialogVisible = ref(false)
const selectedUser = ref<AdminUser | null>(null)

const genderMap: Record<string, string> = {
  male: '男',
  female: '女',
  other: '其他',
}

const formatDateTime = (dateStr: string) => {
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const loadUsers = async () => {
  loading.value = true
  try {
    const params: any = {
      page: currentPage.value,
      page_size: pageSize.value,
    }
    
    if (searchKeyword.value) {
      params.search = searchKeyword.value
    }
    if (filterRole.value) {
      params.role = filterRole.value
    }
    if (filterActive.value) {
      params.is_active = filterActive.value
    }
    
    const data = await getAdminUsers(params)
    users.value = data.results
    total.value = data.count
  } catch (error: any) {
    ElMessage.error(error.message || '加载用户列表失败')
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  currentPage.value = 1
  loadUsers()
}

const viewUserDetail = async (user: AdminUser) => {
  try {
    selectedUser.value = await getAdminUserDetail(user.id)
    detailDialogVisible.value = true
  } catch (error: any) {
    ElMessage.error(error.message || '加载用户详情失败')
  }
}

const handleToggleUserActive = async (user: AdminUser) => {
  try {
    await ElMessageBox.confirm(
      `确定要${user.is_active ? '禁用' : '启用'}用户 ${user.username} 吗？`,
      '确认操作',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    
    const result = await toggleAdminUserActive(user.id)
    ElMessage.success(result.message)
    loadUsers()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '操作失败')
    }
  }
}

const handleDeleteUser = async (user: AdminUser) => {
  // 防止删除管理员
  if (user.role === 'admin') {
    ElMessage.warning('不能删除管理员用户')
    return
  }
  
  try {
    await ElMessageBox.confirm(
      `确定要永久删除用户 "${user.username}" (ID: ${user.id}) 吗？此操作不可恢复！`,
      '⚠️ 危险操作',
      {
        confirmButtonText: '确认删除',
        cancelButtonText: '取消',
        type: 'error',
        confirmButtonClass: 'el-button--danger',
        dangerouslyUseHTMLString: false,
      }
    )
    
    await deleteAdminUser(user.id)
    ElMessage.success(`用户 ${user.username} 已成功删除`)
    
    // 刷新列表
    await loadUsers()
  } catch (error: any) {
    if (error !== 'cancel') {
      // 改善错误提示
      let errorMsg = '删除失败'
      if (error.message) {
        if (error.message.includes('No User matches') || error.message.includes('Not Found')) {
          errorMsg = '该用户不存在或已被删除，请刷新列表'
          // 自动刷新列表
          loadUsers()
        } else {
          errorMsg = error.message
        }
      }
      ElMessage.error({
        message: errorMsg,
        duration: 5000
      })
    }
  }
}

onMounted(() => {
  loadUsers()
})
</script>

<style scoped>
.user-management {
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
  margin-bottom: 4px;
}

.nickname {
  font-size: 12px;
  color: #999;
}

.stats-cell {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 12px;
  color: #666;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

.user-detail {
  padding: 10px 0;
}

.detail-section {
  margin-bottom: 24px;
}

.detail-section h4 {
  margin: 0 0 16px 0;
  font-size: 16px;
  font-weight: 600;
  color: #1a1a1a;
  padding-bottom: 8px;
  border-bottom: 1px solid #eee;
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.detail-item {
  display: flex;
  gap: 8px;
}

.detail-item .label {
  color: #999;
  min-width: 80px;
}
</style>

