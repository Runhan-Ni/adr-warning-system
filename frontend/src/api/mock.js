/**
 * 演示数据层（Mock）
 * ------------------------------------------------------------------
 * 当前端探测不到后端服务（/api/health 失败）时，自动切换到本模块。
 * 数据结构、字段命名、计分规则、接口语义全部对齐后端 seed.py 与各路由，
 * 并用 localStorage 持久化，保证新建/评价/删除等操作在刷新后仍然保留。
 * 注意：本模块只用于"无后端时的演示"，计分逻辑与后端保持一致。
 */

const STORAGE_KEY = 'adr_demo_db_v1'
const FORCE_KEY = 'adr_force_demo'

export const GRADE_NAME = { 1: '肯定', 2: '很可能', 3: '可能', 4: '可疑' }
export const GRADE_COLOR = { 1: '#d92d20', 2: '#e07b16', 3: '#d9a441', 4: '#8a94a6' }

// Naranjo 计分表（与后端 utils/naranjo.py 完全一致）
export const SCORE_TABLE = {
  1: { 1: 1, 2: 0, 3: 0 },
  2: { 1: 2, 2: -1, 3: 0 },
  3: { 1: 1, 2: 0, 3: 0 },
  4: { 1: 2, 2: -1, 3: 0 },
  5: { 1: -1, 2: 2, 3: 0 },
  6: { 1: -1, 2: 1, 3: 0 },
  7: { 1: 1, 2: 0, 3: 0 },
  8: { 1: 1, 2: 0, 3: 0 },
  9: { 1: 1, 2: 0, 3: 0 },
  10: { 1: 1, 2: 0, 3: 0 }
}

export const QUESTIONS = [
  { key: 'q1', text: '既往有该反应的确定性文献报道', group: '证据类' },
  { key: 'q2', text: '不良反应出现在给药之后', group: '时间关系类' },
  { key: 'q3', text: '停药或给予拮抗剂后反应好转', group: '时间关系类' },
  { key: 'q4', text: '再次给药后反应重现', group: '时间关系类' },
  { key: 'q5', text: '存在其他可单独导致该反应的原因', group: '排除类' },
  { key: 'q6', text: '给予安慰剂后反应重现', group: '排除类' },
  { key: 'q7', text: '血液或体液中有已知有毒浓度证据', group: '证据类' },
  { key: 'q8', text: '增量时反应加重或减量时减轻', group: '剂量反应类' },
  { key: 'q9', text: '既往对相同或类似药物有类似反应', group: '证据类' },
  { key: 'q10', text: '有客观证据证实该事件', group: '证据类' }
]

export function calcScore(answers) {
  let total = 0
  for (let i = 1; i <= 10; i++) total += SCORE_TABLE[i][answers['q' + i]]
  const grade = total >= 9 ? 1 : total >= 5 ? 2 : total >= 1 ? 3 : 4
  return { total, grade, gradeName: GRADE_NAME[grade] }
}

