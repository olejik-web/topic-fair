<template>
  <div class="login-page">
    <div class="login-card">
      <h1>Логин</h1>
      <p class="muted">Чтобы выбрать предпочтения и управлять темами, выполните вход в систему.</p>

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
          Password
          <input
            v-model="form.password"
            type="password"
            placeholder="••••••••"
            autocomplete="current-password"
            :disabled="loading"
          />
          <span v-if="errors.password" class="error">{{ errors.password }}</span>
        </label>

        <div class="role-row">
          <span class="muted">Войти как:</span>
          <label class="radio">
            <input v-model="form.role" type="radio" value="teacher" :disabled="loading" />
            Преподаватель
          </label>
          <label class="radio">
            <input v-model="form.role" type="radio" value="student" :disabled="loading" />
            Студент
          </label>
          <label class="radio">
            <input v-model="form.role" type="radio" value="admin" :disabled="loading" />
            Администратор
          </label>
        </div>

        <p v-if="serverError" class="error server">{{ serverError }}</p>

        <button class="btn primary" type="submit" :disabled="loading">
          {{ loading ? 'Вход…' : 'Войти' }}
        </button>

        <!-- Демо-вход: только если явно включён флаг ИЛИ бэкенд вернул 404 -->
        <div v-if="demoAvailable" class="demo-block">
          <p class="hint">
            Бэкенд недоступен. Можно войти в демо-режиме (любой email + пароль от 6 символов).
          </p>
          <button type="button" class="btn demo" :disabled="loading" @click="doDemoLogin">
            Войти в демо-режиме
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import service from '../ax/query'
import { useAppStore } from '../stores/app'

const router = useRouter()
const store = useAppStore()

const form = reactive({
  email: '',
  password: '',
  role: 'teacher',
})

const errors = reactive({ email: '', password: '' })
const serverError = ref('')
const loading = ref(false)
// Флаг "бэкенд недоступен" (404 или сеть), но НЕ выполняем вход автоматически
const backendUnavailable = ref(false)

const demoAvailable = computed(() => {
  // return import.meta.env.VITE_DEMO_MODE === 'true' || backendUnavailable.value
  return import.meta.env.VITE_DEMO_MODE === 'true'
})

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
  backendUnavailable.value = false
  if (!validate()) return

  loading.value = true
  try {
    const { data } = await service.post('/auth/login', {
      email: form.email,
      password: form.password,
    })

    if (!data?.token) throw new Error('Сервер не вернул токен')

    localStorage.setItem('apiToken', data.token)

    // сохраняем роль и в стор, и в localStorage
    const userRole = data.user?.role || form.role
    store.setRole(userRole)
    localStorage.setItem('userRole', userRole)

    if (data.user?.name) localStorage.setItem('userName', data.user.name)

    redirectByRole()
  } catch (err) {
    const status = err?.response?.status

    if (status === 401) {
      serverError.value = 'Неверный email или пароль'
    } else if (status === 404 || !err?.response) {
      // Бэкенд недоступен — показываем кнопку демо-входа, но НЕ логиним автоматически
      backendUnavailable.value = true
      serverError.value = 'Бэкенд недоступен. Можно войти в демо-режиме.'
    } else {
      serverError.value = 'Ошибка сервера. Попробуйте позже.'
      console.error(err)
    }
  } finally {
    loading.value = false
  }
}

// Демо-вход — только по явному клику
function doDemoLogin() {
  const fakeToken = 'demo.' + btoa(`${form.email || 'demo@example.com'}:${Date.now()}`)
  localStorage.setItem('apiToken', fakeToken)
  localStorage.setItem('userRole', form.role)
  store.setRole(form.role)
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
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.06);
}
h1 {
  margin: 0 0 6px;
}
.muted {
  color: #6b7280;
  margin-top: 0;
}
form {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin-top: 16px;
}
label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 14px;
}
input[type='email'],
input[type='password'] {
  padding: 10px;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  font: inherit;
}
.role-row {
  display: flex;
  align-items: center;
  gap: 14px;
  font-size: 14px;
}
.radio {
  flex-direction: row;
  align-items: center;
  gap: 6px;
}
.btn {
  padding: 10px 16px;
  border-radius: 8px;
  border: 1px solid #d1d5db;
  background: #fff;
  cursor: pointer;
  font: inherit;
}
.btn.primary {
  background: #3b4cca;
  color: #fff;
  border-color: #3b4cca;
}
.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.error {
  color: #dc2626;
  font-size: 12px;
}
.error.server {
  font-size: 14px;
}
.hint {
  color: #6b7280;
  font-size: 12px;
}
</style>
