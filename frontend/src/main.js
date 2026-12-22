import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'
import { useAuthStore } from './stores/auth'
import 'bootstrap-icons/font/bootstrap-icons.css'
import './assets/base.css'
import './assets/market-theme.css'
import './assets/market-calm.css'

const app = createApp(App)

app.use(createPinia())
useAuthStore().restoreSession()
app.use(router)

app.mount('#app')
