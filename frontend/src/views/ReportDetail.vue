<template>
  <div v-loading="loading">
    <div class="page-head">
      <div class="head-left">
        <el-button :icon="ArrowLeft" text @click="$router.back()" />
        <div>
          <h1 class="page-title">{{ report.report_no || '报告详情' }}</h1>
          <p class="page-sub">上报于 {{ formatDateTime(report.created_at) }}</p>
        </div>
      </div>
      <div class="head-actions">
        <el-button type="primary" :icon="Edit" @click="$router.push('/reports/'+id+'/assess')">因果评价</el-button>
      </div>
    </div>

    <template v-if="report.id">
      <div class="card info-card">
        <div class="card-title"><el-icon><Document /></el-icon> 基本信息</div>
        <el-descriptions :column="3" border>
          <el-descriptions-item label="报告编号"><span class="mono">{{ report.report_no }}</span></el-descriptions-item>
          <el-descriptions-item label="患者编号"><span class="mono">{{ report.patient_code }}</span></el-descriptions-item>
          <el-descriptions-item label="性别 / 年龄">{{ GENDER_NAME[report.patient_gender] }} / {{ report.patient_age || '—' }} 岁</el-descriptions-item>
          <el-descriptions-item label="可疑药品">{{ report.drug_name }}</el-descriptions-item>
          <el-descriptions-item label="药品批号"><span class="mono">{{ report.drug_batch || '—' }}</span></el-descriptions-item>
          <el-descriptions-item label="反应发生日期"><span class="mono">{{ report.onset_date }}</span></el-descriptions-item>
          <el-descriptions-item label="转归结局">{{ OUTCOME_NAME[report.outcome] || '—' }}</el-descriptions-item>
          <el-descriptions-item label="最新分级">
            <span v-if="report.assessments?.length" class="grade-badge" :class="'grade-'+GRADE_OF(report)"><span class="grade-dot"></span>{{ GRADE_NAME[GRADE_OF(report)] }}</span>
            <span v-else class="muted">未评价</span>
          </el-descriptions-item>
          <el-descriptions-item label="累计评价"><b class="mono">{{ report.assessments?.length || 0 }}</b> 次</el-descriptions-item>
          <el-descriptions-item label="反应描述" :span="3">{{ report.reaction_desc }}</el-descriptions-item>
        </el-descriptions>
      </div>

      <div class="timeline-grid">
        <div class="card tl-card">
          <div class="card-title"><el-icon><TrendCharts /></el-icon> 评价历史 <span class="count">{{ assessments.length }}</span></div>
          <el-timeline v-if="assessments.length">
            <el-timeline-item v-for="a in assessments" :key="a.id" :timestamp="formatDateTime(a.created_at)" placement="top" :color="GRADE_HEX[a.grade]">
              <div class="tl-item">
                <div class="tl-row">
                  <span class="grade-badge" :class="'grade-'+a.grade"><span class="grade-dot"></span>{{ GRADE_NAME[a.grade] }}</span>
                  <b class="tl-score mono">{{ a.total_score }} 分</b>
                  <el-button link type="primary" size="small" @click="openAssessment(a.id)">查看详情</el-button>
                </div>
                <div class="tl-assessor">评价人：{{ a.assessor_name || '药师' }}</div>
                <div class="tl-comment" v-if="a.comment">{{ a.comment }}</div>
              </div>
            </el-timeline-item>
          </el-timeline>
          <el-empty v-else description="尚无评价记录" :image-size="70" />
        </div>

        <div class="card tl-card">
          <div class="card-title"><el-icon><Lock /></el-icon> 操作历史 <span class="count">{{ logs.length }}</span></div>
          <el-timeline v-if="logs.length">
            <el-timeline-item v-for="l in logs" :key="l.id" :timestamp="formatDateTime(l.created_at)" placement="top" color="#0d9488">
              <div class="tl-item">
                <div class="tl-row">
                  <b>{{ l.operation }}</b>
                  <el-tag size="small" :type="moduleType(l.module)">{{ MODULE_NAME[l.module] || l.module }}</el-tag>
                </div>
                <div class="tl-assessor">操作人：{{ l.operator_name }} · IP {{ l.ip }}</div>
                <div class="tl-comment" v-if="l.detail">{{ l.detail }}</div>
              </div>
            </el-timeline-item>
          </el-timeline>
          <el-empty v-else description="尚无操作记录" :image-size="70" />
        </div>
      </div>
    </template>

    <!-- 评价详情抽屉 -->
    <el-drawer v-model="drawer" title="评价明细" size="440px">
      <template v-if="detail">
        <div class="drawer-result">
          <div class="drawer-grade" :class="'grade-'+detail.grade">{{ GRADE_NAME[detail.grade] }}</div>
          <div class="drawer-score"><b class="mono">{{ detail.total_score }}</b> 分 / Naranjo 量表</div>
        </div>
        <div class="drawer-meta">
          <div><span>评价人</span>{{ detail.assessor_name || '药师' }}</div>
          <div><span>时间</span>{{ formatDateTime(detail.created_at) }}</div>
        </div>
        <div class="drawer-section">十题作答明细</div>
        <div class="ans-list">
          <div class="ans-row" v-for="q in QUESTIONS" :key="q.key">
            <span class="ans-q">{{ q.text }}</span>
            <el-tag size="small" :type="answerType(detail[q.key])">{{ answerLabel(detail[q.key]) }}</el-tag>
          </div>
        </div>
        <div class="drawer-section" v-if="detail.comment">评价备注</div>
        <div class="drawer-comment" v-if="detail.comment">{{ detail.comment }}</div>
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, Edit, Document, TrendCharts, Lock } from '@element-plus/icons-vue'
import { api } from '@/api'
import { GRADE_NAME, OUTCOME_NAME, GENDER_NAME, MODULE_NAME, formatDateTime } from '@/utils/format'
import { QUESTIONS } from '@/api/mock'

