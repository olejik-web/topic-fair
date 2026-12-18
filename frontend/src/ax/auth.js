import service from './query'

// Вход по email и паролю. Возвращает { token, user: { id, email, name, role } }
export async function login(email, password) {
  const { data } = await service.post('/auth/login', { email, password })
  return data
}

// Текущий пользователь по сохранённому токену
export async function fetchCurrentUser() {
  const { data } = await service.get('/auth/me')
  return data
}
