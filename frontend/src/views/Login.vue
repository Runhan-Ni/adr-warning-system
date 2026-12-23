<template>
  <div class="login-page">
    <div class="login-left">
      <div class="brand-block">
        <div class="brand-mark">ADR</div>
        <div>
          <div class="brand-name">药品不良反应监测平台</div>
          <div class="brand-en">Adverse Drug Reaction · Causality Assessment</div>
        </div>
      </div>
      <div class="hero-copy">
        <h1>让每一次不良反应<br/>都有据可依</h1>
        <p>基于 Naranjo 量表，将主观临床判断转化为可计算、可追溯的因果评价结论，守护用药安全。</p>
      </div>
      <div class="feature-list">
        <div class="feature"><span class="f-ico">01</span><div><b>标准化上报</b><small>结构化采集，患者信息脱敏</small></div></div>
        <div class="feature"><span class="f-ico">02</span><div><b>量化评价</b><small>十题量表，自动分级判定</small></div></div>
        <div class="feature"><span class="f-ico">03</span><div><b>全程追溯</b><small>关键操作留痕，安全审计</small></div></div>
      </div>
      <div class="left-foot">数据本地化部署 · 传输加密 · 权限分级</div>
    </div>

    <div class="login-right">
      <div class="login-card">
        <div class="login-head">
          <h2>账号登录</h2>
          <p>请使用分配的账号登录系统</p>
        </div>
        <el-form ref="formRef" :model="form" :rules="rules" size="large" @keyup.enter="submit">
          <el-form-item prop="username">
            <el-input v-model="form.username" placeholder="请输入用户名" :prefix-icon="User" clearable />
          </el-form-item>
          <el-form-item prop="password">
            <el-input v-model="form.password" type="password" placeholder="请输入密码" :prefix-icon="Lock" show-password clearable />
          </el-form-item>
          <el-button class="submit-btn" type="primary" :loading="loading" @click="submit" size="large">
            登 录
          </el-button>
        </el-form>
        <div class="demo-accounts">
          <div class="demo-title">演示账号（密码均为 123456）</div>
          <div class="accounts">
            <el-button text size="small" v-for="a in accounts" :key="a.username" @click="fill(a.username)">
              {{ a.label }} <span class="acc-name">{{ a.username }}</span>
            </el-button>
          </div>
        </div>
      </div>
      <div class="login-foot">© {{ year }} ADR 上报与因果评价系统 · 医疗数据安全示范</div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { useAuth } from '@/store/auth'

const router = useRouter()
const route = useRoute()
const { login } = useAuth()
const formRef = ref()
const loading = ref(false)
const form = ref({ username: '', password: '' })
const year = new Date().getFullYear()
const accounts = [
  { label: '管理员', username: 'admin' },
  { label: '药师', username: 'pharm01' },
  { label: '上报员', username: 'reporter01' }
]
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}
function fill(u) { form.value.username = u; form.value.password = '123456' }
async function submit() {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    loading.value = true
    const res = await login(form.value.username, form.value.password)
    loading.value = false
    if (res.code === 0) {
      ElMessage.success('登录成功')
      router.push(route.query.redirect || '/dashboard')
    } else {
      ElMessage.error(res.message || '登录失败')
    }
  })
}
</script>

<style scoped>
.login-page { min-height: 100vh; display: flex; }
.login-left {
  width: 46%; min-height: 100vh; color: #fff; padding: 48px 56px;
  background: linear-gradient(155deg, #0f3b39 0%, #0d2f2e 55%, #0b2625 100%);
  position: relative; overflow: hidden; display: flex; flex-direction: column;
}
.login-left::after {
  content: ''; position: absolute; right: -140px; bottom: -160px;
  width: 420px; height: 420px; border-radius: 50%;
  background: radial-gradient(circle, rgba(20,184,166,.18), transparent 70%);
}
.brand-block { display: flex; align-items: center; gap: 13px; position: relative; z-index: 1; }
.brand-mark {
  width: 42px; height: 42px; border-radius: 10px; background: #14b8a6;
  font-weight: 800; font-size: 14px; display: flex; align-items: center; justify-content: center;
  box-shadow: 0 4px 14px rgba(20,184,166,.4);
}
.brand-name { font-size: 16px; font-weight: 700; }
.brand-en { font-size: 10px; color: #7fa39f; letter-spacing: .3px; margin-top: 2px; }
.hero-copy { margin-top: auto; position: relative; z-index: 1; }
.hero-copy h1 { font-size: 38px; line-height: 1.35; font-weight: 700; margin: 0 0 18px; letter-spacing: .5px; }
.hero-copy p { color: #a8c5c1; font-size: 14px; line-height: 1.8; max-width: 420px; margin: 0; }
.feature-list { margin: 40px 0 56px; display: flex; flex-direction: column; gap: 18px; position: relative; z-index: 1; }
.feature { display: flex; align-items: center; gap: 14px; }
.f-ico {
  width: 34px; height: 34px; border-radius: 8px; flex: none;
  border: 1px solid rgba(20,184,166,.4); color: #5eead4;
  display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: 700;
}
.feature b { display: block; font-size: 14px; font-weight: 600; }
.feature small { display: block; color: #7fa39f; font-size: 12px; margin-top: 2px; }
.left-foot { position: relative; z-index: 1; color: #5f8581; font-size: 11px; letter-spacing: .5px; }

.login-right { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 40px; }
.login-card { width: 100%; max-width: 400px; }
.login-head { margin-bottom: 28px; }
.login-head h2 { font-size: 26px; margin: 0 0 8px; color: var(--ink); }
.login-head p { color: var(--ink-3); font-size: 13px; margin: 0; }
.submit-btn { width: 100%; margin-top: 6px; height: 44px; font-weight: 600; letter-spacing: 2px; }
.demo-accounts { margin-top: 28px; padding: 16px 18px; background: #f8fafb; border: 1px dashed var(--line); border-radius: 8px; }
.demo-title { font-size: 12px; color: var(--ink-3); margin-bottom: 8px; }
.accounts { display: flex; flex-wrap: wrap; gap: 4px; }
.accounts .el-button { padding: 4px 8px; font-size: 12px; color: var(--ink-2); }
.acc-name { color: var(--brand); margin-left: 4px; font-family: monospace; }
.login-foot { margin-top: 40px; color: #9ca3af; font-size: 11px; text-align: center; }
@media (max-width: 900px) { .login-left { display: none; } }
</style>
