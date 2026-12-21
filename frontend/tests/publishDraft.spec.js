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

const VALID_UUID_1 = '11111111-1111-1111-1111-111111111111'
const VALID_UUID_2 = '22222222-2222-2222-2222-222222222222'

describe('publishDraft', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
    localStorage.clear()
  })

  it('отправляет только title, slots, candidate_prefs - пустые предпочтения -> null', async () => {
    const store = useAppStore()
    store.draft.title = 'Анализ данных'
    store.draft.slots = 2
    store.draft.candidatePrefs = ''

    service.post.mockResolvedValueOnce({
      data: { id: 'topic-1', title: 'Анализ данных', slots: 2, candidate_prefs: null },
    })

    const ok = await store.publishDraft()

    expect(ok).toBe(true)
    expect(service.post).toHaveBeenCalledTimes(1)
    const [url, payload] = service.post.mock.calls[0]
    expect(url).toBe('/topics')
    expect(Object.keys(payload).sort()).toEqual(['candidate_prefs', 'slots', 'title'])
    expect(payload).toEqual({
      title: 'Анализ данных',
      slots: 2,
      candidate_prefs: null,
    })
    expect(store.justPublished).toEqual({
      id: 'topic-1',
      title: 'Анализ данных',
      slots: 2,
      candidate_prefs: null,
    })
    expect(store.draft.title).toBe('')
    expect(store.draft.slots).toBe(3)
    expect(store.draft.candidatePrefs).toBe('')
  })

  it('валидный список UUID → массив строк, пробелы и пустые элементы игнорируются', async () => {
    const store = useAppStore()
    store.draft.title = 'Тема'
    store.draft.slots = 1
    store.draft.candidatePrefs = `  ${VALID_UUID_1} ,  ${VALID_UUID_2} , , `

    service.post.mockResolvedValueOnce({
      data: {
        id: 'topic-2',
        title: 'Тема',
        slots: 1,
        candidate_prefs: [VALID_UUID_1, VALID_UUID_2],
      },
    })

    const ok = await store.publishDraft()
    expect(ok).toBe(true)

    const [, payload] = service.post.mock.calls[0]
    expect(payload.candidate_prefs).toEqual([VALID_UUID_1, VALID_UUID_2])
  })

  it('дубли UUID → ошибка, запрос не отправляется, draft не сбрасывается', async () => {
    const store = useAppStore()
    store.draft.title = 'Тема'
    store.draft.slots = 1
    store.draft.candidatePrefs = `${VALID_UUID_1}, ${VALID_UUID_1}`

    const ok = await store.publishDraft()

    expect(ok).toBe(false)
    expect(service.post).not.toHaveBeenCalled()
    expect(store.publishError).toMatch(/повтор/i)
    expect(store.draft.title).toBe('Тема')
    expect(store.draft.candidatePrefs).toBe(`${VALID_UUID_1}, ${VALID_UUID_1}`)
  })

  it('некорректный UUID → ошибка до отправки', async () => {
    const store = useAppStore()
    store.draft.title = 'Тема'
    store.draft.slots = 1
    store.draft.candidatePrefs = 'не-uuid'

    const ok = await store.publishDraft()

    expect(ok).toBe(false)
    expect(service.post).not.toHaveBeenCalled()
    expect(store.publishError).toMatch(/UUID/i)
  })

  it('422 от backend → publishError заполнен, форма не сброшена', async () => {
    const store = useAppStore()
    store.draft.title = 'Тема'
    store.draft.slots = 1
    store.draft.candidatePrefs = ''

    service.post.mockRejectedValueOnce({ response: { status: 422 } })

    const ok = await store.publishDraft()

    expect(ok).toBe(false)
    expect(store.publishError).toBe('Проверьте введённые данные: название, квоту и список UUID.')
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
    expect(store.publishError).toBe('Не удалось опубликовать тему. Попробуйте ещё раз.')
    expect(store.draft.title).toBe('Тема')
  })

  it('сетевая ошибка (нет response) → общее сообщение, форма не сброшена', async () => {
    const store = useAppStore()
    store.draft.title = 'Тема'
    store.draft.slots = 1
    store.draft.candidatePrefs = ''

    service.post.mockRejectedValueOnce(new Error('Network Error'))

    const ok = await store.publishDraft()

    expect(ok).toBe(false)
    expect(store.publishError).toBe('Не удалось опубликовать тему. Попробуйте ещё раз.')
  })
})
