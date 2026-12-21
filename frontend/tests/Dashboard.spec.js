import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'

vi.mock('../src/ax/query', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}))

import service from '../src/ax/query'
import Dashboard from '../src/views/Dashboard.vue'
import { useAppStore } from '../src/stores/app'

describe('Dashboard.vue — ошибка публикации', () => {
  let pinia

  beforeEach(() => {
    pinia = createPinia()
    setActivePinia(pinia)
    vi.clearAllMocks()
    localStorage.clear()
    service.get.mockResolvedValue({ data: [] })
  })

  it('показывает publishError и не закрывает форму при 422', async () => {
    const store = useAppStore()
    store.setRole('teacher')
    store.draft.title = 'Тема'
    store.draft.slots = 1
    store.draft.candidateNames = ''
    service.post.mockRejectedValueOnce({ response: { status: 422 } })

    const wrapper = mount(Dashboard, {
      global: {
        plugins: [pinia],
        stubs: { 'router-link': true },
      },
    })

    // ждём завершения onMounted → fetchPublishedTopics
    await flushPromises()

    const addBtn = wrapper.find('button.btn.primary')
    expect(addBtn.exists()).toBe(true)
    await addBtn.trigger('click')
    expect(wrapper.find('.modal').exists()).toBe(true)

    // submit
    await wrapper.find('.modal .btn.primary').trigger('click')
    await new Promise((r) => setTimeout(r, 0))

    expect(wrapper.find('.modal').exists()).toBe(true)
    expect(wrapper.text()).toContain('Проверьте название, квоту и формат ФИО студентов.')
  })
})
