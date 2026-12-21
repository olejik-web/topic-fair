import { describe, it, expect, vi, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'

vi.mock('../src/ax/query', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}))

import service from '../src/ax/query'
import { useAppStore } from '../src/stores/app'

describe('publishDraft', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
    localStorage.clear()
  })

  it('отправляет только title, slots, candidate_names - пустые предпочтения -> null', async () => {
    const store = useAppStore()
    store.draft.title = 'Анализ данных'
    store.draft.slots = 2
    store.draft.candidatePrefs = ''

    service.post.mockResolvedValueOnce({
      data: { id: 'topic-1', title: 'Анализ данных', slots: 2, candidate_names: [] },
    })

    const ok = await store.publishDraft()

    expect(ok).toBe(true)
    expect(service.post).toHaveBeenCalledTimes(1)
    const [url, payload] = service.post.mock.calls[0]
    expect(url).toBe('/topics')
    expect(payload).toEqual({
      title: 'Анализ данных',
      slots: 2,
      candidate_names: null,
    })
    expect(store.draft.title).toBe('')
    expect(store.draft.slots).toBe(3)
    expect(store.draft.candidateNames).toBe('')
  })

  it('валидный список ФИО → массив строк, пробелы нормализуются', async () => {
    const store = useAppStore()
    store.draft.title = 'Тема'
    store.draft.slots = 1
    store.draft.candidateNames = '  Иванов   Иван ,  Петрова Анна , '

    service.post.mockResolvedValueOnce({
      data: {
        id: 'topic-2',
        title: 'Тема',
        slots: 1,
        candidate_names: ['Иванов Иван', 'Петрова Анна'],
      },
    })

    const ok = await store.publishDraft()
    expect(ok).toBe(true)

    const [, payload] = service.post.mock.calls[0]
    expect(payload.candidate_names).toEqual(['Иванов Иван', 'Петрова Анна'])
  })

  it('дубли ФИО (без учёта регистра) → ошибка, запрос не отправляется', async () => {
    const store = useAppStore()
    store.draft.title = 'Тема'
    store.draft.slots = 1
    store.draft.candidateNames = 'Иванов Иван, иванов иван'

    const ok = await store.publishDraft()

    expect(ok).toBe(false)
    expect(service.post).not.toHaveBeenCalled()
    expect(store.publishError).toBeNull()
    expect(store.draftErrors.candidateNames).toMatch(/Не повторяйте/i)
    expect(store.draft.title).toBe('Тема')
  })

  it('422 от backend → publishError заполнен, форма не сброшена', async () => {
    const store = useAppStore()
    store.draft.title = 'Тема'
    store.draft.slots = 1
    store.draft.candidatePrefs = ''

    service.post.mockRejectedValueOnce({ response: { status: 422 } })

    const ok = await store.publishDraft()

    expect(ok).toBe(false)
    expect(store.publishError).toBe('Проверьте название, квоту и формат ФИО студентов.')
    expect(store.draft.title).toBe('Тема')
    expect(store.justPublished).toBeNull()
  })

  it('500 от backend → общее сообщение об ошибке, форма не сброшена', async () => {
    const store = useAppStore()
    store.draft.title = 'Тема'
    store.draft.slots = 1
    store.draft.candidatePrefs = ''

    service.post.mockRejectedValueOnce({ response: { status: 500 } })

    const ok = await store.publishDraft()

    expect(ok).toBe(false)
    expect(store.publishError).toBe('Не удалось опубликовать тему. Попробуйте позже.')
    expect(store.draft.title).toBe('Тема')
  })

  it('сетевая ошибка (нет response) → общее сообщение, форма не сброшена', async () => {
    const store = useAppStore()
    store.draft.title = 'Тема'
    store.draft.slots = 1
    store.draft.candidateNames = ''

    service.post.mockRejectedValueOnce(new Error('Network Error'))

    const ok = await store.publishDraft()

    expect(ok).toBe(false)
    expect(store.publishError).toBe(
      'Не удалось связаться с сервером. Проверьте соединение и повторите попытку.'
    )
  })
})
