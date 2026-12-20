<template>
  <div>
    <nav>
      <!-- <router-link to="/login">Логин</router-link> |
      <router-link to="/dashboard">Дашборд</router-link> |
      <router-link to="/preferences">Предпочтения</router-link> |
      <router-link to="/results">Результаты</router-link> -->

      <!-- Ссылка на логин видна всем (или только если не авторизован) -->
      <router-link v-if="!store.role" to="/login">Логин</router-link> |

      <!-- Дашборд только для преподавателя и админа -->
      <router-link v-if="store.hasRole('teacher', 'admin')" to="/dashboard">Дашборд</router-link> |

      <!-- Предпочтения и Результаты только для студента -->
      <router-link v-if="store.hasRole('student')" to="/preferences">Предпочтения</router-link> |
      <router-link v-if="store.hasRole('student')" to="/results">Результаты</router-link>

      <!-- Кнопка выхода, если авторизован -->
      <button v-if="store.role" @click="logout">Выйти</button>

      <!-- Индикация текущей роли (требование #51) -->
      <span v-if="store.role" class="role-badge">
        Вы вошли как: {{ roleLabel }}
      </span>
    </nav>
    <hr />
    <router-view></router-view>
  </div>
</template>

<script setup>
// import { useRoute, useRouter } from 'vue-router'
import { useRouter } from 'vue-router'
import { useAppStore } from './stores/app'
import { computed } from 'vue'

const store = useAppStore()
// const route = useRoute()
const router = useRouter()

const roleLabel = computed(() => {
  switch (store.role) {
    case 'teacher': return 'Преподаватель'
    case 'student': return 'Студент'
    case 'admin': return 'Администратор'
    default: return store.role
  }
})

function logout() {
  localStorage.removeItem('apiToken')
  localStorage.removeItem('userName')
  localStorage.removeItem('userRole')
  //store.setRole('teacher')
  store.setRole('')
  router.push('/login')
}
</script>

<style scoped>
nav {
  padding: 20px;
}
nav a {
  margin: 0 10px;
  text-decoration: none;
  color: #42b983;
}
nav a.router-link-active {
  font-weight: bold;
}
nav a.hover {
  text-decoration: underline;
}
.role-badge {
  margin-left: 12px;
  color: #374151;
  font-size: 14px;
}
</style>
