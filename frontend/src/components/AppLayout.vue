<template>
  <el-container class="layout">
    <el-aside width="228px" class="aside">
      <div class="logo">
        <div class="logo-mark">ADR</div>
        <div class="logo-text">
          <div class="logo-title">不良反应监测</div>
          <div class="logo-sub">因果评价系统</div>
        </div>
      </div>
      <el-menu
        :default-active="activeMenu"
        router
        class="side-menu"
        background-color="#0f2b2a"
        text-color="#b9d4d0"
        active-text-color="#ffffff"
      >
        <div class="menu-group">统计报表</div>
        <el-menu-item index="/dashboard">
          <el-icon><DataBoard /></el-icon><span>数据仪表盘</span>
        </el-menu-item>
        <div class="menu-group">事件上报</div>
        <el-menu-item index="/reports">
          <el-icon><Document /></el-icon><span>报告管理</span>
        </el-menu-item>
        <el-menu-item index="/reports/new">
          <el-icon><EditPen /></el-icon><span>新建报告</span>
        </el-menu-item>
        <div class="menu-group">因果评价</div>
        <el-menu-item index="/reports?focus=assess">
          <el-icon><TrendCharts /></el-icon><span>评价工作台</span>
        </el-menu-item>
        <div class="menu-group" v-if="canViewLogs">记录追溯</div>
        <el-menu-item index="/logs" v-if="canViewLogs">
          <el-icon><Lock /></el-icon><span>日志审计</span>
        </el-menu-item>
      </el-menu>
      <div class="aside-foot">
        <div class="aside-foot-dot"></div>
        <span>数据本地化 · 脱敏存储</span>
      </div>
    </el-aside>

    <el-container class="main-wrap">
      <el-header class="topbar">
        <div class="crumb">
          <span class="crumb-root">ADR 系统</span>
          <el-icon class="crumb-sep"><ArrowRight /></el-icon>
          <span class="crumb-current">{{ currentTitle }}</span>
        </div>
        <div class="top-right">
          <span class="sys-status"><span class="status-dot"></span>系统运行正常</span>
          <el-divider direction="vertical" />
          <el-dropdown @command="onCommand">
            <div class="user-chip">
              <div class="avatar">{{ (user.realName || user.username || 'U').slice(0, 1) }}</div>
              <div class="user-meta">
                <div class="user-name">{{ user.realName || user.username }}</div>
                <div class="user-role">{{ roleName(user.role) }}</div>
              </div>
              <el-icon class="user-caret"><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="mode">
                  <el-icon><Connection /></el-icon>{{ isDemo ? '切到真实后端' : '切到演示数据' }}
                </el-dropdown-item>
                <el-dropdown-item command="reset" v-if="isDemo" divided>
                  <el-icon><Refresh /></el-icon>重置演示数据
                </el-dropdown-item>
                <el-dropdown-item command="logout" divided>
                  <el-icon><SwitchButton /></el-icon>退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <div v-if="isDemo" class="demo-banner">
        <el-icon><InfoFilled /></el-icon>
        <span>当前为<strong>演示数据模式</strong>（未检测到后端服务）——所有操作基于本地模拟数据，功能与真实接口一致，可放心演示。</span>
        <el-button link type="primary" size="small" @click="switchMode">尝试连接真实后端</el-button>
      </div>

      <el-main class="content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  DataBoard, Document, EditPen, Lock, ArrowRight, ArrowDown,
  Connection, Refresh, SwitchButton, InfoFilled, TrendCharts
} from '@element-plus/icons-vue'
import { useAuth, roleName } from '@/store/auth'
import { isDemo, setDemoMode, resetDemo, detect } from '@/api'

const route = useRoute()
const router = useRouter()
const { state: auth, canViewLogs, logout } = useAuth()
const user = computed(() => auth.user || {})
const activeMenu = computed(() => route.query.focus === 'assess' ? '/reports?focus=assess' : route.path)
const currentTitle = computed(() => route.meta.title || '工作台')