// ---------- 确定性随机数（固定种子，演示数据稳定） ----------
function mulberry32(seed) {
  return function () {
    seed |= 0; seed = (seed + 0x6D2B79F5) | 0
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}
const rnd = mulberry32(2026)
const pick = (arr) => arr[Math.floor(rnd() * arr.length)]
const randInt = (min, max) => min + Math.floor(rnd() * (max - min + 1))

const DRUGS = [
  ['阿莫西林', '皮疹、瘙痒'], ['头孢曲松', '恶心、呕吐'], ['布洛芬', '胃部不适、黑便'],
  ['对乙酰氨基酚', '肝酶升高'], ['氯雷他定', '嗜睡、乏力'], ['二甲双胍', '腹泻、食欲减退'],
  ['阿托伐他汀', '肌肉酸痛'], ['奥美拉唑', '头痛、头晕'], ['万古霉素', '寒战、发热'],
  ['胰岛素', '低血糖、出汗']
]
const OUTCOMES = { 1: '治愈', 2: '好转', 3: '未好转', 4: '有后遗症' }
const TEMPLATES = {
  1: { 1: 1, 2: 1, 3: 1, 4: 1, 5: 2, 6: 2, 7: 3, 8: 3, 9: 3, 10: 3 },
  2: { 1: 1, 2: 1, 4: 1, 5: 2, 6: 2, 3: 3, 7: 3, 8: 3, 9: 3, 10: 3 },
  3: { 2: 1, 4: 1, 1: 3, 3: 3, 5: 3, 6: 3, 7: 3, 8: 3, 9: 3, 10: 3 },
  4: { 1: 3, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3, 9: 3, 10: 3 }
}
function makeAnswers(base) {
  const a = { ...base }
  const times = randInt(0, 2)
  for (let n = 0; n < times; n++) {
    const q = randInt(1, 10)
    if ([2, 4, 5, 6].includes(q)) continue
    a[q] = pick([1, 2, 3])
  }
  const out = {}
  for (let i = 1; i <= 10; i++) out['q' + i] = a[i]
  return out
}
function gmt(offsetDays = 0) {
  const d = new Date()
  d.setDate(d.getDate() - offsetDays)
  return d.toUTCString()
}
function dateStr(offsetDays) {
  const d = new Date()
  d.setDate(d.getDate() - offsetDays)
  return d.toISOString().slice(0, 10)
}

function generateSeed() {
  const users = [
    { id: 1, username: 'admin', password: '123456', realName: '管理员', role: 3, status: 1 },
    { id: 2, username: 'pharm01', password: '123456', realName: '李药师', role: 2, status: 1 },
    { id: 3, username: 'reporter01', password: '123456', realName: '王医生', role: 1, status: 1 }
  ]
  const reports = [], assessments = [], logs = []
  const gradePlan = [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4]
  const year = new Date().getFullYear()
  let logId = 1

  gradePlan.forEach((targetGrade, idx) => {
    const [drug, reaction] = pick(DRUGS)
    const onsetOffset = randInt(1, 180)
    const createdOffset = Math.max(0, onsetOffset - randInt(0, 10))
    const rid = idx + 1
    const reportNo = `ADR-${year}-${String(rid).padStart(4, '0')}`
    reports.push({
      id: rid, report_no: reportNo, patient_code: `P${String(rid).padStart(4, '0')}`,
      patient_gender: pick([0, 1, 2]), patient_age: randInt(18, 80),
      drug_name: drug, drug_batch: `B${randInt(1000, 9999)}`,
      reaction_desc: `使用该药品后出现${reaction}（模拟数据）`,
      onset_date: dateStr(onsetOffset), outcome: pick([1, 2, 3, 4]),
      reporter_id: 3, created_at: gmt(createdOffset)
    })

    const answers = makeAnswers(TEMPLATES[targetGrade])
    const scored = calcScore(answers)
    assessments.push({
      id: rid, report_id: rid, assessor_id: 2, ...answers,
      total_score: scored.total, grade: scored.grade,
      comment: '系统模拟评价', created_at: gmt(Math.max(0, createdOffset - 1))
    })

    logs.push({ id: logId++, operator_id: 3, operator_name: '王医生', module: 'report', operation: '上报ADR事件', target_type: 'report', target_id: rid, detail: `报告编号 ${reportNo}，可疑药品 ${drug}`, ip: '127.0.0.1', created_at: gmt(createdOffset) })
    logs.push({ id: logId++, operator_id: 2, operator_name: '李药师', module: 'assessment', operation: '提交因果评价', target_type: 'assessment', target_id: rid, detail: `总分 ${scored.total}，分级 ${scored.gradeName}`, ip: '127.0.0.1', created_at: gmt(Math.max(0, createdOffset - 1)) })
  })
  logs.push({ id: logId++, operator_id: 2, operator_name: '李药师', module: 'auth', operation: '用户登录', target_type: 'user', target_id: 2, detail: 'JWT 登录成功', ip: '127.0.0.1', created_at: gmt(0) })
  logs.sort((a, b) => b.id - a.id)
  return { users, reports, assessments, logs, nextReportId: reports.length + 1, nextAssessId: assessments.length + 1, nextLogId: logId }
}

let db = null
function getDB() {
  if (db) return db
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) { db = JSON.parse(raw); return db }
  } catch (e) { /* 损坏则重建 */ }
  db = generateSeed()
  saveDB()
  return db
}
function saveDB() {
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(db)) } catch (e) { /* 超限忽略 */ }
}
export function resetDemoDB() {
  db = generateSeed(); saveDB()
}
export function isForced() { return localStorage.getItem(FORCE_KEY) === '1' }
export function setForced(v) { localStorage.setItem(FORCE_KEY, v ? '1' : '0') }

