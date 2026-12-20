import { request } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

const API = process.env.E2E_API_URL || 'http://localhost:8000'
const STATE_FILE = path.resolve('test-results', 'e2e-state.json')

async function loginAs(ctx, email, password) {
  if (!email || !password) {
    throw new Error('Задайте E2E_ADMIN_EMAIL/E2E_ADMIN_PASSWORD и т.д. в окружении (например, в .env.e2e)')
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
  const ctx = await request.newContext()

  const adminToken = await loginAs(
    ctx,
    process.env.E2E_ADMIN_EMAIL,
    process.env.E2E_ADMIN_PASSWORD,
  )

  const futureDeadline = new Date(Date.now() + 7 * 24 * 3600 * 1000).toISOString()

  const activeRes = await ctx.get(`${API}/api/round`, {
    headers: { Authorization: `Bearer ${adminToken}` },
  })

  let round
  if (activeRes.ok()) {
    round = await activeRes.json()
    const patchRes = await ctx.patch(`${API}/api/admin/rounds/${round.id}`, {
      headers: { Authorization: `Bearer ${adminToken}` },
      data: { deadline: futureDeadline },
    })
    if (patchRes.ok()) {
      round = await patchRes.json()
    } else if (patchRes.status() === 409) {
      // Раунд от прошлого прогона уже распределён и не переоткрывается — создаём новый
      round = await createRound(ctx, adminToken, futureDeadline)
    } else {
      throw new Error(`update round failed: ${patchRes.status()} ${await patchRes.text()}`)
    }
  } else if (activeRes.status() === 404) {
    round = await createRound(ctx, adminToken, futureDeadline)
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
