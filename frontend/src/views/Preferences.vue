<template>
  <div class="page">
    <!-- Вкладки -->
    <div class="tabs">
      <button :class="{ active: tab === 'feed' }" @click="tab = 'feed'">Лента тем</button>
      <button :class="{ active: tab === 'prefs' }" @click="tab = 'prefs'">Мои предпочтения</button>
      <button :class="{ active: tab === 'rules' }" @click="tab = 'rules'">Правила</button>
    </div>

    <!-- ЛЕНТА -->
    <div v-if="tab === 'feed'">
      <h1>Найдите свою тему</h1>
      <p class="muted">Добавляйте темы, затем расставьте их по важности.</p>

      <!-- Состояния загрузки/ошибки/пустоты -->
      <div v-if="store.allTopicsLoading" class="empty">Загрузка тем...</div>
      <div v-else-if="store.allTopicsError" class="error">{{ store.allTopicsError }}</div>
      <div v-else-if="store.allTopics.length === 0" class="empty">Тем пока нет.</div>

      <div v-else class="cards">
        <div
          v-for="t in store.allTopics"
          :key="t.id"
          class="card"
          :class="{ disabled: store.freeSlots(t) === 0 }"
        >
          <div class="card-head">
            <h3>{{ t.title }}</h3>
            <span v-if="store.freeSlots(t) === 0" class="badge full">Мест нет</span>
          </div>
          <p class="muted">{{ t.description }}</p>
          <p class="meta">Руководитель: {{ t.supervisor }}</p>
          <p class="meta">Свободно: {{ store.freeSlots(t) }} из {{ t.slots }}</p>
          <button
            class="btn"
            :disabled="store.freeSlots(t) === 0 && !store.isSelected(t.id)"
            @click="store.togglePreference(t.id)"
          >
            {{ store.isSelected(t.id) ? '✓ В предпочтениях' : '+ В предпочтениях' }}
          </button>
        </div>
      </div>
    </div>

    <!-- ПРЕДПОЧТЕНИЯ -->
    <div v-if="tab === 'prefs'">
      <h1>Мои предпочтения</h1>

      <div v-if="store.preferences.length === 0" class="empty">
        Вы пока не выбрали ни одной темы. Перейдите в «Ленту тем» и добавьте несколько.
      </div>

      <div v-if="!isDeadlinePassed" class="alert">
        Дедлайн выбора тем прошел. Изменение предпочтений недоступно.
      </div>
      <div v-else>
        <p class="meta">
          Введите номер ранга (1, 2, 3...) для каждой темы. Два одинаковых номера не сохраняются.
        </p>

        <ol class="prefs">
          <li v-for="id in store.preferences" :key="id" class="pref-item">
            <input
              :value="ranks[id]"
              type="number"
              min="1"
              class="rank-input"
              placeholder="№"
              @input="onRankInput(id, $event)"
            />
            <div class="pref-body">
              <strong>{{ topicById(id)?.title }}</strong>
              <span class="muted">Руководитель: {{ topicById(id)?.supervisor }}</span>
            </div>
            <div class="pref-actions">
              <button class="btn small danger" @click="removeTopic(id)">✕</button>
            </div>
          </li>
        </ol>

        <p v-if="hasDupRanks" class="error-msg">
          Два одинаковых номера ранга. Исправьте порядок.
        </p>

        <div class="save-row">
          <button
            class="btn primary"
            :disabled="hasDupRanks || hasEmptyRanks || saving"
            @click="save"
          >
            {{ saving ? 'Сохранение...' : 'Сохранить предпочтения' }}
          </button>
          <span v-if="store.preferencesSavedAt" class="saved">
            Предпочтения сохранены до {{ store.preferencesSavedUntil }}. Можно менять до дедлайна.
          </span>
        </div>
      </div>
    </div>

    <!-- ПРАВИЛА -->
    <div v-if="tab === 'rules'">
      <h1>Правила распределения</h1>
      <ol class="rules">
        <li>Каждый студент расставляет темы по приоритету: 1 — самая желанная.</li>
        <li>Распределение идёт по темам сверху вниз: сначала обрабатываются темы с приоритетом №1 у всех студентов.</li>
        <li>Если на тему претендует больше студентов, чем есть мест, побеждает тот, у кого тема выше в списке.</li>
        <li>Если тема занята, алгоритм берёт следующую по вашему списку.</li>
        <li>Изменять предпочтения можно до дедлайна выбора.</li>
      </ol>
      <p class="muted">Так сервис гарантирует честность: никто не получает тему «по знакомству», только по приоритету.</p>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { useAppStore } from '../stores/app'
