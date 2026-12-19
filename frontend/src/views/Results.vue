<template>
  <div class="page">
    <h1>Ваш результат</h1>
    <!-- Проверка загрузки -->
    <div v-if="store.resultLoading">Загрузка результата...</div>
    <div v-else-if="store.resultError" class="card warning">{{ store.resultError }}</div>

    <!--У нас будет 4 состояния: студент не выбрал предпочтения; предпочтения есть, но распределение не запущено; -->
    <!--//распределение выполнено, но тема не досталась; тема назначена. -->

    <!-- 1-е Состояние -->
    <div v-else-if="store.preferences.length === 0" class="card empty-state">
      <p class="muted">Вы пока не выбрали ни одной темы.</p>
      <router-link to="/preferences" class="btn primary">Перейти к выбору тем</router-link>
    </div>

    <!-- 2-е Состояние: Ожидание -->
    <div v-else-if="!store.distributionRun" class="card">
      <p>Распределение еще не проведено администратором. Пожалуйста, ожидайте.</p>
    </div>

    <!-- 3-е Состояние -->
    <div v-else-if="store.assignmentResult.status === 'unassigned'" class="card warning">
      <h2>Тема не назначена</h2>
      <p>{{ store.assignmentResult.message }}</p>
      <!-- Ссылка на предпочтения уместна, если распределение можно переиграть,
           но если дедлайн прошел, лучше убрать. Оставим для информативности. -->
      <router-link to="/preferences" class="btn">Мои предпочтения</router-link>
    </div>

    <!-- 4-е состояние -->
    <div v-else-if="store.assignmentResult && store.assignmentResult.status === 'assigned'">
      <div class="assigned card">
        <p class="label">Вам назначена тема</p>
        <h2>{{ store.assignmentResult.topicTitle }}</h2>
        <p class="muted">Руководитель: {{ store.assignmentResult.supervisor }}</p>
      </div>

      <!-- Объяснения по невыигранным темам -->
      <div v-if="store.assignmentResult.explanation.hasHigher" class="why card">
        <h3>{{ store.assignmentResult.explanation.title }}</h3>
        <div
          v-for="(item, i) in store.assignmentResult.explanation.items"
          :key="i"
          class="explanation-item"
        >
          <strong>{{ item.topicTitle }}</strong>
          <p class="reason">{{ item.reason }}</p>
        </div>
      </div>

      <!-- Нет тем выше полученной -->
      <p v-else class="no-exp card">В вашем списке нет тем выше полученной. Объяснений нет.</p>

      <!-- Правило 1 -->
      <div class="rule1-note">
        <p>
          Отсутствие нарушающей пары не исключает выгодный обмен темами между двумя студентами.
          Такой обмен возможен. Его ограничивают предпочтения преподавателей. Само распределение
          обмену не мешает.
        </p>
      </div>

      <div class="actions">
        <router-link to="/preferences" class="btn primary">Мои предпочтения</router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useAppStore } from '../stores/app'
const store = useAppStore()

onMounted(() => {
  store.fetchResult() // Пытаемся получить результат с сервера
})
</script>

<style scoped>
.page {
  max-width: 700px;
  margin: 0 auto;
}
.card {
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  padding: 20px;
  margin-bottom: 16px;
}
.assigned .label {
  font-size: 13px;
  color: #6b7280;
  margin: 0;
}
.assigned h2 {
  margin: 6px 0;
  color: #3b4cca;
}
.why {
  background: #f9fafb;
}
.muted {
  color: #6b7280;
}
.btn {
  display: inline-block;
  padding: 10px 16px;
  border-radius: 8px;
  text-decoration: none;
  cursor: pointer;
  border: 1px solid #d1d5db;
  background: #fff;
  font: inherit;
}
.btn.primary {
  background: #3b4cca;
  color: #fff;
  border-color: #3b4cca;
}
.empty-state {
  text-align: center;
  padding: 40px;
}
.error {
  padding: 16px;
  background: #fee2e2;
  color: #991b1b;
  border-radius: 8px;
}
.warning {
  background: #fff3cd;
  border-color: #ffeeba;
}
.warning h2 {
  color: #856404;
  margin-top: 0;
}
.actions {
  margin-top: 20px;
}
.explanation-item {
  padding: 10px 0;
  border-bottom: 1px solid #e6ebf0;
}
.explanation-item:last-child {
  border-bottom: 0;
}
.reason {
  color: #6b7280;
  font-size: 14px;
  margin-top: 4px;
}
.rule1-note {
  margin-top: 16px;
  padding: 12px 14px;
  background: #faf6ee;
  border-left: 3px solid #c4a15a;
  font-size: 14px;
  border-radius: 4px;
}
.no-exp {
  color: #6b7280;
  font-style: italic;
}
</style>
