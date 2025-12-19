import type { RouteRecordRaw } from 'vue-router'

const socialRoutes: RouteRecordRaw[] = [
  {
    path: '/social',
    name: 'Social',
    component: () => import('../views/SocialHome.vue'),
    meta: {
      requiresAuth: true,
      title: '社交'
    }
  }
]

export default socialRoutes


