import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  createTopicPayload,
  publishTopic,
  topicPublishErrorMessage,
  validateCandidatePrefs,
} from '../src/ax/topics.js'

const draft = {
  title: '  Анализ данных  ',
  slots: 2,
  candidatePrefs: '',
}

test('createTopicPayload sends only API fields and null for empty candidates', () => {
  assert.deepEqual(createTopicPayload(draft), {
    title: 'Анализ данных',
    slots: 2,
    candidate_prefs: null,
  })
})

test('createTopicPayload parses candidate IDs separated by commas or newlines', () => {
  const firstCandidate = '11111111-1111-4111-8111-111111111111'
  const secondCandidate = '22222222-2222-4222-8222-222222222222'
  assert.deepEqual(
    createTopicPayload({
      ...draft,
      candidatePrefs: ` ${firstCandidate}, \n ${secondCandidate} `,
    }),
    {
      title: 'Анализ данных',
      slots: 2,
      candidate_prefs: [firstCandidate, secondCandidate],
    }
  )
})

test('publishTopic posts the DTO and returns the server response', async () => {
  const response = { id: 'topic-id', title: 'Анализ данных', slots: 2, candidate_prefs: null }
  let request
  const service = {
    async post(path, payload) {
      request = { path, payload }
      return { data: response }
    },
  }

  assert.equal(await publishTopic(service, draft), response)
  assert.deepEqual(request, {
    path: '/topics',
    payload: {
      title: 'Анализ данных',
      slots: 2,
      candidate_prefs: null,
    },
  })
})

test('publishTopic propagates API errors without producing a success response', async () => {
  const error = { response: { status: 422 } }
  const service = {
    async post() {
      throw error
    },
  }

  await assert.rejects(publishTopic(service, draft), (caught) => caught === error)
  assert.equal(topicPublishErrorMessage(error), 'Проверьте название, квоту и формат ID кандидатов.')
})

test('topicPublishErrorMessage handles auth, permission, network, and server failures safely', () => {
  assert.match(topicPublishErrorMessage({ response: { status: 401 } }), /Сессия истекла/)
  assert.match(topicPublishErrorMessage({ response: { status: 403 } }), /нет прав/)
  assert.match(topicPublishErrorMessage(new Error('offline')), /связаться с сервером/)
  assert.match(topicPublishErrorMessage({ response: { status: 500 } }), /Попробуйте позже/)
})

test('validateCandidatePrefs accepts empty and UUID values with whitespace', () => {
  assert.equal(validateCandidatePrefs(''), '')
  assert.equal(
    validateCandidatePrefs(
      ' 11111111-1111-4111-8111-111111111111,\n22222222-2222-4222-8222-222222222222 '
    ),
    ''
  )
})

test('validateCandidatePrefs rejects names, malformed UUIDs, and duplicates', () => {
  assert.match(validateCandidatePrefs('Иванов И.И.'), /корректные UUID/)
  assert.match(validateCandidatePrefs('not-a-uuid'), /корректные UUID/)
  assert.match(
    validateCandidatePrefs(
      '11111111-1111-4111-8111-111111111111,11111111-1111-4111-8111-111111111111'
    ),
    /Не повторяйте/
  )
})
