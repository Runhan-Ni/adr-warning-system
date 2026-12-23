<template>
  <div v-loading="loading">
    <div class="page-head">
      <div class="head-left">
        <el-button :icon="ArrowLeft" text @click="$router.back()" />
        <div>
          <h1 class="page-title">Naranjo 因果评价</h1>
          <p class="page-sub">{{ report.report_no }} · {{ report.drug_name }} · 逐题作答，系统自动判定</p>
        </div>
      </div>
      <el-tag v-if="isEdit" type="warning" size="large">修改评价模式</el-tag>
    </div>

    <div class="assess-layout">
      <!-- 左：题目区 -->
      <div class="card questions-card">
        <div class="q-intro">
          <div class="q-intro-title">Naranjo 药物不良反应概率量表</div>
          <p>请针对本报告逐题作答，每题选择 <b>是 / 否 / 不知道</b>。分值含义即时显示，最终分数与分级由后端按标准量表计算。</p>
          <div class="progress-line">
            <span>作答进度</span>
            <el-progress :percentage="answeredCount * 10" :stroke-width="10" :show-text="false" :color="answeredCount === 10 ? '#0d9488' : '#5eb8ae'" style="flex:1" />
            <b class="mono">{{ answeredCount }}/10</b>
          </div>
        </div>

        <div v-for="group in groupedQuestions" :key="group.name" class="q-group">
          <div class="group-head">
            <span class="group-bar"></span>{{ group.name }}
            <span class="group-count">{{ group.items.length }} 题</span>
          </div>
          <div v-for="q in group.items" :key="q.key" class="q-row" :class="{ answered: answers[q.key] }">
            <div class="q-main">
              <div class="q-no">{{ q.index }}</div>
              <div class="q-text">{{ q.text }}</div>
            </div>
            <div class="q-options">
              <el-button
                v-for="opt in options" :key="opt.value"
                :class="['opt-btn', { active: answers[q.key] === opt.value }]"
                @click="choose(q.key, opt.value)"
              >
                <span class="opt-label">{{ opt.label }}</span>
                <span class="opt-score" :class="scoreClass(q.key, opt.value)">{{ scoreText(q.key, opt.value) }}</span>
              </el-button>
            </div>
          </div>
        </div>

        <div class="comment-block">
          <div class="comment-label">评价备注 <span class="muted">（选填）</span></div>
          <el-input v-model="comment" type="textarea" :rows="3" maxlength="500" show-word-limit placeholder="补充说明判断依据，如：有时间关系且有文献报道支持" />
        </div>
      </div>

      <!-- 右：实时计分卡 -->
      <div class="side-col">
        <div class="card score-card">
          <div class="score-title"><el-icon><DataLine /></el-icon> 实时计分卡</div>
          <div class="score-ring">
            <el-progress type="circle" :percentage="answeredCount * 10" :width="118" :stroke-width="9" :color="answeredCount === 10 ? '#0d9488' : '#86cbc3'">
              <template #default="{ percentage }">
                <div class="ring-inner">
                  <b class="mono">{{ preview.total }}</b>
                  <span>预估总分</span>
                </div>
              </template>
            </el-progress>
          </div>
          <div class="score-meta">
            <div><span>已作答</span><b class="mono">{{ answeredCount }}/10</b></div>
            <div><span>当前判定</span>
              <span v-if="answeredCount === 10" class="grade-badge" :class="'grade-'+preview.grade"><span class="grade-dot"></span>{{ preview.gradeName }}</span>
              <span v-else class="muted">答完显示</span>
            </div>
          </div>
          <div class="grade-scale">
            <div class="scale-title">分级标准</div>
            <div class="scale-row" v-for="g in scaleRows" :key="g.g" :class="{ hit: answeredCount === 10 && preview.grade === g.g }">
              <span class="grade-badge" :class="'grade-'+g.g"><span class="grade-dot"></span>{{ g.name }}</span>
              <span class="scale-range mono">{{ g.range }}</span>
            </div>
          </div>
          <el-button type="primary" class="submit-assess" size="large" :loading="saving" :disabled="answeredCount < 10" @click="submit">
            {{ isEdit ? '保存修改' : '提交评价' }}
          </el-button>
          <div class="submit-tip" v-if="answeredCount < 10">请完成全部 10 题后提交</div>
        </div>
        <div class="card notice-card">
          <div class="notice-title"><el-icon><InfoFilled /></el-icon> 说明</div>
          <ul>
            <li>分值依据 Naranjo 标准量表，仅作实时可视化参考。</li>
            <li>最终分数与分级由后端计算返回，前端不提交分数，防止伪造。</li>
            <li>每次提交/修改都会记入操作日志，可全程追溯。</li>
          </ul>
        </div>
      </div>
    </div>

    <!-- 判定结果卡片 -->
    <el-dialog v-model="resultVisible" width="480px" :show-close="false" align-center class="result-dialog">
      <template #header>
        <div class="result-head"><el-icon><CircleCheckFilled /></el-icon> 评价完成</div>
      </template>
      <div class="result-body" v-if="result">
        <div class="result-grade" :class="'grade-'+result.grade">{{ result.gradeName }}</div>
        <div class="result-total"><b class="mono">{{ result.totalScore }}</b><span>分</span></div>
        <div class="result-desc">根据 Naranjo 量表判定，该不良反应与可疑药品的因果关系为「{{ result.gradeName }}」。</div>
        <div class="result-basis">
          <div class="basis-title">判定依据</div>
          <div class="basis-item"><span>总分</span>{{ result.totalScore }} 分</div>
          <div class="basis-item"><span>分级区间</span>{{ gradeRangeText(result.grade) }}</div>
          <div class="basis-item"><span>量表</span>Naranjo（1981）</div>
        </div>
      </div>
      <template #footer>
        <el-button @click="$router.push('/reports/'+id)">查看报告详情</el-button>
        <el-button type="primary" @click="$router.push('/reports')">返回报告列表</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, DataLine, InfoFilled, CircleCheckFilled } from '@element-plus/icons-vue'
