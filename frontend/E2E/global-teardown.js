import { request } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

const API = process.env.E2E_API_URL || 'http://localhost:8000'
const STATE_FILE = path.resolve('test-results', 'e2e-state.json')

export default async function globalTeardown() {
  if (!fs.existsSync(STATE_FILE)) return
  const state = JSON.parse(fs.readFileSync(STATE_FILE, 'utf-8'))
  const ctx = await request.newContext()
  try {
    if (state.roundId && state.adminToken) {
      await ctx.patch(`${API}/api/admin/rounds/${state.roundId}`, {
        headers: { Authorization: `Bearer ${state.adminToken}` },
        data: { deadline: new Date(Date.now() + 24 * 3600 * 1000).toISOString() },
      })
    }
  } finally {
    await ctx.dispose()
    fs.rmSync(STATE_FILE, { force: true })
  }
}