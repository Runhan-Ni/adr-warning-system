<template>
  <div>
    <div class="page-head">
      <div>
        <h1 class="page-title">数据仪表盘</h1>
        <p class="page-sub">不良反应上报与因果评价全局概览 · 数据实时汇总</p>
      </div>
      <div class="head-actions">
        <span class="updated">数据更新于 {{ now }}</span>
        <el-button :icon="Refresh" @click="loadAll" :loading="loading">刷新</el-button>
      </div>
    </div>

    <!-- 数字卡片 -->
    <div class="stat-grid">
      <div class="card stat-card" v-for="s in statCards" :key="s.label">
        <div class="stat-icon" :style="{ background: s.bg, color: s.color }">
          <el-icon><component :is="s.icon" /></el-icon>
        </div>
        <div class="stat-body">
          <div class="stat-label">{{ s.label }}</div>
          <div class="stat-value mono">{{ s.value }}<small>{{ s.unit }}</small></div>
        </div>
        <div class="stat-foot">{{ s.foot }}</div>
      </div>
    </div>

    <!-- 图表区 -->
    <div class="chart-grid">
      <div class="card chart-card">
        <div class="chart-head">
          <div><h3>评价分级分布</h3><p>按每份报告最新评价统计</p></div>
          <el-tag size="small" type="info">Naranjo 四级</el-tag>
        </div>
        <EChart v-if="gradeOption" :option="gradeOption" height="250px" />
        <div class="insight" v-if="gradeInsight">
          <el-icon class="insight-icon"><DataLine /></el-icon><span>{{ gradeInsight }}</span>
        </div>
      </div>

      <div class="card chart-card">
        <div class="chart-head">
          <div><h3>可疑药品报告量 Top 10</h3><p>按报告数量排序</p></div>
          <el-tag size="small" type="info">药品维度</el-tag>
        </div>
        <EChart v-if="drugOption" :option="drugOption" height="250px" />
        <div class="insight" v-if="drugInsight">
          <el-icon class="insight-icon"><DataLine /></el-icon><span>{{ drugInsight }}</span>
        </div>
      </div>

      <div class="card chart-card chart-wide">
        <div class="chart-head">
          <div><h3>报告量时间趋势</h3><p>按反应发生月份统计</p></div>
          <el-radio-group v-model="months" size="small" @change="loadTrend">
            <el-radio-button :value="6">近6月</el-radio-button>
            <el-radio-button :value="12">近12月</el-radio-button>
          </el-radio-group>
        </div>
        <EChart v-if="trendOption" :option="trendOption" height="230px" />
        <div class="insight" v-if="trendInsight">
          <el-icon class="insight-icon"><DataLine /></el-icon><span>{{ trendInsight }}</span>
        </div>
      </div>
    </div>

    <!-- 系统状态区 -->
    <div class="card sys-card">
      <div class="sys-title"><el-icon><Lock /></el-icon> 系统安全状态</div>
      <div class="sys-items">
        <div class="sys-item"><span class="sys-k">访问域名</span><span class="sys-v mono">{{ host }}</span></div>
        <div class="sys-item"><span class="sys-k">传输协议</span><span class="sys-v"><el-tag size="small" :type="isHttps?'success':'warning'">{{ isHttps?'HTTPS 加密':'HTTP（本地）' }}</el-tag></span></div>
        <div class="sys-item"><span class="sys-k">当前登录</span><span class="sys-v">{{ user.realName }} · {{ roleName(user.role) }}</span></div>
        <div class="sys-item"><span class="sys-k">数据保护</span><span class="sys-v"><el-tag size="small" type="success">脱敏存储 · 加密传输</el-tag></span></div>
        <div class="sys-item"><span class="sys-k">运行模式</span><span class="sys-v"><el-tag size="small" :type="demo?'warning':'success'">{{ demo?'演示数据':'真实后端' }}</el-tag></span></div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  Refresh, DataLine, Document, Finished, TrendCharts,
  Star, Calendar, Lock
} from '@element-plus/icons-vue'
import EChart from '@/components/EChart.vue'
import { api, isDemo } from '@/api'
import { useAuth, roleName } from '@/store/auth'
import { GRADE_NAME } from '@/utils/format'

