import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  createTopicPayload,
  parseCandidateNames,
  publishTopic,
  topicPublishErrorMessage,
  validateCandidateNames,
} from '../src/ax/topics.js'

const draft = {
  title: '  Анализ данных  ',
  slots: 2,
  candidateNames: '',
}

test('createTopicPayload sends only API fields and null for empty candidate names', () => {
  assert.deepEqual(createTopicPayload(draft), {
    title: 'Анализ данных',
    slots: 2,
    candidate_names: null,
  })
})

test('createTopicPayload parses full names separated by commas or newlines', () => {
  const firstCandidate = 'Иванов Иван Иванович'
  const secondCandidate = 'Петрова Анна Сергеевна'
  assert.deepEqual(
    createTopicPayload({
      ...draft,
      candidateNames: ` ${firstCandidate}, \n ${secondCandidate} `,
    }),
    {
      title: 'Анализ данных',
      slots: 2,
      candidate_names: [firstCandidate, secondCandidate],
    }
  )
})

test('publishTopic posts the DTO and returns the server response', async () => {
  const response = {
    id: 'topic-id',
    title: 'Анализ данных',
    slots: 2,
    candidate_prefs: null,
    candidate_names: [],
  }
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
      candidate_names: null,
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
  assert.equal(topicPublishErrorMessage(error), 'Проверьте название, квоту и формат ФИО студентов.')
})

test('topicPublishErrorMessage handles auth, permission, network, and server failures safely', () => {
  assert.match(topicPublishErrorMessage({ response: { status: 401 } }), /Сессия истекла/)
  assert.match(topicPublishErrorMessage({ response: { status: 403 } }), /нет прав/)
  assert.match(topicPublishErrorMessage(new Error('offline')), /связаться с сервером/)
  assert.match(topicPublishErrorMessage({ response: { status: 500 } }), /Попробуйте позже/)
})

test('parseCandidateNames normalizes spaces and ignores empty entries', () => {
  assert.deepEqual(parseCandidateNames('  Иванов   Иван , \n\n Петрова Анна  '), [
    'Иванов Иван',
    'Петрова Анна',
  ])
})

test('validateCandidateNames rejects duplicates ignoring case and whitespace', () => {
  assert.equal(validateCandidateNames(''), '')
  assert.match(validateCandidateNames('Иванов Иван, иванов   иван'), /Не повторяйте ФИО/)
})

test('topicPublishErrorMessage explains missing and ambiguous candidate names', () => {
  assert.match(
    topicPublishErrorMessage({
      response: { status: 422, data: { detail: { code: 'candidate_not_found' } } },
    }),
    /Не удалось найти студента/
  )
  assert.match(
    topicPublishErrorMessage({
      response: { status: 422, data: { detail: { code: 'candidate_ambiguous' } } },
    }),
    /несколько студентов/
  )
})
