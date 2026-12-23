<template>
  <div ref="el" class="echart" :style="{ height: height }"></div>
</template>
<script setup>
import { ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({ option: { type: Object, required: true }, height: { type: String, default: '260px' } })
const el = ref()
let chart = null
let ro = null

function render() {
  if (!el.value) return
  if (!chart) chart = echarts.init(el.value)
  chart.setOption(props.option, true)
}
onMounted(() => {
  render()
  ro = new ResizeObserver(() => chart && chart.resize())
  ro.observe(el.value)
})
watch(() => props.option, () => nextTick(render), { deep: true })
onBeforeUnmount(() => { ro && ro.disconnect(); chart && chart.dispose() })
</script>
<style scoped>
.echart { width: 100%; }
</style>
