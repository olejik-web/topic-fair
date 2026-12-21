import { request } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

const API = process.env.E2E_API_URL
const STATE_FILE = path.resolve('test-results', 'e2e-state.json')

function assertSafeEnvironment() {
  if (!API) {
    throw new Error('Для E2E задайте E2E_API_URL в .env.e2e.')
  }
  if (process.env.E2E_DATABASE_ISOLATED !== 'true') {
    throw new Error(
      'E2E остановлен: задайте E2E_DATABASE_ISOLATED=true только для отдельной одноразовой базы.'
    )
  }
  if (process.env.GITHUB_ACTIONS !== 'true') {
    const url = new URL(API)
    if (!['localhost', '127.0.0.1'].includes(url.hostname) || url.port !== '8001') {
      throw new Error('Локальный E2E разрешён только для отдельного backend на localhost:8001.')
    }
  }
  for (const role of ['ADMIN', 'TEACHER', 'STUDENT']) {
    if (!process.env[`E2E_${role}_EMAIL`] || !process.env[`E2E_${role}_PASSWORD`]) {
      throw new Error(`Задайте E2E_${role}_EMAIL и E2E_${role}_PASSWORD в .env.e2e.`)
    }
  }
}

async function loginAs(ctx, email, password) {
  if (!email || !password) {
    throw new Error(
      'Задайте E2E_ADMIN_EMAIL/E2E_ADMIN_PASSWORD и т.д. в окружении (например, в .env.e2e)'
    )
  }
  const res = await ctx.post(`${API}/api/auth/login`, {
    data: { email, password },
  })
  if (!res.ok()) {
    throw new Error(`login failed: ${res.status()} ${await res.text()}`)
  }
  const { token } = await res.json()
  return token
}

async function createRound(ctx, adminToken, deadline) {
  const res = await ctx.post(`${API}/api/admin/rounds`, {
    headers: { Authorization: `Bearer ${adminToken}` },
    data: { deadline },
  })
  if (!res.ok()) {
    throw new Error(`create round failed: ${res.status()} ${await res.text()}`)
  }
  return res.json()
}

export default async function globalSetup() {
  assertSafeEnvironment()
  const ctx = await request.newContext()

  const adminToken = await loginAs(ctx, process.env.E2E_ADMIN_EMAIL, process.env.E2E_ADMIN_PASSWORD)

  const futureDeadline = new Date(Date.now() + 7 * 24 * 3600 * 1000).toISOString()

  const activeRes = await ctx.get(`${API}/api/round`, {
    headers: { Authorization: `Bearer ${adminToken}` },
  })

  let round
  if (activeRes.ok()) {
    throw new Error(
      'E2E остановлен: в отдельной тестовой базе уже есть активный раунд. ' +
        'Дедлайн не менялся. Сбросьте только E2E-базу и повторите запуск.'
    )
  } else if (activeRes.status() === 404) {
    round = await createRound(ctx, adminToken, futureDeadline)
  } else {
    throw new Error(`get round failed: ${activeRes.status()} ${await activeRes.text()}`)
  }

  fs.mkdirSync(path.dirname(STATE_FILE), { recursive: true })
  fs.writeFileSync(STATE_FILE, JSON.stringify({ roundId: round.id, adminToken }, null, 2))

  await ctx.dispose()
}
