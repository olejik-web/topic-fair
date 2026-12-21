import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import service from '../ax/query'
import { publishTopic, topicPublishErrorMessage, validateCandidateNames } from '../ax/topics'

export const useAppStore = defineStore('app', () => {
  // ---- РОЛЬ ----
  const role = ref(localStorage.getItem('userRole') || '')
  function setRole(r) {
    role.value = r
  }
  function hasRole(...allowed) {
    return allowed.includes(role.value)
  }

  function normalizeTopic(t) {
    if (!t) return t
    return {
      ...t,
      candidateNames: t.candidate_names ?? t.candidateNames ?? [],
    }
  }

  // ---- ПРЕПОДАВАТЕЛЬ ----
  const publishedTopics = ref([])

  // Состояние загрузки
  const topicsLoading = ref(false)
  const topicsError = ref(null)

  async function fetchPublishedTopics() {
    topicsLoading.value = true
    topicsError.value = null
    try {
      const { data } = await service.get('/topics') // Возможный эндпоинт
      publishedTopics.value = data.map(normalizeTopic)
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
      slots: 3,
      // deadline: '2026-12-25',
      candidateNames: '',
    }
  }
  const draft = ref(emptyDraft())

  // Валидация формы
  const draftErrors = computed(() => {
    const e = {}
    if (!draft.value.title.trim()) e.title = 'Укажите название темы'
    if (!draft.value.slots || draft.value.slots < 1) e.slots = 'Минимум 1 место'
    const candidateError = validateCandidateNames(draft.value.candidateNames)
    if (candidateError) e.candidateNames = candidateError
    return e
  })

  const isDraftValid = computed(() => Object.keys(draftErrors.value).length === 0)

  const justPublished = ref(null) // последняя опубликованная тема — для экрана подтверждения
  const publishError = ref(null)

  // Публикация
  async function publishDraft() {
    publishError.value = null
    if (!isDraftValid.value) return false

    try {
      const data = await publishTopic(service, draft.value)
      const normalized = normalizeTopic(data)
      publishedTopics.value.push(normalized)
      justPublished.value = normalized
      draft.value = emptyDraft()
      return true
    } catch (err) {
      publishError.value = topicPublishErrorMessage(err)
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

  const preferences = ref([])
  function freeSlots(topic) {
    return Math.max(0, topic.slots - (topic.taken || 0))
  }

  async function savePreferences() {
    try {
      await service.post('/me/preferences', { preferences: preferences.value })
      return true
    } catch (err) {
      console.error('Ошибка сохранений предпочтений', err)
      return false
    }
  }

  // ---- РЕЗУЛЬТАТ РАСПРЕДЕЛЕНИЯ ----
  const assignmentResult = ref(null)
  const resultError = ref(null)
  const resultState = ref('idle')

  async function fetchResult() {
    resultState.value = 'loading'
    resultError.value = null
    assignmentResult.value = null
    try {
      const { data } = await service.get('/me/result', { timeout: 120000 })
      assignmentResult.value = data
      resultState.value = 'ready'
    } catch (err) {
      const status = err.response?.status
      // Код ошибки приходит из бэкенда, текст сообщения для логики не используется.
      const detail = err.response?.data?.detail
      const code = detail && typeof detail === 'object' ? detail.code : null
      if (status === 409) {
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
    role,
    setRole,
    hasRole,

    publishedTopics,
    draft,
    draftErrors,
    isDraftValid,
    justPublished,
    publishError,
    publishDraft,
    topicsLoading,
    topicsError,
    fetchPublishedTopics,

    allTopics,
    allTopicsLoading,
    allTopicsError,
    preferences,
    fetchAllTopics,
    freeSlots,
    savePreferences,

    assignmentResult,
    fetchResult,
    resultState,
    resultError,
    roundInfo,
    fetchRoundInfo,
  }
})
