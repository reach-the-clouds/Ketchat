import { createRouter, createWebHistory } from 'vue-router'
import { ElMessage } from 'element-plus'

/* ====== 独立页面 ====== */
import LoginView from '@/modules/auth/views/LoginView.vue'
import RegisterView from '@/modules/auth/views/RegisterView.vue'

/* ====== 布局级组件（懒加载） ====== */
const AdminLayout = () => import('@/layouts/AdminLayout.vue')
const UserLayout  = () => import('@/layouts/UserLayout.vue')

/* ====== 路由表 ====== */
const routes = [
  { path: '/', redirect: '/login' },

  /* 无需布局的页面 */
  { path: '/login',    name: 'login',    component: LoginView, meta: { requiresAuth: false } },
  { path: '/register', name: 'register', component: RegisterView, meta: { requiresAuth: false } },

  /* Admin（嵌套路由 + 权限） */
  {
    path: '/admin',
    component: AdminLayout,
    meta: { requiresAuth: true, role: 'admin' },
    children: [
      { path: '', redirect: '/admin/dashboard' },
      { path: 'dashboard', name: 'admin-dashboard', component: () => import('@/modules/admin/components/DashboardView.vue') },
      { path: 'users',     name: 'admin-users',     component: () => import('@/modules/admin/components/UserManagement.vue') },
      { path: 'news',      name: 'admin-news',      component: () => import('@/modules/admin/components/NewsManagement.vue') },
      { path: 'posts',     name: 'admin-posts',     component: () => import('@/modules/admin/components/PostManagement.vue') },
      { path: 'logs',      name: 'admin-logs',      component: () => import('@/modules/admin/components/LogsManagement.vue') }
    ]
  },

  /* User（嵌套路由 + 权限） */
  {
    path: '/user',
    component: UserLayout,
    meta: { requiresAuth: true, role: 'user' },
    children: [
      { path: '', redirect: '/user/discover' },
      { path: 'home',      name: 'user-home',     component: () => import('@/modules/user/views/UserHome.vue') },
      { path: 'social',    name: 'user-social',   component: () => import('@/modules/social/views/PostsView.vue') },
      { path: 'friends',   name: 'user-friends',  component: () => import('@/modules/social/views/FriendsView.vue') },
      { path: 'myprofile', name: 'user-profile',  component: () => import('@/modules/social/views/MyProfileView.vue') },
      { path: 'messages',  name: 'user-messages', component: () => import('@/modules/message/views/MessagesView.vue') },
      { path: 'face',      name: 'user-face',     component: () => import('@/modules/face/views/FaceModule.vue') },
      { path: 'discover',  name: 'user-discover', component: () => import('@/modules/discover/views/DiscoverView.vue') }
    ]
  },

  /* 杂项 & 404 */
  { path: '/social', redirect: '/user/social' },
  { path: '/face/:pathMatch(.*)*', redirect: '/user/face' },
  { path: '/:pathMatch(.*)*', redirect: '/login' }
]

/* ====== JWT 工具 ====== */
function isTokenExpired(token: string): boolean {
  try {
    const parts = token.split('.')
    if (parts.length !== 3 || !parts[1]) return true
    const payload = JSON.parse(atob(parts[1]))
    return Date.now() >= payload.exp * 1000
  } catch {
    return true
  }
}

function clearAuthData() {
  localStorage.removeItem('access_token')
  localStorage.removeItem('refresh_token')
  localStorage.removeItem('user')
}

/* ====== 创建路由实例 ====== */
const router = createRouter({
  history: createWebHistory(),
  routes
})

/* ====== 全局守卫（放在最后，且有类型） ====== */
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('access_token')
  const userStr = localStorage.getItem('user')
  let user: any = null
  if (userStr) {
    try {
      user = JSON.parse(userStr)
    } catch {
      clearAuthData()
    }
  }

  if (to.meta.requiresAuth) {
    if (!token || !user) {
      ElMessage.warning('请先登录')
      next('/login')
      return
    }
    if (isTokenExpired(token)) {
      ElMessage.error('登录已过期')
      clearAuthData()
      next('/login')
      return
    }
    if (to.meta.role && user.role !== to.meta.role) {
      ElMessage.error(`权限不足，需要${to.meta.role}角色`)
      next(user.role === 'admin' ? '/admin/dashboard' : '/user/discover')
      return
    }
  }

  if ((to.path === '/login' || to.path === '/register') && token && user) {
    if (!isTokenExpired(token)) {
      next(user.role === 'admin' ? '/admin/dashboard' : '/user/discover')
      return
    }
  }

  next()
})

export default router