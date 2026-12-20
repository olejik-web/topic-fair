import { request } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

const API = process.env.E2E_API_URL || 'http://localhost:8000'
const STATE_FILE = path.resolve('test-results', 'e2e-state.json')

export default async function globalSetup() {
  const ctx = await request.newContext()

  // 1. Логин админа
  const adminEmail = process.env.E2E_ADMIN_EMAIL || 'admin@example.com'
  const adminPassword = process.env.E2E_ADMIN_PASSWORD || 'admin123'
  const loginRes = await ctx.post(`${API}/api/auth/login`, {
    data: { email: adminEmail, password: adminPassword },
  })
  if (!loginRes.ok()) {
    throw new Error(`admin login failed: ${loginRes.status()} ${await loginRes.text()}`)
  }
  const { token: adminToken } = await loginRes.json()

  const futureDeadline = new Date(Date.now() + 7 * 24 * 3600 * 1000).toISOString()

  // 2. Проверяем, есть ли активный раунд
  const activeRes = await ctx.get(`${API}/api/round`, {
    headers: { Authorization: `Bearer ${adminToken}` },
  })

  let round
  if (activeRes.ok()) {
    // Активный раунд есть — обновляем дедлайн на будущее (переоткрываем)
    round = await activeRes.json()
    const patchRes = await ctx.patch(`${API}/api/admin/rounds/${round.id}`, {
      headers: { Authorization: `Bearer ${adminToken}` },
      data: { deadline: futureDeadline },
    })
    if (!patchRes.ok()) {
      throw new Error(`update round failed: ${patchRes.status()} ${await patchRes.text()}`)
    }
    round = await patchRes.json()
  } else if (activeRes.status() === 404) {
    // Активного нет — создаём
    const roundRes = await ctx.post(`${API}/api/admin/rounds`, {
      headers: { Authorization: `Bearer ${adminToken}` },
      data: { deadline: futureDeadline },
    })
    if (!roundRes.ok()) {
      throw new Error(`create round failed: ${roundRes.status()} ${await roundRes.text()}`)
    }
    round = await roundRes.json()
  } else {
    throw new Error(`get round failed: ${activeRes.status()} ${await activeRes.text()}`)
  }

  fs.mkdirSync(path.dirname(STATE_FILE), { recursive: true })
  fs.writeFileSync(
    STATE_FILE,
    JSON.stringify({ roundId: round.id, adminToken }, null, 2),
  )

  await ctx.dispose()
}