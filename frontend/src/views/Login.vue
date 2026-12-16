<template>
  <div class="login-page">
    <div class="login-card">
      <h1>Вход</h1>
      <p class="muted">Войдите, чтобы управлять темами и выбирать предпочтения.</p>

      <form @submit.prevent="onSubmit">
        <label>
          Email
          <input
            v-model.trim="form.email"
            type="email"
            placeholder="you@example.com"
            autocomplete="username"
            :disabled="loading"
          />
          <span v-if="errors.email" class="error">{{ errors.email }}</span>
        </label>

        <label>
          Пароль
          <input
            v-model="form.password"
            type="password"
            placeholder="••••••••"
            autocomplete="current-password"
            :disabled="loading"
          />
          <span v-if="errors.password" class="error">{{ errors.password }}</span>
        </label>

        <div v-if="demoMode" class="role-row">
          <span class="muted">Демо-роль:</span>
          <label class="radio">
            <input v-model="form.role" type="radio" value="teacher" />
            Преподаватель
          </label>
          <label class="radio">
            <input v-model="form.role" type="radio" value="student" />
            Студент
          </label>
          <label class="radio">
            <input v-model="form.role" type="radio" value="admin" />
            Администратор
          </label>
        </div>

        <p v-if="serverError" class="error server">{{ serverError }}</p>

        <button class="btn primary" type="submit" :disabled="loading">
          {{ loading ? 'Вход…' : demoMode ? 'Демо-вход' : 'Войти' }}
        </button>

        <p v-if="demoMode" class="hint">
          Бэкенд недоступен. Демо-вход подставит выбранную роль без проверки пароля.
        </p>
      </form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { login } from '../ax/auth'
import { useAppStore } from '../stores/app'

const router = useRouter()
const store = useAppStore()

const form = reactive({ email: '', password: '', role: 'student' })
const errors = reactive({ email: '', password: '' })
const serverError = ref('')
const loading = ref(false)
const demoMode = ref(false)

function validate() {
  errors.email = ''
  errors.password = ''
  if (!form.email) errors.email = 'Введите email'
  else if (!/^\S+@\S+\.\S+$/.test(form.email)) errors.email = 'Некорректный email'
  if (!form.password) errors.password = 'Введите пароль'
  else if (form.password.length < 6) errors.password = 'Минимум 6 символов'
  return !errors.email && !errors.password
}

// Редирект по роли после входа
function redirectByRole() {
  if (store.role === 'student') router.push('/preferences')
  else router.push('/dashboard') // teacher и admin
}

async function onSubmit() {
  serverError.value = ''
  if (!validate()) return

  // Демо-режим: бэкенд недоступен, входим под выбранной ролью
  if (demoMode.value) {
    demoLogin()
    return
  }

  loading.value = true
  try {
    const data = await login(form.email, form.password)
    if (!data?.token) throw new Error('Сервер не вернул токен')
    store.setSession({ token: data.token, user: data.user })
    redirectByRole()
  } catch (err) {
    const status = err?.response?.status
    if (status === 401) {
      serverError.value = 'Неверный email или пароль'
    } else if (!err?.response || status >= 500) {
      // нет ответа (бэкенд не запущен) или 5xx (например, недоступна БД)
      demoMode.value = true
      serverError.value = 'Бэкенд или БД недоступны. Доступен демо-вход.'
    } else {
      serverError.value = 'Ошибка сервера. Попробуйте позже.'
      console.error(err)
    }
  } finally {
    loading.value = false
  }
}

// Запасной демо-вход без бэкенда
function demoLogin() {
  const names = {
    student: 'Студент Демо',
    teacher: 'Преподаватель Демо',
    admin: 'Администратор Демо',
  }
  store.setSession({
    token: 'demo.' + btoa(`${form.email}:${Date.now()}`),
    user: { name: names[form.role], role: form.role, email: form.email },
  })
  redirectByRole()
}
</script>

<style scoped>
.login-page {
  min-height: 70vh;
  display: flex;
  align-items: center;
  justify-content: center;
}
.login-card {
  width: 100%;
  max-width: 420px;
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  padding: 28px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, .06);
}
h1 { margin: 0 0 6px; }
.muted { color: #6b7280; margin-top: 0; }
form { display: flex; flex-direction: column; gap: 14px; margin-top: 16px; }
label { display: flex; flex-direction: column; gap: 4px; font-size: 14px; }
input[type="email"],
input[type="password"] {
  padding: 10px;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  font: inherit;
}
.role-row { display: flex; align-items: center; gap: 14px; font-size: 14px; flex-wrap: wrap; }
.radio { flex-direction: row; align-items: center; gap: 6px; }
.btn {
  padding: 10px 16px;
  border-radius: 8px;
  border: 1px solid #d1d5db;
  background: #fff;
  cursor: pointer;
  font: inherit;
}
.btn.primary { background: #3b4cca; color: #fff; border-color: #3b4cca; }
.btn:disabled { opacity: .6; cursor: not-allowed; }
.error { color: #dc2626; font-size: 12px; }
.error.server { font-size: 14px; }
.hint { color: #6b7280; font-size: 12px; }
</style>
