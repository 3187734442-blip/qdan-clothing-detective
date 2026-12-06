import { createRouter, createWebHistory } from 'vue-router'
import AppLayout from '../components/AppLayout.vue'
import { authState, fetchSession } from '../stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('../views/LoginView.vue'),
      meta: { title: '账号登录', public: true },
    },
    {
      path: '/',
      component: AppLayout,
      meta: { requiresAuth: true },
      children: [
        {
          path: '',
          name: 'dashboard',
          component: () => import('../views/DashboardView.vue'),
          meta: { title: '衣橱总览', adminOnly: true },
        },
        {
          path: 'predict',
          name: 'predict',
          component: () => import('../views/PredictView.vue'),
          meta: { title: '图片识别' },
        },
        {
          path: 'wardrobe',
          name: 'wardrobe',
          component: () => import('../views/WardrobeView.vue'),
          meta: { title: '我的衣橱' },
        },
        {
          path: 'records',
          name: 'records',
          component: () => import('../views/RecordsView.vue'),
          meta: { title: '识别记录', adminOnly: true },
        },
        {
          path: 'records/:id',
          name: 'record-detail',
          component: () => import('../views/RecordDetailView.vue'),
          meta: { title: '识别详情', adminOnly: true },
        },
        {
          path: 'models',
          name: 'models',
          component: () => import('../views/ModelManagementView.vue'),
          meta: { title: '模型管理', adminOnly: true },
        },
      ],
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
  scrollBehavior(to, from, savedPosition) {
    return savedPosition || { top: 0 }
  },
})

function homeRoute() {
  return authState.user?.role === 'admin' ? { name: 'dashboard' } : { name: 'predict' }
}

router.beforeEach(async (to) => {
  if (!authState.initialized) await fetchSession()

  if (to.matched.some((record) => record.meta.requiresAuth) && !authState.user) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.matched.some((record) => record.meta.adminOnly) && authState.user?.role !== 'admin') {
    return { name: 'predict' }
  }
  if (to.name === 'login' && authState.user) return homeRoute()
  return true
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · Q弹衣衣小侦探` : 'Q弹衣衣小侦探'
})

export default router
