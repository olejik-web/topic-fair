import fs from 'node:fs'
import path from 'node:path'

const STATE_FILE = path.resolve('test-results', 'e2e-state.json')

export default async function globalTeardown() {
  // Раунд после прогона может быть уже распределён (дедлайн в прошлом из 03-result.spec.js)
  // — переоткрывать его не пытаемся: setup при следующем запуске сам обработает 409
  // и создаст новый раунд. Здесь только убираем файл состояния.
  fs.rmSync(STATE_FILE, { force: true })
}
