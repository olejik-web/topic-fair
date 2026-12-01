import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useAppStore = defineStore('app', () => {
  // ---- РОЛЬ ----
  const role = ref('teacher') // 'teacher' | 'student'
  function setRole(r) { role.value = r }

  // ---- ПРЕПОДАВАТЕЛЬ ----
  // Темы, опубликованные преподавателем
  const publishedTopics = ref([
    {
      id: 1,
      title: 'Навигатор стажировок',
      description: 'Сервис подбора стажировок с учётом навыков и интересов студента.',
      course: '4 курс · Прикладная информатика',
      slots: 2,
      deadline: '2026-12-25',
      status: 'published',
      supervisor: 'Иванов И.И.',
    },
    {
      id: 2,
      title: 'Аналитика обучения',
      description: 'Панель для анализа учебного прогресса и персональных рекомендаций.',
      course: '4 курс · Прикладная информатика',
      slots: 1,
      deadline: '2026-12-25',
      status: 'published',
      supervisor: 'Петрова А.С.',
    },
  ])

  // Черновик новой темы
  const draft = ref({
    title: '',
    description: '',
    course: '4 курс · Прикладная информатика',
    slots: 3,
    deadline: '2026-12-25',
  })

  // Валидация формы
  const draftErrors = computed(() => {
    const e = {}
    if (!draft.value.title.trim()) e.title = 'Укажите название темы'
    if (!draft.value.description.trim()) e.description = 'Добавьте краткое описание'
    if (!draft.value.slots || draft.value.slots < 1) e.slots = 'Минимум 1 место'
    if (!draft.value.deadline) e.deadline = 'Укажите дедлайн'
    else if (new Date(draft.value.deadline) < new Date()) e.deadline = 'Дедлайн уже прошёл'
    return e
  })

  const isDraftValid = computed(() => Object.keys(draftErrors.value).length === 0)

  // Публикация
  const publishDate = ref('2026-12-10T09:00:00')
  const justPublished = ref(null) // последняя опубликованная тема — для экрана подтверждения

  function publishDraft() {
    if (!isDraftValid.value) return false
    const topic = {
      id: Date.now(),
      ...draft.value,
      status: 'published',
      supervisor: 'Вы',
    }
    publishedTopics.value.push(topic)
    justPublished.value = topic
    // сброс черновика
    draft.value = {
      title: '',
      description: '',
      course: '4 курс · Прикладная информатика',
      slots: 3,
      deadline: '2026-12-25',
    }
    return true
  }

  // ---- СТУДЕНТ ----
  // Все темы, доступные студентам (из опубликованных)
  const allTopics = computed(() => publishedTopics.value.filter(t => t.status === 'published'))

  // Предпочтения студента — массив id в порядке приоритета
  const preferences = ref([])

  function togglePreference(id) {
    const topic = allTopics.value.find(t => t.id === id)
    if (!topic) return
    // если мест нет — не добавляем
    if (topic.slots - takenBy(id) <= 0 && !preferences.value.includes(id)) return
    const i = preferences.value.indexOf(id)
    if (i === -1) preferences.value.push(id)
    else preferences.value.splice(i, 1)
  }

  function movePreference(from, to) {
    if (to < 0 || to >= preferences.value.length) return
    const arr = preferences.value
    const [item] = arr.splice(from, 1)
    arr.splice(to, 0, item)
  }

  function isSelected(id) { return preferences.value.includes(id) }

  // «занятые» места (заглушка — в реальности с бэка)
  const takenMap = ref({ 1: 1, 2: 1 })
  function takenBy(id) { return takenMap.value[id] || 0 }

  function freeSlots(topic) {
    return Math.max(0, topic.slots - takenBy(topic.id))
  }

  // Сохранение предпочтений
  const preferencesSavedUntil = ref('2026-12-25')
  const preferencesSavedAt = ref(null)
  function savePreferences() {
    preferencesSavedAt.value = new Date().toISOString()
    return true
  }

  // ---- РЕЗУЛЬТАТ РАСПРЕДЕЛЕНИЯ ----
  // Демо-результат (по правилу: при конфликте побеждает тот, у кого тема выше в списке)
  const assignment = ref({
    topicId: 2,
    topicTitle: 'Аналитика обучения',
    supervisor: 'Петрова А.С.',
    explanation: {
      title: 'Почему так',
      text:
        'Тема №1 в вашем списке досталась студенту, который указал её приоритетом №1 (у вас — №2). ' +
        'Распределение проводилось по правилу: при конфликте побеждает тот, у кого тема выше в списке.',
    },
  })

  return {
    role, setRole,
    publishedTopics, draft, draftErrors, isDraftValid, publishDate, justPublished, publishDraft,
    allTopics, preferences, togglePreference, movePreference, isSelected,
    takenBy, freeSlots,
    preferencesSavedUntil, preferencesSavedAt, savePreferences,
    assignment,
  }
})