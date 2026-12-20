export function parseCandidateNames(value) {
  return String(value ?? '')
    .split(/[,\r\n]/)
    .map((name) => name.trim().replace(/\s+/g, ' '))
    .filter(Boolean)
}

export function validateCandidateNames(value) {
  const names = parseCandidateNames(value)
  const normalized = names.map((name) => name.toLocaleLowerCase('ru-RU'))
  if (new Set(normalized).size !== normalized.length) {
    return 'Не повторяйте ФИО студентов.'
  }
  return ''
}

export function createTopicPayload(draft) {
  const candidateNames = parseCandidateNames(draft.candidateNames)
  return {
    title: draft.title.trim(),
    slots: Number(draft.slots),
    candidate_names: candidateNames.length ? candidateNames : null,
  }
}

export async function publishTopic(service, draft) {
  const { data } = await service.post('/topics', createTopicPayload(draft))
  return data
}

export function topicPublishErrorMessage(error) {
  const status = error?.response?.status
  const detail = error?.response?.data?.detail
  const code = detail && typeof detail === 'object' ? detail.code : null
  if (code === 'candidate_not_found')
    return 'Не удалось найти студента по одному из ФИО. Проверьте написание.'
  if (code === 'candidate_ambiguous') {
    return 'По одному из ФИО найдено несколько студентов. Уточните полные ФИО.'
  }
  if (status === 422) return 'Проверьте название, квоту и формат ФИО студентов.'
  if (status === 401) return 'Сессия истекла. Войдите в систему заново.'
  if (status === 403) return 'У вашей роли нет прав на публикацию темы.'
  if (!error?.response)
    return 'Не удалось связаться с сервером. Проверьте соединение и повторите попытку.'
  return 'Не удалось опубликовать тему. Попробуйте позже.'
}