const { state: auth } = useAuth()
const user = computed(() => auth.user || {})
const demo = computed(() => isDemo())
const loading = ref(false)
const now = ref(new Date().toLocaleString('zh-CN', { hour12: false }))
const host = location.host || '127.0.0.1:5173'
const isHttps = location.protocol === 'https:'
const months = ref(6)

const overview = ref({ totalReports: 0, assessedCount: 0, avgScore: '0', definiteCount: 0, thisMonthCount: 0 })
const statCards = computed(() => [
  { label: '报告总数', value: overview.value.totalReports, unit: '例', icon: Document, bg: '#e6f5f3', color: '#0d9488', foot: '累计上报不良反应事件' },
  { label: '已评价', value: overview.value.assessedCount, unit: '例', icon: Finished, bg: '#eef2ff', color: '#4f46e5', foot: '完成 Naranjo 因果评价' },
  { label: '平均得分', value: overview.value.avgScore, unit: '分', icon: TrendCharts, bg: '#fff6ed', color: '#c2670a', foot: '全部评价的平均总分' },
  { label: '肯定关联', value: overview.value.definiteCount, unit: '例', icon: Star, bg: '#fef3f2', color: '#d92d20', foot: '判定为"肯定"的报告' },
  { label: '本月新增', value: overview.value.thisMonthCount, unit: '例', icon: Calendar, bg: '#f0fdf4', color: '#159669', foot: '当月新上报事件' }
])

const gradeOption = ref(null)
const drugOption = ref(null)
const trendOption = ref(null)
const gradeInsight = ref('')
const drugInsight = ref('')
const trendInsight = ref('')

const GRADE_COLORS = ['#d92d20', '#e07b16', '#d9a441', '#94a3b8']

async function loadAll() {
  loading.value = true
  now.value = new Date().toLocaleString('zh-CN', { hour12: false })
  const [ov, grade, drug] = await Promise.all([
    api.statsOverview(), api.statsByGrade(), api.statsByDrug(10)
  ])
  if (ov.code === 0) overview.value = ov.data
  if (grade.code === 0) renderGrade(grade.data)
  if (drug.code === 0) renderDrug(drug.data)
  await loadTrend()
  loading.value = false
}

function renderGrade(data) {
  const total = data.reduce((s, d) => s + d.count, 0)
  gradeOption.value = {
    tooltip: { trigger: 'item', formatter: '{b}：{c} 例 ({d}%)' },
    legend: { orient: 'vertical', right: 8, top: 'center', itemWidth: 10, itemHeight: 10, textStyle: { fontSize: 12, color: '#4b5563' } },
    color: GRADE_COLORS,
    series: [{
      type: 'pie', radius: ['52%', '76%'], center: ['36%', '50%'],
      avoidLabelOverlap: false, itemStyle: { borderColor: '#fff', borderWidth: 2 },
      label: { show: true, position: 'center', formatter: () => `{a|${total}}\n{b|总评价数}`, rich: { a: { fontSize: 26, fontWeight: 700, color: '#1f2937' }, b: { fontSize: 11, color: '#9ca3af', padding: [4, 0, 0, 0] } } },
      emphasis: { label: { show: true } },
      data: data.map(d => ({ name: d.gradeName, value: d.count, itemStyle: { color: GRADE_COLORS[d.grade - 1] } }))
    }]
  }
  const high = (data.find(d => d.grade === 1)?.count || 0) + (data.find(d => d.grade === 2)?.count || 0)
  gradeInsight.value = total
    ? `肯定 + 很可能共 ${high} 例，占比 ${((high / total) * 100).toFixed(0)}%，提示需对相关高风险药品重点关注与跟踪。`
    : '暂无评价数据。'

  // 留一份给柱图使用
  _gradeData = data
}
let _gradeData = []

