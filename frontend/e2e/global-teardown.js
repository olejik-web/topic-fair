import fs from 'node:fs'
import path from 'node:path'

const STATE_FILE = path.resolve('test-results', 'e2e-state.json')

export default async function globalTeardown() {
  // Тестовые данные остаются только в одноразовой E2E-базе.
  // Если прогон оборвался до закрытия раунда, globalSetup откажется его менять.
  // Сбросьте только отдельную E2E-базу перед следующим локальным запуском.
  fs.rmSync(STATE_FILE, { force: true })
}
