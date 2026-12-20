<template>
  <div class="page">
    <h2>Список предпочтений</h2>
    <p v-if="!isDeadlinePassed" class="meta">
      Дедлайн не наступил. Темы с квотами — только для чтения.
    </p>

    <!-- Состояния загрузки/ошибки/пустоты -->
    <div v-if="store.allTopicsLoading" class="empty">Загрузка тем...</div>
    <div v-else-if="store.allTopicsError" class="error">{{ store.allTopicsError }}</div>

    <template v-else>
      <!-- Опубликованные темы -->
      <div class="card-list">
        <h3>Опубликованные темы</h3>
        <div
          v-for="t in store.allTopics"
          :key="t.id"
          class="topic-item"
          :class="{ disabled: store.preferences.includes(t.id) }"
          style="cursor: pointer"
          @click="addTopic(t.id)"
        >
          <span>{{ t.title }}</span>
          <span class="topic-quota">квота: {{ t.slots }}</span>
        </div>
      </div>

      <!-- Мой список -->
      <div class="form">
        <h3>Мой список</h3>

        <!-- Если дедлайн прошел, показываем предупреждение -->
        <div v-if="isDeadlinePassed" class="alert">
          Дедлайн выбора тем прошел. Изменение предпочтений недоступно.
        </div>

        <!-- Иначе показываем форму редактирования -->
        <div v-else>
          <p class="meta">
            Введите номер ранга (1, 2, 3...) для каждой темы. Два одинаковых номера не сохраняются.
          </p>

          <div v-if="store.preferences.length === 0" class="empty">
            Вы пока не выбрали ни одной темы. Кликните по теме выше.
          </div>

          <div v-else>
            <div v-for="id in store.preferences" :key="id" class="rank-entry">
              <input v-model="ranks[id]" type="number" min="1" class="rank-num" placeholder="№" />
              <div class="rank-topic">
                <span>{{ topicById(id)?.title }}</span>
              </div>
              <div class="rank-remove">
                <button type="button" @click="removeTopic(id)">Убрать</button>
              </div>
            </div>

            <p v-if="hasDupRanks" class="error-msg">
              Два одинаковых номера ранга. Исправьте порядок.
            </p>

            <div class="btn-row">
              <button
                class="btn primary"
                :disabled="hasDupRanks || hasEmptyRanks || saving"
                @click="save"
              >
                {{ saving ? 'Сохранение...' : 'Сохранить' }}
              </button>
            </div>

            <p v-if="journalMessage" class="success-text">{{ journalMessage }}</p>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const saving = ref(false)
const journalMessage = ref('')
const ranks = reactive({})

onMounted(() => {
  store.fetchRoundInfo()
  store.fetchAllTopics()
})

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

function topicById(id) {
  return store.allTopics.find((t) => t.id === id)
}

function addTopic(id) {
  if (store.preferences.includes(id)) return
  const topic = topicById(id)
  if (!topic) return
  if (store.freeSlots(topic) <= 0) {
    return
  }
  store.preferences.push(id)
  ranks[id] = String(store.preferences.length)
}

function removeTopic(id) {
  const idx = store.preferences.indexOf(id)
  if (idx !== -1) store.preferences.splice(idx, 1)
  delete ranks[id]
}

async function save() {
  if (saving.value) return
  saving.value = true
  journalMessage.value = ''

  try {
    // сортируем массив preferences по значению ранга
    const sorted = [...store.preferences].sort((a, b) => Number(ranks[a]) - Number(ranks[b]))
    store.preferences.splice(0, store.preferences.length, ...sorted)
    // после сортировки переназначаем ранги по порядку
    sorted.forEach((id, i) => {
      ranks[id] = String(i + 1)
    })
    const success = await store.savePreferences()
    if (success) {
      journalMessage.value = 'Изменение записано в журнал.'
      setTimeout(() => {
        journalMessage.value = ''
      }, 3000)
    } else {
      alert('Не удалось сохранить предпочтения.')
    }
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.page {
  max-width: 900px;
  margin: 0 auto;
}
.muted {
  color: #6b7280;
}
.meta {
  font-size: 13px;
  color: #374151;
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
.btn.small {
  padding: 4px 8px;
}
.btn.danger {
  color: #dc2626;
  border-color: #fca5a5;
}
.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.empty {
  padding: 30px;
  text-align: center;
  color: #6b7280;
  border: 1px dashed #d1d5db;
  border-radius: 10px;
}
.error-msg {
  color: #dc2626;
  font-size: 13px;
  margin-top: 8px;
}
.error {
  padding: 16px;
  background: #fee2e2;
  color: #991b1b;
  border-radius: 8px;
  margin-bottom: 16px;
}
.card-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 20px;
}
.topic-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  padding: 12px;
}
.topic-item.disabled {
  opacity: 0.5;
}
.topic-quota {
  color: #6b7280;
  font-size: 13px;
}
.rank-entry {
  display: flex;
  align-items: center;
  gap: 12px;
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  padding: 12px;
  margin-bottom: 8px;
}
.rank-num {
  width: 56px;
  padding: 6px;
  text-align: center;
  border: 1px solid #d1d5db;
  border-radius: 8px;
  font: inherit;
}
.rank-topic {
  flex: 1;
}
.alert {
  background: #fff3cd;
  border: 1px solid #ffeeba;
  color: #856404;
  padding: 10px 14px;
  border-radius: 8px;
  margin-bottom: 12px;
}
.success-text {
  color: #166534;
  font-size: 14px;
  margin-top: 8px;
}
.btn-row {
  margin-top: 12px;
}
</style>
