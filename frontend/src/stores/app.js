import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import service from '../ax/query'

export const useAppStore = defineStore('app', () => {
  // ---- РОЛЬ ----
  //const role = ref(localStorage.getItem('userRole') || 'teacher') // 'teacher' | 'student' | 'admin'
  const role = ref(localStorage.getItem('userRole') || '')
  function setRole(r) {
    role.value = r
  }
  function hasRole(...allowed) {
    return allowed.includes(role.value)
  }

  // ---- ПРЕПОДАВАТЕЛЬ ----
  // Темы, опубликованные преподавателем
  // const publishedTopics = ref([
  //   {
  //     id: 1,
  //     title: 'Навигатор стажировок',
  //     description: 'Сервис подбора стажировок с учётом навыков и интересов студента.',
  //     course: '4 курс · Прикладная информатика',
  //     slots: 2,
  //     deadline: '2026-12-25',
  //     status: 'published',
  //     supervisor: 'Иванов И.И.',
  //     candidatePrefs: '',
  //   },
  //   {
  //     id: 2,
  //     title: 'Аналитика обучения',
  //     description: 'Панель для анализа учебного прогресса и персональных рекомендаций.',
  //     course: '4 курс · Прикладная информатика',
  //     slots: 1,
  //     deadline: '2026-12-25',
  //     status: 'published',
  //     supervisor: 'Петрова А.С.',
  //     candidatePrefs: '',
  //   },
  // ])
  const publishedTopics = ref([])

  // Состояние загрузки
  const topicsLoading = ref(false)
  const topicsError = ref(null)

  async function fetchPublishedTopics() {
    topicsLoading.value = true
    topicsError.value = null
    try {
      const { data } = await service.get('/topics') // Возможный эндпоинт
      publishedTopics.value = data
    } catch (err) {
      topicsError.value = 'Не удалось загрузить темы'
      console.error(err)
    } finally {
      topicsLoading.value = false
    }
  }

  // Черновик новой темы
  function emptyDraft() {
    return {
      title: '',
      // description: '',
      // course: '4 курс · Прикладная информатика',
      slots: 3,
      // deadline: '2026-12-25',
      candidatePrefs: '',
    }
  }
  const draft = ref(emptyDraft())

  // Валидация формы
  const draftErrors = computed(() => {
    const e = {}
    if (!draft.value.title.trim()) e.title = 'Укажите название темы'
    // if (!draft.value.description.trim()) e.description = 'Добавьте краткое описание'
    if (!draft.value.slots || draft.value.slots < 1) e.slots = 'Минимум 1 место'
    // if (!draft.value.deadline) e.deadline = 'Укажите дедлайн'
    // else if (new Date(draft.value.deadline) < new Date()) e.deadline = 'Дедлайн уже прошёл'
    return e
  })

  const isDraftValid = computed(() => Object.keys(draftErrors.value).length === 0)

  // Парсер списка UUID: пустой ввод → null; валидный список → string[]; дубли/мусор → ошибка
  function parseCandidatePrefs(raw) {
    const text = (raw || '').trim()
    if (!text) return { value: null, error: null }

    const parts = text
      .split(/[\s,;]+/)
      .map((s) => s.trim())
      .filter(Boolean)
    const uuidRe = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
    const bad = parts.find((p) => !uuidRe.test(p))
    if (bad) {
      return { value: null, error: `Некорректный UUID: ${bad}` }
    }
    const uniq = new Set(parts.map((p) => p.toLowerCase()))
    if (uniq.size !== parts.length) {
      return { value: null, error: 'В списке есть повторяющиеся UUID' }
    }
    return { value: parts, error: null }
  }

  const justPublished = ref(null) // последняя опубликованная тема — для экрана подтверждения
  const publishError = ref(null)

  // Публикация
  //const publishDate = ref('2026-12-10T09:00:00')

  // function publishDraft() {
  //   if (!isDraftValid.value) return false
  //   const topic = {
  //     id: Date.now(),
  //     ...draft.value,
  //     status: 'published',
  //     supervisor: 'Вы',
  //   }
  //   publishedTopics.value.push(topic)
  //   justPublished.value = topic
  //   // сброс черновика
  //   draft.value = emptyDraft()
  //   return true
  // }
  async function publishDraft() {
    publishError.value = null
    if (!isDraftValid.value) return false

    const parsed = parseCandidatePrefs(draft.value.candidatePrefs)
    if (parsed.error) {
      publishError.value = parsed.error
      return false
    }

    const payload = {
      title: draft.value.title.trim(),
      slots: Number(draft.value.slots),
      candidate_prefs: parsed.value, // null либо string[] UUID
    }

    try {
      const { data } = await service.post('/topics', draft.value) // Отправляем данные
      publishedTopics.value.push(data) // Добавляем то, что вернул сервер
      // Сохраняем ответ сервера для экрана подтверждения
      justPublished.value = data
      draft.value = emptyDraft() // Очищаем форму
      return true
    } catch (err) {
      const status = err?.response?.status
      if (status === 422) {
        publishError.value = 'Проверьте введённые данные: название, квоту и список UUID.'
      } else if (status === 409) {
        publishError.value = 'Приём тем закрыт: дедлайн прошёл или раунд закрыт.'
      } else {
        publishError.value = 'Не удалось опубликовать тему. Попробуйте ещё раз.'
      }
      console.error('Ошибка публикации', err)
      return false
    }
  }

  const roundInfo = ref({ deadline: null, publishDate: null })
  async function fetchRoundInfo() {
    try {
      const { data } = await service.get('/round') // Предполагаемый эндпоинт
      roundInfo.value = data
    } catch (err) {
      console.error('Ошибка загрузки информации о раунде', err)
    }
  }

  // ---- СТУДЕНТ ----
  // Все темы, доступные студентам (из опубликованных)
  //const allTopics = computed(() => publishedTopics.value.filter(t => t.status === 'published'))
  const allTopics = ref([])
  const allTopicsLoading = ref(false)
  const allTopicsError = ref(null)

  async function fetchAllTopics() {
    allTopicsLoading.value = true
    allTopicsError.value = null
    try {
      const { data } = await service.get('/topics/available')
      allTopics.value = data
    } catch (err) {
      allTopicsError.value = 'Не удалось загрузить доступные темы'
      console.error(err)
    } finally {
      allTopicsLoading.value = false
    }
  }

  // Предпочтения студента — массив id в порядке приоритета
  const preferences = ref([])

  function togglePreference(id) {
    const topic = allTopics.value.find((t) => t.id === id)
    if (!topic) return
    // если мест нет — не добавляем
    if (freeSlots(topic) <= 0 && !preferences.value.includes(id)) return
    const i = preferences.value.indexOf(id)
    if (i === -1) preferences.value.push(id)
    else preferences.value.splice(i, 1)
  }

  // function movePreference(from, to) {
  //   if (to < 0 || to >= preferences.value.length) return
  //   const arr = preferences.value
  //   const [item] = arr.splice(from, 1)
  //   arr.splice(to, 0, item)
  // }

  function isSelected(id) {
    return preferences.value.includes(id)
  }

  // «занятые» места (заглушка — в реальности с бэка)
  // const takenMap = ref({ 1: 1, 2: 1 })
  // function takenBy(id) { return takenMap.value[id] || 0 }

  function freeSlots(topic) {
    //return Math.max(0, topic.slots - takenBy(topic.id))
    return Math.max(0, topic.slots - (topic.taken || 0))
  }

  // Сохранение предпочтений
  //const preferencesSavedUntil = ref('2026-12-25')
  const preferencesSavedUntil = computed(() => {
    if (!roundInfo.value.deadline) return '—'
    return new Date(roundInfo.value.deadline).toLocaleDateString('ru-RU', {
      day: 'numeric',
      month: 'long',
      year: 'numeric',
    })
  })
  const preferencesSavedAt = ref(null)
  async function savePreferences() {
    // preferencesSavedAt.value = new Date().toISOString()
    // return true
    try {
      await service.post('/me/preferences', { preferences: preferences.value })
      // Фиксируем время сохранения
      preferencesSavedAt.value = new Date().toISOString()
      return true
    } catch (err) {
      console.error('Ошибка сохранений предпочтений', err)
      return false
    }
  }

  // ---- РЕЗУЛЬТАТ РАСПРЕДЕЛЕНИЯ ----
  // const otherStudentsPreferences = ref([
  //   {studentId: 'student_2', preferences: [2, 1]},
  //   {studentId: 'student_3', preferences: [1, 2]},
  // ])
  // const distributionRun = ref(false)
  // const assignmentResult = computed(() => {
  //   if(preferences.value.length === 0){ return null }

  //   // 1. Собираем предпочтения всех студентов
  //   const allStudents = [
  //     {studentId: 'current_user', preferences: preferences.value},
  //     ...otherStudentsPreferences.value
  //   ]
  //    // 2. Создаем карту вместимости тем (сколько всего мест)
  //   const topicSlots = {}
  //   allTopics.value.forEach(t => {
  //     topicSlots[t.id] = t.slots
  //   })
  //   // 3. Результаты
  //   const result = {}

  //   // 4. Имитируем алгоритм: идем по приоритетам (от 1-го к последнему)
  //   // Максимальная длина списка предпочтений у любого студента
  //   const maxPrefLength = Math.max(...allStudents.map(s => s.preferences.length))

  //   for (let priorityIndex = 0; priorityIndex < maxPrefLength; priorityIndex++){
  //     // На каждом шаге смотрим всех студентов, у кого есть тема с таким приоритетом
  //     for (const student of allStudents){
  //       const topicId = student.preferences[priorityIndex]
  //       // У студента закончились предпочтения
  //       if (topicId === undefined) continue
  //       // Пропускаем, если студент уже получил тему на предыдущих шагах
  //       if (result[student.studentId]) continue

  //       // Проверяем, есть ли свободные места на эту тему
  //       const topic = allTopics.value.find(t => t.id === topicId)
  //       if (!topic) continue
  //       // Сколько мест уже занято на эту тему
  //       const taken = Object.values(result).filter((r) => r.topicId === topicId).length
  //       if (taken < (topicSlots[topicId] ?? topic.slots)) {
  //         result[student.studentId] = {
  //           topicId,
  //           priorityIndex: priorityIndex + 1,
  //           topicTitle: topic.title,
  //           supervisor: topic.supervisor,
  //         }
  //       }
  //     }
  //   }
  //   // 5. Результат текущего пользователя
  //   const myResult = result['current_user']
  //   if (!myResult){
  //     return{
  //       status: 'unassigned',
  //       message: 'К сожалению, все выбранные вами темы уже заняты студентами с более высоким приоритетом.'
  //     }
  //   }

  //   // 6. Объяснение
  //   const items = []
  //   for (let i = 0; i < myResult.priorityIndex - 1; i++) {
  //     const loserTopicId = preferences.value[i]
  //     const loserTopic = allTopics.value.find((t) => t.id === loserTopicId)
  //     if (!loserTopic) continue

  //     const winners = Object.entries(result)
  //       .filter(([sid, r]) => sid !== 'current_user' && r.topicId === loserTopicId)
  //       .map(([sid]) => sid)

  //     items.push({
  //       topicTitle: loserTopic.title,
  //       reason: winners.length
  //         ? 'Квота занята теми, кого предпочел преподаватель.'
  //         : 'Квота занята студентами с более высоким приоритетом.',
  //     })
  //   }

  //   return {
  //     status: 'assigned',
  //     topicId: myResult.topicId,
  //     topicTitle: myResult.topicTitle,
  //     supervisor: myResult.supervisor,
  //     explanation: {
  //       title: 'Почему не достались другие темы',
  //       items,
  //       hasHigher: items.length > 0,
  //     }
  //   }
  // })
  const assignmentResult = ref(null)
  const resultError = ref(null)
  // Состояние экрана результата: idle | loading | pending | no-round |
  // no-participation | ready | error
  const resultState = ref('idle')

  // Функция для "проведения" распределения (вызывается по кнопке)
  // async function runDistribution(){
  //   // Сейчас мы просто даем сигнал, что распределение "проведено"
  //   //distributionRun.value = true
  //   try{
  //     // Отправляем запрос на бэкенд, чтобы он провел распределение
  //     const { data } = await service.post('/distribution/run')
  //     assignmentResult.value = data
  //     distributionRun.value = true
  //   } catch (err){
  //     console.error(err)
  //   }
  // }
  async function fetchResult() {
    resultState.value = 'loading'
    resultError.value = null
    assignmentResult.value = null
    try {
      // Первый запрос после дедлайна запускает расчёт распределения на бэкенде,
      // поэтому таймаут выше общего для остальных запросов.
      const { data } = await service.get('/me/result', { timeout: 120000 })
      assignmentResult.value = data
      resultState.value = 'ready'
    } catch (err) {
      const status = err.response?.status
      // Код ошибки приходит из бэкенда, текст сообщения для логики не используется.
      const detail = err.response?.data?.detail
      const code = detail && typeof detail === 'object' ? detail.code : null
      if (status === 409) {
        // Дедлайн ещё не наступил: распределение не запущено
        resultState.value = 'pending'
      } else if (status === 404 && code === 'no_participation') {
        resultState.value = 'no-participation'
      } else if (status === 404 && code === 'no_round') {
        resultState.value = 'no-round'
      } else {
        resultState.value = 'error'
        resultError.value = 'Не удалось загрузить результат'
        console.error(err)
      }
    }
  }

  return {
    // role
    role,
    setRole,
    hasRole,

    // teacher
    publishedTopics,
    draft,
    draftErrors,
    isDraftValid,
    //publishDate,
    justPublished,
    publishError,
    publishDraft,
    topicsLoading,
    topicsError,
    fetchPublishedTopics,

    // student
    allTopics,
    allTopicsLoading,
    allTopicsError,
    preferences,
    togglePreference,
    //movePreference,
    isSelected,
    //takenBy,
    fetchAllTopics,
    freeSlots,
    preferencesSavedUntil,
    preferencesSavedAt,
    savePreferences,

    // results
    assignmentResult,
    //runDistribution,
    fetchResult,
    resultState,
    resultError,
    //otherStudentsPreferences,
    roundInfo,
    fetchRoundInfo,
  }
})
