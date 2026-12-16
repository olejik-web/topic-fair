<template>
  <div>
    <nav v-if="route.name !== 'Login'">
      <template v-if="store.isAuthenticated">
        <span class="user">
          {{ store.userName || 'Пользователь' }}
          <span class="role">{{ roleLabel }}</span>
        </span>
        <router-link v-if="store.hasRole('teacher', 'admin')" to="/dashboard">Дашборд</router-link>
        <router-link v-if="store.hasRole('student')" to="/preferences">Предпочтения</router-link>
        <router-link v-if="store.hasRole('student')" to="/results">Результаты</router-link>
        <button class="logout" @click="logout">Выйти</button>
      </template>
      <router-link v-else to="/login">Логин</router-link>
    </nav>
    <hr v-if="route.name !== 'Login'">
    <router-view></router-view>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAppStore } from './stores/app'

const store = useAppStore()
const route = useRoute()
const router = useRouter()

const roleLabels = {
  student: 'Студент',
  teacher: 'Преподаватель',
  admin: 'Администратор',
}
const roleLabel = computed(() => roleLabels[store.role] || '')

function logout() {
  store.clearSession()
  router.push('/login')
}
</script>

<style scoped>
nav { padding: 20px; display: flex; align-items: center; gap: 12px; }
nav a { text-decoration: none; color: #42b983; }
nav a.router-link-active { font-weight: bold; }
.user { font-weight: 600; }
.role { color: #6b7280; font-weight: 400; font-size: 13px; margin-left: 4px; }
.logout {
  margin-left: auto;
  padding: 6px 12px;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  background: #fff;
  cursor: pointer;
  font: inherit;
}
</style>