import { api } from '@/api'
import { QUESTIONS, SCORE_TABLE, calcScore } from '@/api/mock'
import { GRADE_NAME } from '@/utils/format'

const route = useRoute()
const id = route.params.id
const loading = ref(false)
const saving = ref(false)
const report = ref({})
const answers = reactive({})
const comment = ref('')
const isEdit = ref(false)
const editingId = ref(null)
const resultVisible = ref(false)
const result = ref(null)

const options = [
  { value: 1, label: '是' }, { value: 2, label: '否' }, { value: 3, label: '不知道' }
]
const groupedQuestions = computed(() => {
  const groups = []
  QUESTIONS.forEach((q, i) => {
    const item = { ...q, index: i + 1 }
    let g = groups.find(x => x.name === q.group)
    if (!g) { g = { name: q.group, items: [] }; groups.push(g) }
    g.items.push(item)
  })
  return groups
})
const answeredCount = computed(() => QUESTIONS.filter(q => answers[q.key]).length)
const preview = computed(() => {
  if (answeredCount.value < 10) return { total: '—', grade: 0, gradeName: '' }
  const a = {}
  QUESTIONS.forEach(q => { a[q.key] = answers[q.key] })
  return calcScore(a)
})
const scaleRows = [
  { g: 1, name: '肯定', range: '≥ 9' }, { g: 2, name: '很可能', range: '5–8' },
  { g: 3, name: '可能', range: '1–4' }, { g: 4, name: '可疑', range: '≤ 0' }
]
const scoreText = (key, opt) => {
  const s = SCORE_TABLE[QUESTIONS.findIndex(q => q.key === key) + 1][opt]
  return s > 0 ? '+' + s : String(s)
}
const scoreClass = (key, opt) => {
  const s = SCORE_TABLE[QUESTIONS.findIndex(q => q.key === key) + 1][opt]
  return s > 0 ? 'sc-plus' : s < 0 ? 'sc-minus' : 'sc-zero'
}
function choose(key, value) { answers[key] = value }
const gradeRangeText = (g) => ({ 1: '≥ 9 分', 2: '5–8 分', 3: '1–4 分', 4: '≤ 0 分' }[g] || '')

async function load() {
  loading.value = true
  const [r, list] = await Promise.all([api.getReport(id), api.listAssessments(id)])
  loading.value = false
  if (r.code === 0) report.value = r.data
  else ElMessage.error(r.message)
  // 如果存在评价记录，默认载入最新一次评价进入修改模式
  if (list.code === 0 && list.data.length) {
    const latestId = list.data[0].id
    const detail = await api.getAssessment(latestId)
    if (detail.code === 0) {
      isEdit.value = true
      editingId.value = latestId
      QUESTIONS.forEach(q => { answers[q.key] = detail.data[q.key] })
      comment.value = detail.data.comment || ''
    }
  }
}
async function submit() {
  if (answeredCount.value < 10) { ElMessage.warning('请完成全部 10 题'); return }
  saving.value = true
  const payload = {}
  QUESTIONS.forEach(q => { payload[q.key] = answers[q.key] })
  payload.comment = comment.value
  const res = isEdit.value
    ? await api.updateAssessment(editingId.value, payload)
    : await api.createAssessment(id, payload)
  saving.value = false
  if (res.code === 0) {
    result.value = res.data
    resultVisible.value = true
  } else {
    ElMessage.error(res.message || '提交失败')
  }
}
onMounted(load)
</script>