const route = useRoute()
const id = route.params.id
const loading = ref(false)
const report = ref({})
const assessments = ref([])
const logs = ref([])
const drawer = ref(false)
const detail = ref(null)
const GRADE_HEX = { 1: '#d92d20', 2: '#e07b16', 3: '#d9a441', 4: '#94a3b8' }
const GRADE_OF = (r) => r.assessments?.[0]?.grade
const moduleType = (m) => ({ auth: 'info', report: 'success', assessment: 'warning' }[m] || 'info')
const answerLabel = (v) => ({ 1: '是', 2: '否', 3: '不知道' }[v] || '—')
const answerType = (v) => ({ 1: 'success', 2: 'danger', 3: 'info' }[v] || 'info')

async function load() {
  loading.value = true
  const [r, a, l] = await Promise.all([api.getReport(id), api.listAssessments(id), api.reportLogs(id)])
  loading.value = false
  if (r.code === 0) report.value = r.data
  else ElMessage.error(r.message)
  if (a.code === 0) assessments.value = a.data
  if (l.code === 0) logs.value = l.data
}
async function openAssessment(aid) {
  const res = await api.getAssessment(aid)
  if (res.code === 0) { detail.value = res.data; drawer.value = true }
  else ElMessage.error(res.message)
}
onMounted(load)
</script>

<style scoped>
.head-left { display: flex; align-items: center; gap: 8px; }
.head-actions { display: flex; gap: 10px; }
.info-card { padding: 18px 22px; margin-bottom: 16px; }
.card-title { display: flex; align-items: center; gap: 7px; font-size: 14px; font-weight: 600; margin-bottom: 18px; }
.card-title .el-icon { color: var(--brand); font-size: 16px; }
.count { font-size: 11px; color: var(--ink-3); background: #f3f4f6; padding: 1px 8px; border-radius: 10px; font-weight: 500; }
.timeline-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.tl-card { padding: 18px 22px; min-height: 260px; }
.tl-item { font-size: 13px; }
.tl-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.tl-score { color: var(--ink); }
.tl-assessor { color: var(--ink-3); font-size: 12px; margin-top: 6px; }
.tl-comment { color: var(--ink-2); font-size: 12px; margin-top: 4px; padding: 7px 10px; background: #f8fafb; border-radius: 6px; }
.drawer-result { text-align: center; padding: 12px 0 20px; }
.drawer-grade { display: inline-block; padding: 6px 22px; border-radius: 22px; font-size: 18px; font-weight: 700; }
.drawer-score { margin-top: 12px; color: var(--ink-3); font-size: 13px; }
.drawer-score b { font-size: 26px; color: var(--ink); }
.drawer-meta { display: flex; gap: 30px; padding: 14px 0; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); font-size: 13px; }
.drawer-meta span { color: var(--ink-3); margin-right: 8px; }
.drawer-section { font-size: 13px; font-weight: 600; margin: 22px 0 12px; }
.ans-row { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 9px 0; border-bottom: 1px dashed var(--line); font-size: 13px; }
.ans-q { color: var(--ink-2); }
.drawer-comment { padding: 12px; background: #f8fafb; border-radius: 7px; font-size: 13px; color: var(--ink-2); line-height: 1.6; }
@media (max-width: 1100px) { .timeline-grid { grid-template-columns: 1fr; } }
</style>