const ok = (data, message = 'ok') => ({ code: 0, message, data })
const fail = (code, message) => ({ code, message, data: null })
const paged = (total, list, page, size) => ({ total, page, size, list })
const latestAssessment = (reportId) => {
  const list = getDB().assessments.filter(a => a.report_id === reportId)
  return list.sort((a, b) => b.id - a.id)[0] || null
}
function addLog(module, operation, targetType, targetId, detail, user) {
  const d = getDB()
  d.logs.unshift({
    id: d.nextLogId++, operator_id: user ? user.id : 2,
    operator_name: user ? user.realName : '演示用户', module, operation,
    target_type: targetType, target_id: targetId, detail, ip: '127.0.0.1', created_at: gmt(0)
  })
  if (d.logs.length > 2000) d.logs.length = 2000
}
function userFromToken(token) {
  if (!token || !token.startsWith('mock-token-')) return getDB().users[1]
  const id = Number(token.replace('mock-token-', ''))
  return getDB().users.find(u => u.id === id) || getDB().users[1]
}
function withinDates(createdAt, start, end) {
  const day = String(createdAt).slice(0, 10)
  const d = /^\d{4}-\d{2}-\d{2}/.test(String(createdAt)) ? day : new Date(createdAt).toISOString().slice(0, 10)
  if (start && d < start) return false
  if (end && d > end) return false
  return true
}

