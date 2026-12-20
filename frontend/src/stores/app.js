import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import service from '../ax/query'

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
      candidatePrefs: t.candidate_prefs ?? t.candidatePrefs ?? null,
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
      candidatePrefs: '',
    }
  }
  const draft = ref(emptyDraft())

  // Валидация формы
  const draftErrors = computed(() => {
    const e = {}
    if (!draft.value.title.trim()) e.title = 'Укажите название темы'
    if (!draft.value.slots || draft.value.slots < 1) e.slots = 'Минимум 1 место'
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
      candidate_prefs: parsed.value,
    }

    try {
      const { data } = await service.post('/topics', payload)
      publishedTopics.value.push(data)
      justPublished.value = data
      draft.value = emptyDraft()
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

  function togglePreference(id) {
    const topic = allTopics.value.find((t) => t.id === id)
    if (!topic) return
    // если мест нет — не добавляем
    if (freeSlots(topic) <= 0 && !preferences.value.includes(id)) return
    const i = preferences.value.indexOf(id)
    if (i === -1) preferences.value.push(id)
    else preferences.value.splice(i, 1)
  }

  function isSelected(id) {
    return preferences.value.includes(id)
  }

  // Сохранение предпочтений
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