<style scoped>
.head-left { display: flex; align-items: center; gap: 8px; }
.assess-layout { display: grid; grid-template-columns: 1fr 320px; gap: 16px; align-items: start; }
.questions-card { padding: 22px 24px; }
.q-intro { background: linear-gradient(135deg, #f0fdfa, #f8fdfc); border: 1px solid #d7f0ec; border-radius: 9px; padding: 16px 18px; margin-bottom: 8px; }
.q-intro-title { font-size: 15px; font-weight: 700; color: var(--brand-dark); }
.q-intro p { font-size: 12px; color: var(--ink-2); line-height: 1.7; margin: 8px 0 14px; }
.q-intro p b { color: var(--brand-dark); }
.progress-line { display: flex; align-items: center; gap: 12px; font-size: 12px; color: var(--ink-3); }
.progress-line b { color: var(--brand-dark); font-size: 13px; }
.q-group { margin-top: 22px; }
.group-head { display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 700; color: var(--ink); margin-bottom: 8px; }
.group-bar { width: 3px; height: 14px; background: var(--brand); border-radius: 2px; }
.group-count { font-size: 11px; font-weight: 400; color: var(--ink-3); }
.q-row { padding: 14px 0; border-bottom: 1px solid #f0f2f4; display: flex; flex-direction: column; gap: 12px; transition: background .15s; }
.q-row.answered { background: linear-gradient(90deg, rgba(13,148,136,.03), transparent); }
.q-main { display: flex; align-items: flex-start; gap: 10px; }
.q-no { flex: none; width: 24px; height: 24px; border-radius: 6px; background: #f3f4f6; color: var(--ink-2); font-size: 12px; font-weight: 700; display: flex; align-items: center; justify-content: center; }
.q-row.answered .q-no { background: var(--brand); color: #fff; }
.q-text { font-size: 13px; color: var(--ink); line-height: 1.6; padding-top: 2px; }
.q-options { display: flex; gap: 10px; padding-left: 34px; }
.opt-btn {
  flex: 1; max-width: 150px; height: 46px; display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 1px; border: 1px solid var(--line);
  background: #fff; border-radius: 8px; cursor: pointer; transition: all .15s; padding: 0;
}
.opt-btn:hover { border-color: var(--brand); }
.opt-btn.active { border-color: var(--brand); background: var(--brand-50); box-shadow: inset 0 0 0 1px var(--brand); }
.opt-label { font-size: 13px; color: var(--ink-2); }
.opt-btn.active .opt-label { color: var(--brand-dark); font-weight: 700; }
.opt-score { font-size: 10px; font-family: monospace; }
.sc-plus { color: #d92d20; }
.sc-minus { color: #0d9488; }
.sc-zero { color: #9ca3af; }
.comment-block { margin-top: 24px; }
.comment-label { font-size: 13px; font-weight: 600; margin-bottom: 10px; }

.side-col { display: flex; flex-direction: column; gap: 16px; position: sticky; top: 0; }
.score-card { padding: 20px; text-align: center; }
.score-title { display: flex; align-items: center; gap: 7px; font-size: 14px; font-weight: 700; text-align: left; margin-bottom: 16px; }
.score-title .el-icon { color: var(--brand); }
.score-ring { display: flex; justify-content: center; padding: 4px 0 10px; }
.ring-inner b { display: block; font-size: 30px; color: var(--ink); line-height: 1; }
.ring-inner span { font-size: 11px; color: var(--ink-3); }
.score-meta { text-align: left; background: #f8fafb; border-radius: 8px; padding: 12px 14px; margin-bottom: 16px; }
.score-meta > div { display: flex; justify-content: space-between; align-items: center; padding: 5px 0; font-size: 13px; }
.score-meta span:first-child { color: var(--ink-3); }
.score-meta b { color: var(--ink); }
.grade-scale { text-align: left; margin-bottom: 18px; }
.scale-title { font-size: 12px; color: var(--ink-3); margin-bottom: 8px; }
.scale-row { display: flex; justify-content: space-between; align-items: center; padding: 6px 8px; border-radius: 6px; margin-bottom: 2px; }
.scale-row.hit { background: var(--brand-50); box-shadow: inset 2px 0 0 var(--brand); }
.scale-range { font-size: 12px; color: var(--ink-3); }
.submit-assess { width: 100%; height: 44px; font-weight: 600; }
.submit-tip { font-size: 11px; color: var(--ink-3); margin-top: 8px; }
.notice-card { padding: 16px 18px; text-align: left; }
.notice-title { display: flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 600; margin-bottom: 10px; }
.notice-title .el-icon { color: var(--warning); }
.notice-card ul { margin: 0; padding-left: 18px; font-size: 12px; color: var(--ink-2); line-height: 1.8; }

.result-head { display: flex; align-items: center; gap: 8px; font-size: 17px; font-weight: 700; color: var(--ink); }
.result-head .el-icon { color: var(--brand); font-size: 22px; }
.result-body { text-align: center; }
.result-grade { display: inline-block; padding: 8px 30px; border-radius: 24px; font-size: 20px; font-weight: 700; }
.result-total { margin: 18px 0 12px; }
.result-total b { font-size: 48px; color: var(--ink); line-height: 1; }
.result-total span { font-size: 16px; color: var(--ink-3); margin-left: 6px; }
.result-desc { font-size: 13px; color: var(--ink-2); line-height: 1.7; }
.result-basis { margin-top: 20px; background: #f8fafb; border-radius: 8px; padding: 14px 18px; text-align: left; }
.basis-title { font-size: 12px; font-weight: 600; color: var(--ink-3); margin-bottom: 8px; }
.basis-item { display: flex; justify-content: space-between; font-size: 13px; padding: 5px 0; }
.basis-item span { color: var(--ink-3); }
@media (max-width: 1100px) { .assess-layout { grid-template-columns: 1fr; } .side-col { position: static; } }
</style>
