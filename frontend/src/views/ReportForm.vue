<template>
  <div>
    <div class="page-head">
      <div>
        <h1 class="page-title">新建不良反应报告</h1>
        <p class="page-sub">带 <span class="req">*</span> 为必填项 · 患者信息请使用脱敏编号</p>
      </div>
      <el-button :icon="ArrowLeft" @click="$router.back()">返回</el-button>
    </div>

    <div class="card form-card">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="120px" label-position="right">
        <div class="section-title"><span class="sec-num">1</span>患者信息</div>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="患者编号" prop="patientCode">
              <el-input v-model="form.patientCode" placeholder="如 P0023（脱敏编号，勿填真实身份）" maxlength="30" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="性别" prop="patientGender">
              <el-select v-model="form.patientGender" style="width:100%">
                <el-option label="未知" :value="0" /><el-option label="男" :value="1" /><el-option label="女" :value="2" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="年龄" prop="patientAge">
              <el-input-number v-model="form.patientAge" :min="0" :max="120" controls-position="right" style="width:100%" placeholder="选填" />
            </el-form-item>
          </el-col>
        </el-row>

        <div class="section-title"><span class="sec-num">2</span>药品信息</div>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="可疑药品" prop="drugName">
              <el-input v-model="form.drugName" placeholder="请输入药品名称" maxlength="60" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="药品批号">
              <el-input v-model="form.drugBatch" placeholder="选填" maxlength="40" />
            </el-form-item>
          </el-col>
        </el-row>

        <div class="section-title"><span class="sec-num">3</span>反应信息</div>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="发生日期" prop="onsetDate">
              <el-date-picker v-model="form.onsetDate" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width:100%" :disabled-date="d => d.getTime() > Date.now()" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="转归结局">
              <el-select v-model="form.outcome" style="width:100%" clearable placeholder="请选择（选填）">
                <el-option v-for="(n,o) in OUTCOME_NAME" :key="o" :label="n" :value="Number(o)" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="反应描述" prop="reactionDesc">
          <el-input v-model="form.reactionDesc" type="textarea" :rows="4" maxlength="500" show-word-limit placeholder="请描述不良反应的具体表现（必填）" />
        </el-form-item>

        <div class="form-foot">
          <el-button @click="$router.back()">取消</el-button>
          <el-button type="primary" :loading="saving" :icon="Check" @click="submit">提交报告</el-button>
        </div>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, Check } from '@element-plus/icons-vue'
import { api } from '@/api'
import { OUTCOME_NAME } from '@/utils/format'

const router = useRouter()
const formRef = ref()
const saving = ref(false)
const form = reactive({
  patientCode: '', patientGender: 0, patientAge: null,
  drugName: '', drugBatch: '', reactionDesc: '', onsetDate: '', outcome: null
})
const rules = {
  patientCode: [{ required: true, message: '请输入患者脱敏编号', trigger: 'blur' }],
  drugName: [{ required: true, message: '请输入可疑药品名称', trigger: 'blur' }],
  reactionDesc: [{ required: true, message: '请输入反应描述', trigger: 'blur' }],
  onsetDate: [{ required: true, message: '请选择发生日期', trigger: 'change' }]
}
async function submit() {
  await formRef.value.validate(async valid => {
    if (!valid) return
    saving.value = true
    const payload = { ...form }
    if (payload.outcome === null) delete payload.outcome
    const res = await api.createReport(payload)
    saving.value = false
    if (res.code === 0) {
      ElMessage.success(`创建成功，报告编号 ${res.data.reportNo}`)
      router.push('/reports/' + res.data.id)
    } else {
      ElMessage.error(res.message || '创建失败')
    }
  })
}
</script>

<style scoped>
.req { color: var(--danger); }
.form-card { padding: 8px 28px 24px; max-width: 960px; }
.section-title {
  display: flex; align-items: center; gap: 9px; font-size: 14px; font-weight: 600;
  color: var(--ink); margin: 24px 0 20px; padding-bottom: 12px; border-bottom: 1px solid var(--line);
}
.sec-num {
  width: 22px; height: 22px; border-radius: 6px; background: var(--brand-light);
  color: var(--brand-dark); font-size: 12px; display: flex; align-items: center; justify-content: center;
}
.form-foot { display: flex; justify-content: flex-end; gap: 10px; margin-top: 30px; padding-top: 20px; border-top: 1px solid var(--line); }
</style>
