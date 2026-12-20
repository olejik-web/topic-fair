<template>
  <div>
    <nav>
      <router-link v-if="!store.role" to="/login">Логин</router-link>

      <router-link v-if="store.hasRole('teacher', 'admin')" to="/dashboard">Дашборд</router-link>

      <router-link v-if="store.hasRole('student')" to="/preferences">Предпочтения</router-link>
      <router-link v-if="store.hasRole('student')" to="/results">Результаты</router-link>

      <button v-if="store.role" @click="logout">Выйти</button>

      <span v-if="store.role" class="role-badge"> Вы вошли как: {{ roleLabel }} </span>
    </nav>
    <hr />
    <router-view></router-view>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { useAppStore } from './stores/app'
import { computed } from 'vue'

const store = useAppStore()
const router = useRouter()

const roleLabel = computed(() => {
  switch (store.role) {
    case 'teacher':
      return 'Преподаватель'
    case 'student':
      return 'Студент'
    case 'admin':
      return 'Администратор'
    default:
      return store.role
  }
})

function logout() {
  localStorage.removeItem('apiToken')
  localStorage.removeItem('userName')
  localStorage.removeItem('userRole')
  store.setRole('')
  router.push('/login')
}
</script>

<style scoped>
nav {
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 10px;
}
nav a {
  text-decoration: none;
  color: #42b983;
}
nav a.router-link-active {
  font-weight: bold;
}
nav a + a::before {
  content: '|';
  margin-right: 10px;
  color: #9ca3af;
}
.role-badge {
  margin-left: 12px;
  color: #374151;
  font-size: 14px;
}
</style>