async function onCommand(cmd) {
  if (cmd === 'logout') {
    await ElMessageBox.confirm('确认退出登录？', '提示', { type: 'warning' })
    logout(); router.push('/login')
  } else if (cmd === 'mode') {
    await switchMode()
  } else if (cmd === 'reset') {
    await ElMessageBox.confirm('将清空本地操作并恢复初始演示数据，确认？', '重置演示数据', { type: 'warning' })
    resetDemo(); ElMessage.success('演示数据已重置'); router.go(0)
  }
}
async function switchMode() {
  const target = !isDemo()
  await setDemoMode(target)
  await detect(true)
  ElMessage.success(target ? '已切换到演示数据模式' : '已切换到真实后端模式')
  router.go(0)
}
</script>

<style scoped>
.layout { height: 100vh; }
.aside {
  background: #0f2b2a; display: flex; flex-direction: column; overflow: hidden;
}
.logo {
  height: 64px; display: flex; align-items: center; gap: 11px;
  padding: 0 18px; border-bottom: 1px solid rgba(255,255,255,.07); flex: none;
}
.logo-mark {
  width: 36px; height: 36px; border-radius: 9px; flex: none;
  background: linear-gradient(135deg, #14b8a6, #0d9488);
  color: #fff; font-weight: 800; font-size: 13px; letter-spacing: .5px;
  display: flex; align-items: center; justify-content: center;
  box-shadow: 0 2px 8px rgba(13,148,136,.35);
}
.logo-title { color: #fff; font-size: 14px; font-weight: 700; line-height: 1.3; }
.logo-sub { color: #7fa39f; font-size: 11px; }
.side-menu { flex: 1; border: none; padding: 8px 0; overflow-y: auto; }
.side-menu :deep(.el-menu-item) { height: 44px; line-height: 44px; margin: 2px 10px; border-radius: 8px; }
.side-menu :deep(.el-menu-item.is-active) { background: rgba(20,184,166,.18) !important; font-weight: 600; }
.side-menu :deep(.el-menu-item .el-icon) { font-size: 17px; }
.menu-group {
  padding: 16px 20px 6px; font-size: 11px; color: #5f8581;
  letter-spacing: 1px; font-weight: 600;
}
.aside-foot {
  flex: none; padding: 14px 18px; border-top: 1px solid rgba(255,255,255,.07);
  color: #7fa39f; font-size: 11px; display: flex; align-items: center; gap: 7px;
}
.aside-foot-dot { width: 6px; height: 6px; border-radius: 50%; background: #14b8a6; }

.main-wrap { background: var(--bg); }
.topbar {
  height: 64px; background: #fff; border-bottom: 1px solid var(--line);
  display: flex; align-items: center; justify-content: space-between; padding: 0 24px;
}
.crumb { display: flex; align-items: center; gap: 8px; font-size: 14px; }
.crumb-root { color: var(--ink-3); }
.crumb-sep { color: #cbd5e1; }
.crumb-current { color: var(--ink); font-weight: 600; }
.top-right { display: flex; align-items: center; gap: 6px; }
.sys-status { font-size: 12px; color: var(--ink-3); display: flex; align-items: center; gap: 6px; margin-right: 8px; }
.status-dot { width: 7px; height: 7px; border-radius: 50%; background: #10b981; box-shadow: 0 0 0 3px #d1fae5; }
.user-chip { display: flex; align-items: center; gap: 10px; cursor: pointer; padding: 4px 6px; border-radius: 8px; outline: none; }
.user-chip:hover { background: #f3f4f6; }
.avatar {
  width: 34px; height: 34px; border-radius: 50%; background: var(--brand);
  color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 600; font-size: 14px;
}
.user-name { font-size: 13px; font-weight: 600; color: var(--ink); }
.user-role { font-size: 11px; color: var(--ink-3); }
.user-caret { color: var(--ink-3); font-size: 12px; }
.content { padding: 22px 24px 32px; overflow-y: auto; }
</style>
