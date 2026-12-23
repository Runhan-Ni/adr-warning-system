import { reactive, computed } from 'vue'
import { api, getToken, setToken } from '@/api'

const USER_KEY = 'adr_user'

function loadUser() {
  try { return JSON.parse(localStorage.getItem(USER_KEY) || 'null') } catch (e) { return null }
}

const state = reactive({
  user: loadUser(),
  token: getToken(),
  ready: false
})

export const roleName = (role) => ({ 1: '上报员', 2: '药师', 3: '管理员' }[role] || '未知')
export const canViewLogs = computed(() => (state.user?.role || 0) >= 2)

export function useAuth() {
  const isLogin = computed(() => !!state.token && !!state.user)

  async function login(username, password) {
    const res = await api.login(username, password)
    if (res.code === 0) {
      state.token = res.data.token
      state.user = res.data.user
      setToken(res.data.token)
      localStorage.setItem(USER_KEY, JSON.stringify(res.data.user))
    }
    return res
  }

  async function restore() {
    if (state.token && !state.user) {
      const res = await api.me()
      if (res.code === 0) {
        state.user = res.data
        localStorage.setItem(USER_KEY, JSON.stringify(res.data))
      } else {
        logout()
      }
    }
    state.ready = true
  }

  function logout() {
    api.logout().catch(() => {})
    state.token = ''
    state.user = null
    setToken('')
    localStorage.removeItem(USER_KEY)
  }

  return { state, isLogin, canViewLogs, login, logout, restore }
}