function renderDrug(data) {
  const items = data.slice().reverse()
  drugOption.value = {
    grid: { left: 100, right: 30, top: 10, bottom: 24 },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    xAxis: { type: 'value', splitLine: { lineStyle: { color: '#f0f2f5' } }, axisLabel: { color: '#9ca3af' } },
    yAxis: { type: 'category', data: items.map(d => d.drugName), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: '#4b5563', fontSize: 12 } },
    series: [{
      type: 'bar', data: items.map(d => d.count), barWidth: 14,
      itemStyle: { color: '#14b8a6', borderRadius: [0, 4, 4, 0] },
      label: { show: true, position: 'right', color: '#6b7280', fontSize: 11 }
    }]
  }
  drugInsight.value = data.length
    ? `「${data[0].drugName}」报告量居首（${data[0].count} 例），建议纳入下季度重点监测目录。`
    : '暂无药品统计数据。'
}

async function loadTrend() {
  const res = await api.statsTrend(months.value)
  if (res.code !== 0) return
  const data = res.data
  trendOption.value = {
    grid: { left: 44, right: 24, top: 24, bottom: 32 },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', boundaryGap: false, data: data.map(d => d.month), axisLine: { lineStyle: { color: '#e5e7eb' } }, axisTick: { show: false }, axisLabel: { color: '#6b7280', fontSize: 11 } },
    yAxis: { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: '#f0f2f5' } }, axisLabel: { color: '#9ca3af' } },
    series: [{
      type: 'line', data: data.map(d => d.count), smooth: true, symbolSize: 7,
      lineStyle: { color: '#0d9488', width: 2.5 }, itemStyle: { color: '#0d9488' },
      areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: 'rgba(13,148,136,.22)' }, { offset: 1, color: 'rgba(13,148,136,0)' }] } }
    }]
  }
  if (data.length >= 2) {
    const a = data[data.length - 2].count, b = data[data.length - 1].count
    const dir = b > a ? '上升' : b < a ? '下降' : '持平'
    trendInsight.value = `最近一个月报告量较上月${dir}（${a} → ${b} 例），结合季节用药特征可持续监测趋势变化。`
  } else {
    trendInsight.value = '时间跨度内样本较少，建议延长统计周期观察趋势。'
  }
}
onMounted(loadAll)
</script>

<style scoped>
.head-actions { display: flex; align-items: center; gap: 12px; }
.updated { font-size: 12px; color: var(--ink-3); }
.stat-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px; margin-bottom: 16px; }
.stat-card { padding: 18px 18px 14px; position: relative; min-height: 128px; }
.stat-icon { width: 40px; height: 40px; border-radius: 9px; display: flex; align-items: center; justify-content: center; font-size: 19px; }
.stat-body { margin-top: 12px; }
.stat-label { font-size: 12px; color: var(--ink-3); }
.stat-value { font-size: 27px; font-weight: 700; color: var(--ink); line-height: 1.2; margin-top: 3px; }
.stat-value small { font-size: 12px; font-weight: 500; color: var(--ink-3); margin-left: 4px; }
.stat-foot { font-size: 11px; color: #9ca3af; margin-top: 8px; padding-top: 8px; border-top: 1px dashed var(--line); }
.chart-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.chart-card { padding: 18px 20px; }
.chart-wide { grid-column: 1 / -1; }
.chart-head { display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 6px; }
.chart-head h3 { font-size: 15px; margin: 0 0 3px; font-weight: 600; }
.chart-head p { font-size: 11px; color: var(--ink-3); margin: 0; }
.sys-card { margin-top: 16px; padding: 16px 20px; }
.sys-title { font-size: 14px; font-weight: 600; display: flex; align-items: center; gap: 7px; margin-bottom: 14px; color: var(--ink); }
.sys-title .el-icon { color: var(--brand); font-size: 17px; }
.sys-items { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; }
.sys-item { background: #f8fafb; border-radius: 7px; padding: 10px 12px; }
.sys-k { display: block; font-size: 11px; color: var(--ink-3); margin-bottom: 6px; }
.sys-v { font-size: 13px; color: var(--ink); font-weight: 500; }
@media (max-width: 1100px) { .stat-grid { grid-template-columns: repeat(2,1fr); } .sys-items { grid-template-columns: repeat(2,1fr); } .chart-grid { grid-template-columns: 1fr; } }
</style>
