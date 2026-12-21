<template>
  <div class="page">
    <!-- 1. СОСТОЯНИЯ ЗАГРУЗКИ И ОШИБКИ -->
    <div v-if="store.topicsLoading" class="empty">Загрузка тем...</div>
    <div v-else-if="store.topicsError" class="error">
      {{ store.topicsError }}
    </div>

    <!-- 2. ОСНОВНОЙ КОНТЕНТ (показывается, если загрузка успешна) -->
    <template v-else>
      <!-- ЭКРАН ПОДТВЕРЖДЕНИЯ -->
      <div v-if="store.justPublished" class="success">
        <h2>Тема опубликована</h2>
        <p class="highlight">
          {{ store.justPublished.title }}, квота: {{ store.justPublished.slots }}
        </p>
        <p class="muted">
          {{
            store.justPublished.candidate_names?.length
              ? `Предпочтения: ${store.justPublished.candidate_names.join(', ')}`
              : 'Предпочтения не указаны.'
          }}
        </p>
        <!-- <div class="card">
          <h3>{{ store.justPublished.title }}</h3>
          <p>{{ store.justPublished.course }}</p>
          <p>{{ store.justPublished.slots }} места · выбор до {{ store.justPublished.deadline }}</p>
        </div> -->
        <button class="btn primary" @click="store.justPublished = null">
          Вернуться к моим темам
        </button>
      </div>

      <!-- СПИСОК ТЕМ -->
      <div v-else>
        <div class="header-row">
          <div>
            <h1>Мои темы</h1>
            <p class="muted">Управляйте темами и количеством мест для студентов.</p>
          </div>
          <button v-if="store.hasRole('teacher')" class="btn primary" @click="showForm = true">
            + Добавить тему
          </button>
        </div>

        <!-- <div class="notice">
          Все опубликованные темы появятся у студентов {{ publishDateLabel }} в 09:00.
        </div> -->

        <!-- ПУСТОЕ СОСТОЯНИЕ -->
        <div v-if="store.publishedTopics.length === 0" class="empty">
          <!-- <template v-if="store.hasRole('teacher')">
            У вас пока нет тем. Нажмите «Добавить тему», чтобы создать первую.
          </template>
          <template v-else>
            Опубликованных тем пока нет.
          </template> -->
        </div>

        <!-- СПИСОК -->
        <div v-else class="list">
          <div v-for="t in store.publishedTopics" :key="t.id" class="card">
            <div class="card-head">
              <h3>{{ t.title }}</h3>
              <span class="badge">Опубликована</span>
            </div>
            <!-- <p class="muted">{{ t.description }}</p>
            <p class="meta">{{ t.course }} · {{ t.slots }} места · выбор до {{ t.deadline }}</p> -->
            <p class="meta">Квота: {{ t.slots }} мест</p>
            <p v-if="t.candidate_names?.length" class="meta">
              Предпочтения: {{ t.candidate_names.join(', ') }}
            </p>
          </div>
        </div>
      </div>
    </template>

    <!-- 3. МОДАЛЬНОЕ ОКНО (всегда доступно, если showForm === true) -->
    <div v-if="showForm && store.hasRole('teacher')" class="modal">
      <div class="modal-box">
        <h2>Добавить тему</h2>
        <p class="muted">Шаг 1 из 1 · Все поля обязательны, кроме предпочтений</p>

        <label>
          Название темы
          <input v-model="store.draft.title" type="text" />
          <span v-if="store.draftErrors.title" class="error">{{ store.draftErrors.title }}</span>
        </label>

        <label>
          Квота мест
          <input v-model.number="store.draft.slots" type="number" min="1" />
          <span v-if="store.draftErrors.slots" class="error">{{ store.draftErrors.slots }}</span>
        </label>

        <!-- <label>
          Краткое описание
          <textarea v-model="store.draft.description" rows="3"></textarea>
          <span v-if="store.draftErrors.description" class="error">{{ store.draftErrors.description }}</span>
        </label>

        <div class="row">
          <label>
            Курс / направление
            <input v-model="store.draft.course" type="text" />
          </label>
          <label>
            Количество мест (слоты)
            <input v-model.number="store.draft.slots" type="number" min="1" />
            <span v-if="store.draftErrors.slots" class="error">{{ store.draftErrors.slots }}</span>
          </label>
        </div>

        <label>
          Дедлайн выбора
          <input v-model="store.draft.deadline" type="date" />
          <span v-if="store.draftErrors.deadline" class="error">{{ store.draftErrors.deadline }}</span>
        </label> -->

        <label>
          Фамилии и имена студентов-кандидатов (через запятую или с новой строки, необязательно)
          <textarea
            v-model="store.draft.candidateNames"
            rows="2"
            placeholder="Иванов Иван Иванович, Петрова Анна Сергеевна"
          ></textarea>
          <span v-if="store.draftErrors.candidateNames" class="error">
            {{ store.draftErrors.candidateNames }}
          </span>
        </label>

        <p v-if="store.publishError" class="error" role="alert">{{ store.publishError }}</p>

        <div class="actions">
          <button class="btn primary" :disabled="!store.isDraftValid" @click="submit">
            Опубликовать тему
          </button>
          <button class="btn" @click="showForm = false">Отмена</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
