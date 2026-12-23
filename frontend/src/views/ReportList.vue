<template>
  <div>
    <div class="page-head">
      <div>
        <h1 class="page-title">报告管理</h1>
        <p class="page-sub">不良反应事件上报记录 · 支持检索、筛选与追溯</p>
      </div>
      <el-button type="primary" :icon="Plus" @click="$router.push('/reports/new')">新建报告</el-button>
    </div>

    <div class="card assess-guide" v-if="assessFocus">
      <div class="guide-icon"><el-icon><TrendCharts /></el-icon></div>
      <div class="guide-body">
        <div class="guide-title">因果评价工作台</div>
        <div class="guide-desc">在下方列表点击目标报告的「评价」按钮，进入 Naranjo 量表打分。分数由后端计算，支持再次进入修改并全程留痕。</div>
      </div>
      <el-button @click="$router.push('/reports')">返回普通列表</el-button>
    </div>

    <div class="card filter-card">
      <el-form :inline="true" @submit.prevent>
        <el-form-item label="关键词">
          <el-input v-model="filters.keyword" placeholder="药品名 / 报告编号 / 患者编号" clearable :prefix-icon="Search" style="width:240px" @keyup.enter="doSearch" />
        </el-form-item>
        <el-form-item label="评价分级">
          <el-select v-model="filters.grade" placeholder="全部分级" clearable style="width:130px">
            <el-option v-for="(n,g) in GRADE_NAME" :key="g" :label="n" :value="Number(g)" />
          </el-select>
        </el-form-item>
        <el-form-item label="发生日期">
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
        <span class="total">共 <b class="mono">{{ total }}</b> 条记录</span>
        <span class="muted tip">点击报告编号查看详情</span>
      </div>

      <el-table :data="list" v-loading="loading" stripe style="width:100%" row-key="id">
        <el-table-column prop="report_no" label="报告编号" width="150">
          <template #default="{ row }">
            <router-link :to="'/reports/'+row.id" class="link mono">{{ row.report_no }}</router-link>
          </template>
        </el-table-column>
        <el-table-column prop="patient_code" label="患者编号" width="120">
          <template #default="{ row }"><span class="mono">{{ row.patient_code }}</span></template>
        </el-table-column>
        <el-table-column prop="drug_name" label="可疑药品" min-width="120" />
        <el-table-column prop="onset_date" label="发生日期" width="120">
          <template #default="{ row }"><span class="mono">{{ row.onset_date }}</span></template>
        </el-table-column>
        <el-table-column prop="outcome" label="结局" width="100">
          <template #default="{ row }">{{ OUTCOME_NAME[row.outcome] || '—' }}</template>
        </el-table-column>
        <el-table-column label="评价结果" width="150">
          <template #default="{ row }">
            <div v-if="row.grade" class="grade-cell">
              <span class="grade-badge" :class="'grade-'+row.grade"><span class="grade-dot"></span>{{ GRADE_NAME[row.grade] }}</span>
              <span class="score mono">{{ row.total_score }}分</span>
            </div>
            <span v-else class="muted">未评价</span>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="上报时间" width="160">
          <template #default="{ row }"><span class="muted">{{ formatDateTime(row.created_at) }}</span></template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="$router.push('/reports/'+row.id+'/assess')">评价</el-button>
            <el-button link type="primary" size="small" @click="$router.push('/reports/'+row.id)">详情</el-button>
            <el-button link type="danger" size="small" @click="confirmDelete(row)">删除</el-button>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty description="暂无符合条件的报告" />
        </template>
      </el-table>

      <div class="pager">
        <el-pagination
          v-model:current-page="page" v-model:page-size="size"
          :page-sizes="[10,20,50,100]" :total="total" layout="total, sizes, prev, pager, next, jumper"
          @size-change="load" @current-change="load"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search, RefreshLeft, TrendCharts } from '@element-plus/icons-vue'
import { api } from '@/api'

const route = useRoute()
const assessFocus = computed(() => route.query.focus === 'assess')
import { GRADE_NAME, OUTCOME_NAME, formatDateTime } from '@/utils/format'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(10)
const dateRange = ref([])
const filters = reactive({ keyword: '', grade: null })

async function load() {
  loading.value = true
  const params = {
    page: page.value, size: size.value,
    keyword: filters.keyword || '', grade: filters.grade || ''
  }
  if (dateRange.value?.length === 2) {
    params.startDate = dateRange.value[0]
    params.endDate = dateRange.value[1]
  }
  const res = await api.listReports(params)
  loading.value = false
  if (res.code === 0) {
    list.value = res.data.list
    total.value = res.data.total
  } else {
    ElMessage.error(res.message)
  }
}
function doSearch() { page.value = 1; load() }
function resetFilter() {
  filters.keyword = ''; filters.grade = null; dateRange.value = []
  doSearch()
}
async function confirmDelete(row) {
  try {
    await ElMessageBox.confirm(
      `确认删除报告 ${row.report_no}？该报告的评价记录也会一并删除，操作不可恢复。`,
      '删除确认', { type: 'warning', confirmButtonText: '确认删除', cancelButtonText: '取消' }
    )
    const res = await api.deleteReport(row.id)
    if (res.code === 0) { ElMessage.success('删除成功'); load() }
    else ElMessage.error(res.message)
  } catch (e) { /* 用户取消 */ }
}
onMounted(load)
</script>

<style scoped>
.assess-guide { display: flex; align-items: center; gap: 14px; padding: 14px 18px; margin-bottom: 16px; background: linear-gradient(135deg, #f0fdfa, #f8fdfc); border-color: #d7f0ec; }
.guide-icon { width: 40px; height: 40px; border-radius: 9px; background: var(--brand); color: #fff; display: flex; align-items: center; justify-content: center; font-size: 19px; flex: none; }
.guide-body { flex: 1; }
.guide-title { font-size: 14px; font-weight: 700; color: var(--brand-dark); }
.guide-desc { font-size: 12px; color: var(--ink-2); margin-top: 3px; line-height: 1.6; }
.filter-card { padding: 16px 20px 4px; margin-bottom: 16px; }
.filter-card :deep(.el-form-item) { margin-bottom: 14px; }
.table-card { padding: 4px 0 0; }
.table-toolbar { display: flex; justify-content: space-between; align-items: center; padding: 14px 20px 10px; }
.total { font-size: 13px; color: var(--ink-2); }
.total b { color: var(--brand); }
.tip { font-size: 12px; }
.link { color: var(--brand); font-weight: 600; }
.link:hover { text-decoration: underline; }
.grade-cell { display: flex; align-items: center; gap: 8px; }
.score { font-size: 12px; color: var(--ink-3); }
.pager { display: flex; justify-content: flex-end; padding: 16px 20px; }
</style>
