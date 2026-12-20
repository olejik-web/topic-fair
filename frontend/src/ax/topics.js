const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i

export function parseCandidatePrefs(value) {
  return String(value ?? '')
    .split(/[,;\r\n]/)
    .map((candidate) => candidate.trim())
    .filter(Boolean)
}

export function validateCandidatePrefs(value) {
  const candidates = parseCandidatePrefs(value)

  if (candidates.some((candidate) => !UUID_PATTERN.test(candidate))) {
    return 'Укажите корректные UUID студентов через запятую или с новой строки.'
  }

  if (new Set(candidates.map((candidate) => candidate.toLowerCase())).size !== candidates.length) {
    return 'Не повторяйте UUID студентов.'
  }

  return ''
}

export function createTopicPayload(draft) {
  const candidatePrefs = parseCandidatePrefs(draft.candidatePrefs)

  return {
    title: draft.title.trim(),
    slots: Number(draft.slots),
    candidate_prefs: candidatePrefs.length ? candidatePrefs : null,
  }
}

export async function publishTopic(service, draft) {
  const { data } = await service.post('/topics', createTopicPayload(draft))
  return data
}

export function topicPublishErrorMessage(error) {
  const status = error?.response?.status
  if (status === 422) return 'Проверьте название, квоту и формат ID кандидатов.'
  if (status === 401) return 'Сессия истекла. Войдите в систему заново.'
  if (status === 403) return 'У вашей роли нет прав на публикацию темы.'
  if (!error?.response)
    return 'Не удалось связаться с сервером. Проверьте соединение и повторите попытку.'
  return 'Не удалось опубликовать тему. Попробуйте позже.'
}