/** 统一的 mock 请求分发：name 为接口标识，params 为参数对象 */
export function mockRequest(name, params = {}) {
  const d = getDB()
  switch (name) {
    case 'health':
      return Promise.resolve(ok({ status: 'up', service: 'adr-backend(mock)' }))

    case 'login': {
      const u = d.users.find(x => x.username === params.username && x.password === params.password)
      if (!u) return Promise.resolve(fail(401, '用户名或密码错误'))
      if (u.status !== 1) return Promise.resolve(fail(403, '账号已被禁用'))
      addLog('auth', '用户登录', 'user', u.id, 'JWT 登录成功（演示模式）', u); saveDB()
      return Promise.resolve(ok({ token: 'mock-token-' + u.id, user: { id: u.id, username: u.username, realName: u.realName, role: u.role } }))
    }
    case 'logout':
      return Promise.resolve(ok(null, '已退出登录'))
    case 'me': {
      const u = userFromToken(params.token)
      return Promise.resolve(ok({ id: u.id, username: u.username, realName: u.realName, role: u.role }))
    }

    case 'createReport': {
      for (const k of ['patientCode', 'drugName', 'reactionDesc', 'onsetDate']) {
        if (!params[k]) return Promise.resolve(fail(400, '缺少必填字段：' + k))
      }
      const rid = d.nextReportId++
      const no = `ADR-${new Date().getFullYear()}-${String(rid).padStart(4, '0')}`
      d.reports.unshift({
        id: rid, report_no: no, patient_code: params.patientCode,
        patient_gender: params.patientGender ?? 0, patient_age: params.patientAge ?? null,
        drug_name: params.drugName, drug_batch: params.drugBatch || '',
        reaction_desc: params.reactionDesc, onset_date: params.onsetDate,
        outcome: params.outcome ?? null, reporter_id: userFromToken(params.token).id, created_at: gmt(0)
      })
      addLog('report', '上报ADR事件', 'report', rid, `报告编号 ${no}，药品 ${params.drugName}`, userFromToken(params.token))
      saveDB()
      return Promise.resolve(ok({ id: rid, reportNo: no }, '创建成功'))
    }
    case 'listReports': {
      const { page = 1, size = 10, keyword = '', grade, startDate, endDate } = params
      let list = d.reports.slice()
      if (keyword) {
        const kw = keyword.toLowerCase()
        list = list.filter(r => [r.drug_name, r.report_no, r.patient_code].some(v => String(v).toLowerCase().includes(kw)))
      }
      if (startDate) list = list.filter(r => r.onset_date >= startDate)
      if (endDate) list = list.filter(r => r.onset_date <= endDate)
      if (grade) list = list.filter(r => { const a = latestAssessment(r.id); return a && a.grade === Number(grade) })
      list.sort((a, b) => b.id - a.id)
      const total = list.length
      const rows = list.slice((page - 1) * size, page * size).map(r => {
        const a = latestAssessment(r.id)
        return { id: r.id, report_no: r.report_no, patient_code: r.patient_code, drug_name: r.drug_name, onset_date: r.onset_date, outcome: r.outcome, created_at: r.created_at, total_score: a ? a.total_score : null, grade: a ? a.grade : null }
      })
      return Promise.resolve(ok(paged(total, rows, page, size)))
    }
    case 'getReport': {
      const r = d.reports.find(x => x.id === Number(params.id))
      if (!r) return Promise.resolve(fail(404, '报告不存在'))
      const assessments = d.assessments.filter(a => a.report_id === r.id).sort((a, b) => b.id - a.id).map(a => ({ id: a.id, total_score: a.total_score, grade: a.grade, comment: a.comment, created_at: a.created_at }))
      return Promise.resolve(ok({ ...r, assessments }))
    }
    case 'updateReport': {
      const r = d.reports.find(x => x.id === Number(params.id))
      if (!r) return Promise.resolve(fail(404, '报告不存在'))
      const map = { patientCode: 'patient_code', patientGender: 'patient_gender', patientAge: 'patient_age', drugName: 'drug_name', drugBatch: 'drug_batch', reactionDesc: 'reaction_desc', onsetDate: 'onset_date', outcome: 'outcome' }
      const changed = []
      for (const k in map) if (params[k] !== undefined) { r[map[k]] = params[k]; changed.push(k) }
      addLog('report', '修改ADR事件', 'report', r.id, '修改字段：' + changed.join(','), userFromToken(params.token)); saveDB()
      return Promise.resolve(ok(null, '更新成功'))
    }
    case 'deleteReport': {
      const idx = d.reports.findIndex(x => x.id === Number(params.id))
      if (idx < 0) return Promise.resolve(fail(404, '报告不存在'))
      d.reports.splice(idx, 1)
      d.assessments = d.assessments.filter(a => a.report_id !== Number(params.id))
      addLog('report', '删除ADR事件', 'report', Number(params.id), '删除报告及其评价记录', userFromToken(params.token)); saveDB()
      return Promise.resolve(ok(null, '删除成功'))
    }

    case 'createAssessment': {
      const r = d.reports.find(x => x.id === Number(params.id))
      if (!r) return Promise.resolve(fail(404, '报告不存在'))
      const answers = {}
      for (let i = 1; i <= 10; i++) {
        const v = Number(params['q' + i])
        if (![1, 2, 3].includes(v)) return Promise.resolve(fail(400, 'q' + i + ' 答案只能是 1/2/3'))
        answers['q' + i] = v
      }
      const scored = calcScore(answers)
      const aid = d.nextAssessId++
      d.assessments.push({ id: aid, report_id: r.id, assessor_id: userFromToken(params.token).id, ...answers, total_score: scored.total, grade: scored.grade, comment: (params.comment || '').slice(0, 500), created_at: gmt(0) })
      addLog('assessment', '提交因果评价', 'assessment', aid, `报告 ${r.report_no}：总分 ${scored.total}，分级 ${scored.gradeName}`, userFromToken(params.token)); saveDB()
      return Promise.resolve(ok({ id: aid, totalScore: scored.total, grade: scored.grade, gradeName: scored.gradeName }, '评价成功'))
    }
    case 'listAssessments': {
      const list = d.assessments.filter(a => a.report_id === Number(params.id)).sort((a, b) => b.id - a.id).map(a => ({
        id: a.id, total_score: a.total_score, grade: a.grade, gradeName: GRADE_NAME[a.grade],
        comment: a.comment, created_at: a.created_at,
        assessor_name: (d.users.find(u => u.id === a.assessor_id) || {}).realName || '演示用户'
      }))
      return Promise.resolve(ok(list))
    }
    case 'getAssessment': {
      const a = d.assessments.find(x => x.id === Number(params.id))
      if (!a) return Promise.resolve(fail(404, '评价记录不存在'))
      return Promise.resolve(ok({ ...a, gradeName: GRADE_NAME[a.grade], assessor_name: (d.users.find(u => u.id === a.assessor_id) || {}).realName || '演示用户' }))
    }
    case 'updateAssessment': {
      const a = d.assessments.find(x => x.id === Number(params.id))
      if (!a) return Promise.resolve(fail(404, '评价记录不存在'))
      const answers = {}
      for (let i = 1; i <= 10; i++) {
        const v = Number(params['q' + i])
        if (![1, 2, 3].includes(v)) return Promise.resolve(fail(400, 'q' + i + ' 答案只能是 1/2/3'))
        answers['q' + i] = v
      }
      const old = { total: a.total_score, grade: a.grade }
      const scored = calcScore(answers)
      Object.assign(a, answers, { total_score: scored.total, grade: scored.grade, comment: (params.comment || '').slice(0, 500) })
      addLog('assessment', '修改评价评分', 'assessment', a.id, `总分 ${old.total}→${scored.total}，分级 ${GRADE_NAME[old.grade]}→${scored.gradeName}`, userFromToken(params.token)); saveDB()
      return Promise.resolve(ok({ id: a.id, totalScore: scored.total, grade: scored.grade, gradeName: scored.gradeName }, '修改成功'))
    }

    case 'listLogs': {
      const { page = 1, size = 20, operatorId, module: mod, startDate, endDate } = params
      let list = d.logs.slice()
      if (operatorId) list = list.filter(l => l.operator_id === Number(operatorId))
      if (mod) list = list.filter(l => l.module === mod)
      if (startDate || endDate) list = list.filter(l => withinDates(l.created_at, startDate, endDate))
      const total = list.length
      const rows = list.slice((page - 1) * size, page * size)
      return Promise.resolve(ok(paged(total, rows, page, size)))
    }
    case 'reportLogs': {
      const id = Number(params.id)
      if (!d.reports.find(r => r.id === id)) return Promise.resolve(fail(404, '报告不存在'))
      const assessIds = d.assessments.filter(a => a.report_id === id).map(a => a.id)
      const list = d.logs.filter(l => (l.target_type === 'report' && l.target_id === id) || (l.target_type === 'assessment' && assessIds.includes(l.target_id)))
      return Promise.resolve(ok(list))
    }

    case 'statsOverview': {
      const totalReports = d.reports.length
      const assessed = new Set(d.assessments.map(a => a.report_id)).size
      const avg = d.assessments.length ? (d.assessments.reduce((s, a) => s + a.total_score, 0) / d.assessments.length).toFixed(2) : '0'
      const definite = d.reports.filter(r => { const a = latestAssessment(r.id); return a && a.grade === 1 }).length
      const ym = new Date().toISOString().slice(0, 7)
      const thisMonth = d.reports.filter(r => String(r.created_at).slice(0, 10).startsWith(ym) || new Date(r.created_at).toISOString().slice(0, 7) === ym).length
      return Promise.resolve(ok({ totalReports, assessedCount: assessed, avgScore: avg, definiteCount: definite, thisMonthCount: thisMonth }))
    }
    case 'statsByGrade': {
      const counts = {}
      d.reports.forEach(r => { const a = latestAssessment(r.id); if (a) counts[a.grade] = (counts[a.grade] || 0) + 1 })
      const data = [1, 2, 3, 4].filter(g => counts[g]).map(g => ({ grade: g, gradeName: GRADE_NAME[g], count: counts[g] }))
      return Promise.resolve(ok(data))
    }
    case 'statsByDrug': {
      const counts = {}
      d.reports.forEach(r => { counts[r.drug_name] = (counts[r.drug_name] || 0) + 1 })
      const limit = Math.min(50, Math.max(1, params.limit || 10))
      const data = Object.entries(counts).map(([drugName, count]) => ({ drugName, count })).sort((a, b) => b.count - a.count).slice(0, limit)
      return Promise.resolve(ok(data))
    }
    case 'statsTrend': {
      const months = Math.min(24, Math.max(1, params.months || 6))
      const counts = {}
      d.reports.forEach(r => { const m = r.onset_date.slice(0, 7); counts[m] = (counts[m] || 0) + 1 })
      const data = Object.entries(counts).map(([month, count]) => ({ month, count })).sort((a, b) => a.month.localeCompare(b.month)).slice(-months)
      return Promise.resolve(ok(data))
    }

    default:
      return Promise.resolve(fail(404, '演示模式：未知接口 ' + name))
  }
}
