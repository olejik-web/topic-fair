import { createRouter, createWebHistory } from 'vue-router'
// Импортируем, созданные компоненты
import { useAppStore } from '../stores/app'
import Login from '../views/Login.vue'
import Dashboard from '../views/Dashboard.vue'
import Preferences from '../views/Preferences.vue'
import Results from '../views/Results.vue'

const routes = [
  {
    path: '/',
    redirect: () => {
      const store = useAppStore()
      if (!store.isAuthenticated) return { name: 'Login' }
      return store.role === 'student' ? { name: 'Preferences' } : { name: 'Dashboard' }
    },
  },
  { path: '/login', name: 'Login', component: Login, meta: { public: true } },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: Dashboard,
    meta: { roles: ['teacher', 'admin'] },
  },
  {
    path: '/preferences',
    name: 'Preferences',
    component: Preferences,
    meta: { roles: ['student'] },
  },
  {
    path: '/results',
    name: 'Results',
    component: Results,
    meta: { roles: ['student'] },
  },
]

const router = createRouter({
  history: createWebHistory(), // Используем историю браузера (без # в URL)
  routes
})

// Проверка авторизации и ролей
router.beforeEach((to) => {
  const store = useAppStore()

  // Публичные страницы: авторизованного уводим на его домашний экран
  if (to.meta.public) {
    if (!store.isAuthenticated) return true
    return store.role === 'student' ? { name: 'Preferences' } : { name: 'Dashboard' }
  }

  if (!store.isAuthenticated) return { name: 'Login' }

  if (to.meta.roles && !to.meta.roles.includes(store.role)) {
    return store.role === 'student' ? { name: 'Preferences' } : { name: 'Dashboard' }
  }

  return true
})

export default router