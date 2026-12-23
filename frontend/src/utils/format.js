export const GRADE_NAME = { 1: '肯定', 2: '很可能', 3: '可能', 4: '可疑' }
export const GRADE_COLOR = { 1: 'danger', 2: 'warning', 3: 'info', 4: 'info' }
export const OUTCOME_NAME = { 1: '治愈', 2: '好转', 3: '未好转', 4: '有后遗症', 5: '死亡' }
export const GENDER_NAME = { 0: '未知', 1: '男', 2: '女' }
export const MODULE_NAME = { auth: '认证', report: '事件上报', assessment: '因果评价' }

/** GMT 字符串 / 时间戳 → YYYY-MM-DD HH:mm */
export function formatDateTime(str) {
  if (!str) return '—'
  const d = new Date(str)
  if (isNaN(d.getTime())) return String(str)
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}
export function formatDate(str) {
  if (!str) return '—'
  const d = new Date(str)
  if (isNaN(d.getTime())) return String(str)
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}
export function todayStr() { return formatDate(new Date()) }

export function gradeTag(grade) {
  return grade ? { name: GRADE_NAME[grade], type: GRADE_COLOR[grade] || 'info' } : { name: '未评价', type: 'info' }
}
