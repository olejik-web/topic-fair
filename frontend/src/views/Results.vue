<template>
  <div class="page">
    <h1>Ваш результат</h1>

    <div class="assigned card">
      <p class="label">Вам назначена тема</p>
      <h2>{{ store.assignment.topicTitle }}</h2>
      <p class="muted">Руководитель: {{ store.assignment.supervisor }}</p>
    </div>

    <div class="why card">
      <h3>{{ store.assignment.explanation.title }}</h3>
      <p>{{ store.assignment.explanation.text }}</p>
    </div>

    <router-link to="/preferences" class="btn primary">Мои предпочтения</router-link>
  </div>
</template>

<script setup>
import { useAppStore } from '../stores/app'
const store = useAppStore()
</script>

<style scoped>
.page { max-width: 700px; margin: 0 auto; }
.card { border: 1px solid #e5e7eb; border-radius: 10px; padding: 20px; margin-bottom: 16px; }
.assigned .label { font-size: 13px; color: #6b7280; margin: 0; }
.assigned h2 { margin: 6px 0; color: #3b4cca; }
.why { background: #f9fafb; }
.muted { color: #6b7280; }
.btn { display: inline-block; padding: 10px 16px; border-radius: 8px; text-decoration: none; }
.btn.primary { background: #3b4cca; color: #fff; }
</style>