const store = useAppStore()
const tab = ref('feed')
const saving = ref(false)

onMounted(() => {
  store.fetchRoundInfo()
  store.fetchAllTopics()
})

const ranks = reactive({})

function syncRanks() {
  // удаляем ранги для тем, которых больше нет в списке
  for (const id of Object.keys(ranks)) {
    if (!store.preferences.includes(Number(id))) delete ranks[id]
  }
  // назначаем ранг по порядку для новых тем
  store.preferences.forEach((id, i) => {
    if (ranks[id] === undefined) ranks[id] = String(i + 1)
  })
}

syncRanks()
watch(() => store.preferences.length, syncRanks)

function onRankInput(id, e) {
  ranks[id] = e.target.value
}

const hasDupRanks = computed(() => {
  const values = Object.values(ranks).filter((v) => v !== '')
  return new Set(values).size !== values.length
})

const hasEmptyRanks = computed(() =>
  Object.values(ranks).some((v) => v === '' || v === null || v === undefined)
)

const isDeadlinePassed = computed(() => {
  if (!store.roundInfo.deadline) return false
  return new Date() > new Date(store.roundInfo.deadline)
})

function removeTopic(id) {
  delete ranks[id]
  store.togglePreference(id)
}

async function save() {
  if (saving.value) return
  saving.value = true
  try {
    // сортируем массив preferences по значению ранга
    const sorted = [...store.preferences].sort(
      (a, b) => Number(ranks[a]) - Number(ranks[b])
    )
    store.preferences.splice(0, store.preferences.length, ...sorted)
    // после сортировки пере-назначаем ранги по порядку
    sorted.forEach((id, i) => {
      ranks[id] = String(i + 1)
    })
    const success = await store.savePreferences()
    if (success) {
      alert('Изменение записано в журнал. Предпочтения сохранены.')
    } else {
      alert('Не удалось сохранить предпочтения.')
    }
  } finally {
    saving.value = false
  }
}

function topicById(id) {
  return store.allTopics.find((t) => t.id === id)
}
</script>

<style scoped>
.page { max-width: 900px; margin: 0 auto; }
.tabs { display: flex; gap: 8px; margin-bottom: 16px; }
.tabs button { padding: 8px 14px; border: 1px solid #d1d5db; background: #fff; border-radius: 8px; cursor: pointer; }
.tabs button.active { background: #3b4cca; color: #fff; border-color: #3b4cca; }
.cards { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.card { border: 1px solid #e5e7eb; border-radius: 10px; padding: 16px; display: flex; flex-direction: column; gap: 6px; }
.card.disabled { opacity: .5; }
.card-head { display: flex; justify-content: space-between; align-items: center; }
.badge.full { background: #fee2e2; color: #991b1b; padding: 2px 10px; border-radius: 999px; font-size: 12px; }
.muted { color: #6b7280; }
.meta { font-size: 13px; color: #374151; }
.btn { padding: 8px 14px; border-radius: 8px; border: 1px solid #d1d5db; background: #fff; cursor: pointer; }
.btn.primary { background: #3b4cca; color: #fff; border-color: #3b4cca; }
.btn.small { padding: 4px 8px; }
.btn.danger { color: #dc2626; border-color: #fca5a5; }
.btn:disabled { opacity: .5; cursor: not-allowed; }
.empty { padding: 30px; text-align: center; color: #6b7280; border: 1px dashed #d1d5db; border-radius: 10px; }
.prefs { list-style: none; padding: 0; display: flex; flex-direction: column; gap: 8px; }
.pref-item { display: flex; align-items: center; gap: 12px; border: 1px solid #e5e7eb; border-radius: 10px; padding: 12px; }
.pref-body { flex: 1; display: flex; flex-direction: column; }
.pref-actions { display: flex; gap: 6px; }
.rank-input {
  width: 56px;
  padding: 6px;
  text-align: center;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  font: inherit;
}
.save-row { margin-top: 16px; display: flex; align-items: center; gap: 12px; }
.saved { color: #166534; font-size: 14px; }
.rules li { margin-bottom: 8px; }
.error-msg { color: #dc2626; font-size: 13px; margin-top: 8px; }
</style>