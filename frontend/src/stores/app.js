import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useAppStore = defineStore('app', () => {
  // ---- АВТОРИЗАЦИЯ ----
  const token = ref(localStorage.getItem('apiToken') || '')
  const role = ref(localStorage.getItem('userRole') || '') // 'student' | 'teacher' | 'admin'
  const userName = ref(localStorage.getItem('userName') || '')
  const isAuthenticated = computed(() => Boolean(token.value))

  function hasRole(...allowed) { return allowed.includes(role.value) }

  // Сохранить сессию после входа
  function setSession({ token: newToken, user }) {
    token.value = newToken
    role.value = user?.role || ''
    userName.value = user?.name || ''
    localStorage.setItem('apiToken', token.value)
    localStorage.setItem('userRole', role.value)
    localStorage.setItem('userName', userName.value)
  }

  // Сбросить сессию при выходе или истечении токена
  function clearSession() {
    token.value = ''
    role.value = ''
    userName.value = ''
    localStorage.removeItem('apiToken')
    localStorage.removeItem('userRole')
    localStorage.removeItem('userName')
  }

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
      candidatePrefs: '',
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
      candidatePrefs: '',
    },
  ])

  // Черновик новой темы
  function emptyDraft() {
    return {
      title: '',
      description: '',
      course: '4 курс · Прикладная информатика',
      slots: 3,
      deadline: '2026-12-25',
      candidatePrefs: '',
    }
  }
  const draft = ref(emptyDraft())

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
    draft.value = emptyDraft()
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
  const otherStudentsPreferences = ref([
    {studentId: 'student_2', preferences: [2, 1]},
    {studentId: 'student_3', preferences: [1, 2]},
  ])

  const distributionRun = ref(false)

  const assignmentResult = computed(() => {
    if(preferences.value.length === 0){ return null }
    
    // 1. Собираем предпочтения всех студентов
    const allStudents = [
      {studentId: 'current_user', preferences: preferences.value},
      ...otherStudentsPreferences.value
    ]
     // 2. Создаем карту вместимости тем (сколько всего мест)
    const topicSlots = {}
    allTopics.value.forEach(t => {
      topicSlots[t.id] = t.slots
    })
    // 3. Результаты
    const result = {}

    // 4. Имитируем алгоритм: идем по приоритетам (от 1-го к последнему)
    // Максимальная длина списка предпочтений у любого студента
    const maxPrefLength = Math.max(...allStudents.map(s => s.preferences.length))

    for (let priorityIndex = 0; priorityIndex < maxPrefLength; priorityIndex++){
      // На каждом шаге смотрим всех студентов, у кого есть тема с таким приоритетом
      for (const student of allStudents){
        const topicId = student.preferences[priorityIndex]
        // У студента закончились предпочтения
        if (topicId === undefined) continue
        // Пропускаем, если студент уже получил тему на предыдущих шагах
        if (result[student.studentId]) continue

        // Проверяем, есть ли свободные места на эту тему
        const topic = allTopics.value.find(t => t.id === topicId)
        if (!topic) continue
        // Сколько мест уже занято на эту тему
        const taken = Object.values(result).filter((r) => r.topicId === topicId).length
        if (taken < (topicSlots[topicId] ?? topic.slots)) {
          result[student.studentId] = {
            topicId,
            priorityIndex: priorityIndex + 1,
            topicTitle: topic.title,
            supervisor: topic.supervisor,
          }
        }
      }
    }
    // 5. Результат текущего пользователя
    const myResult = result['current_user']
    if (!myResult){
      return{
        status: 'unassigned',
        message: 'К сожалению, все выбранные вами темы уже заняты студентами с более высоким приоритетом.'
      }
    }

    // 6. Объяснение
    const items = []
    for (let i = 0; i < myResult.priorityIndex - 1; i++) {
      const loserTopicId = preferences.value[i]
      const loserTopic = allTopics.value.find((t) => t.id === loserTopicId)
      if (!loserTopic) continue

      const winners = Object.entries(result)
        .filter(([sid, r]) => sid !== 'current_user' && r.topicId === loserTopicId)
        .map(([sid]) => sid)

      items.push({
        topicTitle: loserTopic.title,
        reason: winners.length
          ? 'Квота занята теми, кого предпочел преподаватель.'
          : 'Квота занята студентами с более высоким приоритетом.',
      })
    }

    return {
      status: 'assigned',
      topicId: myResult.topicId,
      topicTitle: myResult.topicTitle,
      supervisor: myResult.supervisor,
      explanation: {
        title: 'Почему не достались другие темы',
        items,
        hasHigher: items.length > 0,
      }
    }
  })

  // Функция для "проведения" распределения (вызывается по кнопке)
  function runDistribution(){
    // Сейчас мы просто даем сигнал, что распределение "проведено"
    distributionRun.value = true
  }

  return {
    // авторизация
    token,
    role,
    userName,
    isAuthenticated,
    hasRole,
    setSession,
    clearSession,
    setRole,
    // teacher
    publishedTopics,
    draft,
    draftErrors,
    isDraftValid,
    publishDate,
    justPublished,
    publishDraft,
    // student
    allTopics,
    preferences,
    togglePreference,
    movePreference,
    isSelected,
    takenBy,
    freeSlots,
    preferencesSavedUntil,
    preferencesSavedAt,
    savePreferences,
    // results
    assignmentResult,
    runDistribution,
    distributionRun,
    otherStudentsPreferences,
  }
})