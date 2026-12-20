import { test as base, expect } from '@playwright/test'

const TEACHER_EMAIL = process.env.E2E_TEACHER_EMAIL
const TEACHER_PASSWORD = process.env.E2E_TEACHER_PASSWORD
const STUDENT_EMAIL = process.env.E2E_STUDENT_EMAIL
const STUDENT_PASSWORD = process.env.E2E_STUDENT_PASSWORD

function requireCreds(email, password, name) {
  if (!email || !password) {
    throw new Error(
      `Задайте E2E_${name}_EMAIL и E2E_${name}_PASSWORD в окружении (например, в .env.e2e)`
    )
  }
}

export const test = base.extend({
  teacherPage: async ({ page }, use) => {
    requireCreds(TEACHER_EMAIL, TEACHER_PASSWORD, 'TEACHER')
    await page.goto('/login')
    await page.fill('input[type="email"]', TEACHER_EMAIL)
    await page.fill('input[type="password"]', TEACHER_PASSWORD)
    await page.click('button[type="submit"]')
    await expect(page).toHaveURL(/\/dashboard/)
    await use(page)
  },
  studentPage: async ({ page }, use) => {
    requireCreds(STUDENT_EMAIL, STUDENT_PASSWORD, 'STUDENT')
    await page.goto('/login')
    await page.fill('input[type="email"]', STUDENT_EMAIL)
    await page.fill('input[type="password"]', STUDENT_PASSWORD)
    await page.click('button[type="submit"]')
    await expect(page).toHaveURL(/\/preferences/)
    await use(page)
  },
})
export { expect }
