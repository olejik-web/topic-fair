<template>
  <div>
    <nav>
      <router-link to="/login">Логин</router-link> |
      <router-link to="/dashboard">Дашборд</router-link> |
      <router-link to="/preferences">Предпочтения</router-link> |
      <router-link to="/results">Результаты</router-link>
    </nav>
    <hr>
    <router-view></router-view>
  </div>
</template>

<script setup>
import { useRoute, useRouter } from 'vue-router'
import { useAppStore } from './stores/app'
const store = useAppStore()
const route = useRoute()
const router = useRouter()

function logout() {
  localStorage.removeItem('apiToken')
  localStorage.removeItem('userName')
  localStorage.removeItem('userRole')
  //store.setRole('teacher')
  store.setRole()
  router.push('/login')
}
</script>

<style scoped>
nav { padding: 20px; }
nav a { margin: 0 10px; text-decoration: none; color: #42b983; }
nav a.router-link-active { font-weight: bold; }
nav a.hover { text-decoration: underline;}
</style>