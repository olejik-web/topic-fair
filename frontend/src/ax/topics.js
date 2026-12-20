export function createTopicPayload(draft) {
  const candidatePrefs = String(draft.candidatePrefs ?? '')
    .split(/[,\r\n]/)
    .map((candidate) => candidate.trim())
    .filter(Boolean)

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
