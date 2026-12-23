/**
 * API 统一入口
 * ------------------------------------------------------------------
 * 启动时探测后端 /api/health：
 *   - 可达 → axios 走真实后端（开发期由 vite 代理到 127.0.0.1:5000）
 *   - 不可达 / 用户强制演示 → 本地 mock 数据层
 * 所有接口对上层返回统一的 { code, message, data } 结构，业务层只认 code===0。
 */
import axios from 'axios'
import { mockRequest, isForced, setForced, resetDemoDB } from './mock'

const TOKEN_KEY = 'adr_token'
const BASE = '/api'

let mode = 'detecting'
let detectPromise = null

export function getToken() { return localStorage.getItem(TOKEN_KEY) || '' }
export function setToken(t) { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY) }
export function getMode() { return mode }
export function isDemo() { return mode === 'demo' }
export function setDemoMode(on) { setForced(on); detectPromise = null; return detect(true) }
export function resetDemo() { resetDemoDB() }

const http = axios.create({ baseURL: BASE, timeout: 6000 })
http.interceptors.request.use(cfg => {
  const t = getToken()
  if (t) cfg.headers.Authorization = 'Bearer ' + t
  return cfg
})
http.interceptors.response.use(
  res => res.data,
  err => {
    if (err.response && err.response.status === 401) {
      setToken('')
      if (location.hash !== '#/login') location.hash = '#/login'
    }
    const msg = err.response?.data?.message || (err.code === 'ECONNABORTED' ? '请求超时' : '网络异常')
    return Promise.resolve({ code: err.response?.status || -1, message: msg, data: null })
  }
)

/** 探测后端是否可用 */
export function detect(force = false) {
  if (!force && detectPromise) return detectPromise
  detectPromise = (async () => {
    if (isForced()) { mode = 'demo'; return mode }
    try {
      const ctl = new AbortController()
      const timer = setTimeout(() => ctl.abort(), 2500)
      const res = await fetch(BASE + '/health', { signal: ctl.signal })
      clearTimeout(timer)
      if (res.ok) {
        const body = await res.json()
        if (body && body.code === 0) { mode = 'live'; return mode }
      }
    } catch (e) { /* 探测失败，走演示 */ }
    mode = 'demo'
    return mode
  })()
  return detectPromise
}

/**
 * 统一调用。mockParams 供演示模式使用；真实模式用 method/path/data。
 */
async function call({ mockName, mockParams = {}, method, path, data }) {
  await detect()
  if (mode === 'demo') return mockRequest(mockName, mockParams)
  const cfg = { method, url: path }
  if (method === 'get') cfg.params = data
  else cfg.data = data
  return http.request(cfg)
}

export const api = {
  // 认证
  login: (username, password) => call({ mockName: 'login', mockParams: { username, password }, method: 'post', path: '/auth/login', data: { username, password } }),
  logout: () => call({ mockName: 'logout', method: 'post', path: '/auth/logout', data: {} }),
  me: () => call({ mockName: 'me', mockParams: { token: getToken() }, method: 'get', path: '/auth/me' }),

  // 报告
  createReport: (payload) => call({ mockName: 'createReport', mockParams: { ...payload, token: getToken() }, method: 'post', path: '/reports', data: payload }),
  listReports: (params) => call({ mockName: 'listReports', mockParams: params, method: 'get', path: '/reports', data: params }),
  getReport: (id) => call({ mockName: 'getReport', mockParams: { id }, method: 'get', path: '/reports/' + id }),
  updateReport: (id, payload) => call({ mockName: 'updateReport', mockParams: { id, ...payload, token: getToken() }, method: 'put', path: '/reports/' + id, data: payload }),
  deleteReport: (id) => call({ mockName: 'deleteReport', mockParams: { id }, method: 'delete', path: '/reports/' + id }),

  // 评价
  createAssessment: (id, payload) => call({ mockName: 'createAssessment', mockParams: { id, ...payload, token: getToken() }, method: 'post', path: `/reports/${id}/assessments`, data: payload }),
  listAssessments: (id) => call({ mockName: 'listAssessments', mockParams: { id }, method: 'get', path: `/reports/${id}/assessments` }),
  getAssessment: (id) => call({ mockName: 'getAssessment', mockParams: { id }, method: 'get', path: '/assessments/' + id }),
  updateAssessment: (id, payload) => call({ mockName: 'updateAssessment', mockParams: { id, ...payload, token: getToken() }, method: 'put', path: '/assessments/' + id, data: payload }),

  // 日志
  listLogs: (params) => call({ mockName: 'listLogs', mockParams: params, method: 'get', path: '/logs', data: params }),
  reportLogs: (id) => call({ mockName: 'reportLogs', mockParams: { id }, method: 'get', path: `/reports/${id}/logs` }),

  // 统计
  statsOverview: () => call({ mockName: 'statsOverview', method: 'get', path: '/stats/overview' }),
  statsByGrade: () => call({ mockName: 'statsByGrade', method: 'get', path: '/stats/by-grade' }),
  statsByDrug: (limit = 10) => call({ mockName: 'statsByDrug', mockParams: { limit }, method: 'get', path: '/stats/by-drug', data: { limit } }),
  statsTrend: (months = 6) => call({ mockName: 'statsTrend', mockParams: { months }, method: 'get', path: '/stats/trend', data: { months } })
}