// import { ref, computed, onMounted } from 'vue'
import { ref, onMounted } from 'vue'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const showForm = ref(false)

// Загружаем темы при открытии страницы
onMounted(() => {
  store.fetchRoundInfo()
  store.fetchPublishedTopics()
})

// Безопасное вычисление даты (если store.roundInfo.publishDate вдруг undefined)
// const publishDateLabel = computed(() => {
//   if (!store.roundInfo.publishDate) return 'скоро'
//   return new Date(store.roundInfo.publishDate).toLocaleDateString('ru-RU', {
//     day: 'numeric',
//     month: 'long',
//   })
// })

// Отправка формы
async function submit() {
  // publishDraft теперь асинхронный, поэтому используем await
  const success = await store.publishDraft()
  if (success) {
    showForm.value = false
  }
}
</script>

<style scoped>
.page {
  max-width: 900px;
  margin: 0 auto;
}
.header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.notice {
  background: #eef2ff;
  padding: 10px 14px;
  border-radius: 8px;
  margin: 16px 0;
  color: #3b4cca;
}
.list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.card {
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  padding: 16px;
}
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.badge {
  background: #dcfce7;
  color: #166534;
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 12px;
}
.muted {
  color: #6b7280;
}
.meta {
  color: #374151;
  font-size: 14px;
}
.empty {
  padding: 30px;
  text-align: center;
  color: #6b7280;
  border: 1px dashed #d1d5db;
  border-radius: 10px;
}
.error {
  padding: 16px;
  background: #fee2e2;
  color: #991b1b;
  border-radius: 8px;
  margin-bottom: 16px;
}
.btn {
  padding: 8px 14px;
  border-radius: 8px;
  border: 1px solid #d1d5db;
  background: #fff;
  cursor: pointer;
}
.btn.primary {
  background: #3b4cca;
  color: #fff;
  border-color: #3b4cca;
}
.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.modal {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.3);
  display: flex;
  align-items: center;
  justify-content: center;
}
.modal-box {
  background: #fff;
  padding: 24px;
  border-radius: 12px;
  width: 520px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 14px;
}
input,
textarea {
  padding: 8px;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  font: inherit;
}
.row {
  display: flex;
  gap: 12px;
}
.row label {
  flex: 1;
}
.actions {
  display: flex;
  gap: 10px;
  margin-top: 8px;
}
.success {
  text-align: center;
  padding: 30px;
}
.highlight {
  font-size: 20px;
  color: #3b4cca;
  font-weight: 600;
}
</style>
