<template>
  <div class="page">
    <h1>Ваш результат</h1>

    <!-- Загрузка: состояние idle бывает до первого запроса на монтировании -->
    <div v-if="store.resultState === 'idle' || store.resultState === 'loading'" class="card">
      Загрузка результата...
    </div>

    <!-- Ошибка запроса -->
    <div v-else-if="store.resultState === 'error'" class="card warning">
      {{ store.resultError }}
    </div>

    <!-- Дедлайн не наступил: распределение ещё не проведено -->
    <div v-else-if="store.resultState === 'pending'" class="card">
      <h2>Распределение ещё не проведено</h2>
      <p>Результат появится после окончания приёма предпочтений. Пожалуйста, ожидайте.</p>
      <div class="actions">
        <router-link to="/preferences" class="btn">Мои предпочтения</router-link>
      </div>
    </div>

    <!-- Активного раунда нет -->
    <div v-else-if="store.resultState === 'no-round'" class="card empty-state">
      <p class="muted">Активный раунд распределения не найден.</p>
      <p class="muted">Результат появится, когда администратор объявит раунд.</p>
    </div>

    <!-- Студент не сохранил список тем и не участвовал -->
    <div v-else-if="store.resultState === 'no-participation'" class="card empty-state">
      <p class="muted">Вы не сохранили список тем, поэтому не участвовали в распределении.</p>
      <router-link to="/preferences" class="btn primary">Перейти к выбору тем</router-link>
    </div>

    <template v-else-if="store.resultState === 'ready' && store.assignmentResult">
      <!-- Тема назначена -->
      <div v-if="store.assignmentResult.status === 'assigned'" class="assigned card">
        <p class="label">Вам назначена тема</p>
        <h2>{{ store.assignmentResult.topic_title }}</h2>
        <p v-if="store.assignmentResult.supervisor" class="muted">
          Руководитель: {{ store.assignmentResult.supervisor }}
        </p>
        <p v-if="hasRank" class="muted">
          Эта тема была №{{ store.assignmentResult.rank_received }} в вашем списке.
        </p>
      </div>

      <!-- Тема не назначена -->
      <div v-else class="card warning">
        <h2>Тема не назначена</h2>
        <p>
          Ни одна из выбранных тем не досталась: все места заняли студенты с более высоким
          приоритетом.
        </p>
        <router-link to="/preferences" class="btn">Мои предпочтения</router-link>
      </div>

      <!-- Объяснения: почему темы выше полученной не достались (BR-06) -->
      <div v-if="store.assignmentResult.explanations?.length" class="why card">
        <h3>{{ explanationsTitle }}</h3>
        <div
          v-for="item in store.assignmentResult.explanations"
          :key="item.topic_id"
          class="explanation-item"
        >
          <p class="explanation-head">
            <strong>{{ item.topic_title }}</strong>
            <span class="muted">— №{{ item.rank_in_list }} в вашем списке</span>
          </p>
          <p class="reason">{{ item.reason }}</p>
        </div>
      </div>

      <!-- Объяснений нет: своя формулировка для назначенной и неназначенной темы -->
      <p v-else class="no-exp card">{{ emptyExplanationsText }}</p>

      <!-- Правило 1 -->
      <div v-if="store.assignmentResult.status === 'assigned'" class="rule1-note">
        <p>
          Отсутствие нарушающей пары не исключает выгодный обмен темами между двумя студентами.
          Такой обмен возможен. Его ограничивают предпочтения преподавателей. Само распределение
          обмену не мешает.
        </p>
      </div>
    </template>

    <!-- Страховка: неизвестное состояние или ready без данных -->
    <div v-else class="card warning">Не удалось показать результат. Обновите страницу.</div>
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useAppStore } from '../stores/app'

const store = useAppStore()

const explanationsTitle = computed(() =>
  store.assignmentResult?.status === 'assigned'
    ? 'Почему не достались темы выше'
    : 'Почему темы не достались'
)

// rank_received равен 1 у первой темы списка, поэтому проверяем на null, а не на истинность.
const hasRank = computed(() => {
  const rank = store.assignmentResult?.rank_received
  return rank !== null && rank !== undefined
})

const emptyExplanationsText = computed(() =>
  store.assignmentResult?.status === 'assigned'
    ? 'В вашем списке нет тем выше полученной. Объяснений нет.'
    : 'Подробные объяснения недоступны.'
)

onMounted(() => {
  store.fetchResult()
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
.explanation-head {
  margin: 0;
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
