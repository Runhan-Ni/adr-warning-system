import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import 'element-plus/dist/index.css'
import '@element-plus/icons-vue'
import './styles/main.css'

import App from './App.vue'
import router from './router'
import { detect } from './api'

detect()

createApp(App).use(router).use(ElementPlus, { locale: zhCn }).mount('#app')
