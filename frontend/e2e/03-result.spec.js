import { test, expect, request } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

const API = process.env.E2E_API_URL
const STATE_FILE = path.resolve('test-results', 'e2e-state.json')

test('после закрытия раунда студент видит результат с объяснением', async ({ page }) => {
  const state = JSON.parse(fs.readFileSync(STATE_FILE, 'utf-8'))

  const ctx = await request.newContext()
  const patchRes = await ctx.patch(`${API}/api/admin/rounds/${state.roundId}`, {
    headers: { Authorization: `Bearer ${state.adminToken}` },
    data: { deadline: new Date(Date.now() - 24 * 3600 * 1000).toISOString() },
  })
  expect(patchRes.status()).toBe(200)
  await ctx.dispose()

  await page.goto('/login')
  await page.fill('input[type="email"]', process.env.E2E_STUDENT_EMAIL)
  await page.fill('input[type="password"]', process.env.E2E_STUDENT_PASSWORD)
  await page.check('input[value="student"]')
  await page.click('button[type="submit"]')
  await expect(page).toHaveURL(/\/preferences/)
  await page.goto('/results')

  await expect(page.getByText(/Вам назначена тема|Тема не назначена/)).toBeVisible({
    timeout: 60_000,
  })
  await expect(
    page.getByText(/Почему не достались|Объяснений нет|Подробные объяснения/)
  ).toBeVisible()
  await expect(
    page.getByText(/Отсутствие нарушающей пары не исключает выгодный обмен темами/)
  ).toBeVisible()
})
