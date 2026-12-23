<template>
  <div>
    <div class="page-head">
      <div>
        <h1 class="page-title">日志审计</h1>
        <p class="page-sub">关键操作全程留痕 · 支持按模块、操作人、日期追溯</p>
      </div>
      <div class="audit-badge"><el-icon><Lock /></el-icon> 安全审计</div>
    </div>

    <div class="card filter-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item label="模块">
          <el-select v-model="filters.module" placeholder="全部模块" clearable style="width:140px">
            <el-option v-for="(n,m) in MODULE_NAME" :key="m" :label="n" :value="m" />
          </el-select>
        </el-form-item>
        <el-form-item label="操作人ID">
          <el-input v-model="filters.operatorId" placeholder="如 2" clearable style="width:110px" />
        </el-form-item>
        <el-form-item label="日期">
          <el-date-picker v-model="dateRange" type="daterange" value-format="YYYY-MM-DD" range-separator="至" start-placeholder="开始" end-placeholder="结束" style="width:250px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :icon="Search" @click="doSearch">查询</el-button>
          <el-button :icon="RefreshLeft" @click="resetFilter">重置</el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="card table-card">
      <div class="table-toolbar">
        <span class="total">共 <b class="mono">{{ total }}</b> 条操作记录</span>
        <span class="muted tip">日志按时间倒序 · 不可篡改</span>
      </div>
      <el-table :data="list" v-loading="loading" stripe style="width:100%" row-key="id">
        <el-table-column prop="id" label="ID" width="70">
          <template #default="{ row }"><span class="mono muted">#{{ row.id }}</span></template>
        </el-table-column>
        <el-table-column prop="operator_name" label="操作人" width="110">
          <template #default="{ row }"><span class="operator">{{ row.operator_name }}</span></template>
        </el-table-column>
        <el-table-column prop="module" label="模块" width="110">
          <template #default="{ row }"><el-tag size="small" :type="moduleType(row.module)">{{ MODULE_NAME[row.module] || row.module }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="operation" label="操作" width="140" />
        <el-table-column prop="detail" label="详情" min-width="240" show-overflow-tooltip />
        <el-table-column prop="ip" label="IP" width="120">
          <template #default="{ row }"><span class="mono muted">{{ row.ip }}</span></template>
        </el-table-column>
        <el-table-column prop="created_at" label="操作时间" width="170">
          <template #default="{ row }"><span class="mono">{{ formatDateTime(row.created_at) }}</span></template>
        </el-table-column>
        <template #empty><el-empty description="暂无符合条件的日志" /></template>
      </el-table>
      <div class="pager">
        <el-pagination
          v-model:current-page="page" v-model:page-size="size"
          :page-sizes="[20,50,100]" :total="total" layout="total, sizes, prev, pager, next, jumper"
          @size-change="load" @current-change="load"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, RefreshLeft, Lock } from '@element-plus/icons-vue'
import { api } from '@/api'
import { MODULE_NAME, formatDateTime } from '@/utils/format'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(20)
const dateRange = ref([])
const filters = reactive({ module: '', operatorId: '' })
const moduleType = (m) => ({ auth: 'info', report: 'success', assessment: 'warning' }[m] || 'info')

async function load() {
  loading.value = true
  const params = { page: page.value, size: size.value, module: filters.module || '', operatorId: filters.operatorId || '' }
  if (dateRange.value?.length === 2) { params.startDate = dateRange.value[0]; params.endDate = dateRange.value[1] }
  const res = await api.listLogs(params)
  loading.value = false
  if (res.code === 0) { list.value = res.data.list; total.value = res.data.total }
  else ElMessage.error(res.message)
}
function doSearch() { page.value = 1; load() }
function resetFilter() { filters.module = ''; filters.operatorId = ''; dateRange.value = []; doSearch() }
onMounted(load)
</script>

<style scoped>
.audit-badge { display: flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 600; color: var(--brand-dark); background: var(--brand-50); border: 1px solid #d7f0ec; padding: 8px 14px; border-radius: 8px; }
.filter-card { padding: 16px 20px 4px; margin-bottom: 16px; }
.filter-card :deep(.el-form-item) { margin-bottom: 14px; }
.table-card { padding: 4px 0 0; }
.table-toolbar { display: flex; justify-content: space-between; align-items: center; padding: 14px 20px 10px; }
.total { font-size: 13px; color: var(--ink-2); }
.total b { color: var(--brand); }
.tip { font-size: 12px; }
.operator { font-weight: 600; color: var(--ink); }
.pager { display: flex; justify-content: flex-end; padding: 16px 20px; }
</style>
