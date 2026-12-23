import { createRouter, createWebHashHistory } from 'vue-router'
import { getToken } from '@/api'
import AppLayout from '@/components/AppLayout.vue'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/Login.vue'),
    meta: { public: true }
  },
  {
    path: '/',
    component: AppLayout,
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', name: 'dashboard', component: () => import('@/views/Dashboard.vue'), meta: { title: '仪表盘' } },
      { path: 'reports', name: 'reports', component: () => import('@/views/ReportList.vue'), meta: { title: '报告列表' } },
      { path: 'reports/new', name: 'report-new', component: () => import('@/views/ReportForm.vue'), meta: { title: '新建报告' } },
      { path: 'reports/:id', name: 'report-detail', component: () => import('@/views/ReportDetail.vue'), meta: { title: '报告详情' }, props: true },
      { path: 'reports/:id/assess', name: 'report-assess', component: () => import('@/views/AssessmentForm.vue'), meta: { title: '因果评价' }, props: true },
      { path: 'logs', name: 'logs', component: () => import('@/views/Logs.vue'), meta: { title: '日志审计', requiresRole: 2 } }
    ]
  },
  { path: '/:pathMatch(.*)*', redirect: '/dashboard' }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

router.beforeEach((to) => {
  const token = getToken()
  if (!to.meta.public && !token) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.name === 'login' && token) return { name: 'dashboard' }
  return true
})

export default router
