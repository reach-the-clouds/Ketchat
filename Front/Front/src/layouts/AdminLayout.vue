<template>
  <div class="admin-container">
    <header class="admin-header">
      <div class="header-left"><h1>管理员控制台</h1></div>
      <div class="header-right">
        <span class="user-info">{{ user?.username }}</span>
        <el-button type="danger" @click="handleLogout">退出登录</el-button>
      </div>
    </header>

    <div class="admin-main">
      <aside class="admin-sidebar">
        <el-menu :default-active="activeModule" class="admin-menu" @select="handleMenuSelect">
          <el-menu-item index="dashboard"><el-icon><DataAnalysis /></el-icon>数据概览</el-menu-item>
          <el-menu-item index="users"><el-icon><User /></el-icon>用户管理</el-menu-item>
          <el-menu-item index="news"><el-icon><Document /></el-icon>新闻管理</el-menu-item>
          <el-menu-item index="posts"><el-icon><ChatLineSquare /></el-icon>帖子管理</el-menu-item>
          <el-menu-item index="logs"><el-icon><Document /></el-icon>日志管理</el-menu-item>
        </el-menu>
      </aside>

      <main class="admin-content"><router-view /></main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { DataAnalysis, User, Document, ChatLineSquare } from '@element-plus/icons-vue'
import { logout } from '@/api/auth'

const router = useRouter()
const route = useRoute()
const user = ref<any>(null)

const activeModule = computed(() => {
  const seg = route.path.split('/')
  return seg[seg.length - 1] || 'dashboard'
})

onMounted(() => {
  const userStr = localStorage.getItem('user')
  if (userStr) {
    user.value = JSON.parse(userStr)
    if (user.value.role !== 'admin') {
      ElMessage.error('您没有管理员权限')
      router.push('/user')
    }
  } else {
    router.push('/login')
  }
})

const handleMenuSelect = (index: string) => {
  router.push(`/admin/${index}`)
}

const handleLogout = async () => {
  const refreshToken = localStorage.getItem('refresh_token')
  if (refreshToken) {
    try {
      await logout(refreshToken)
    } catch {
      console.log('后端登出API调用失败，继续清除本地数据')
    }
  }
  localStorage.clear()
  ElMessage.success('退出成功')
  router.push('/login')
}
</script>

<style scoped>
.admin-container{min-height:100vh;background:#f0f2f5;display:flex;flex-direction:column}
.admin-header{background:#fff;height:60px;display:flex;align-items:center;justify-content:space-between;padding:0 30px;box-shadow:0 2px 8px rgba(0,0,0,.05);position:sticky;top:0;z-index:100}
.header-left h1{margin:0;font-size:20px;color:#1a1a1a;font-weight:600}
.header-right{display:flex;align-items:center;gap:20px}
.user-info{color:#666;font-size:14px}
.admin-main{flex:1;display:flex;overflow:hidden}
.admin-sidebar{width:220px;background:#fff;box-shadow:2px 0 8px rgba(0,0,0,.05)}
.admin-menu{border:none;height:100%}
.admin-menu .el-menu-item{height:56px;line-height:56px;margin:4px 10px;border-radius:8px}
.admin-content{flex:1;padding:24px;overflow-y:auto}
@media (max-width:768px){
  .admin-header{padding:0 16px}
  .admin-main{flex-direction:column}
  .admin-sidebar{width:100%;box-shadow:none}
  .admin-content{padding:12px}
}
</style>