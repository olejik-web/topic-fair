import { test as base, expect } from '@playwright/test'

const TEACHER_EMAIL = process.env.E2E_TEACHER_EMAIL || 'teacher@example.com'
const TEACHER_PASSWORD = process.env.E2E_TEACHER_PASSWORD || 'teacher123'
const STUDENT_EMAIL = process.env.E2E_STUDENT_EMAIL || 'student@example.com'
const STUDENT_PASSWORD = process.env.E2E_STUDENT_PASSWORD || 'student123'

export const test = base.extend({
  teacherPage: async ({ page }, use) => {
    await page.goto('/login')
    await page.fill('input[type="email"]', TEACHER_EMAIL)
    await page.fill('input[type="password"]', TEACHER_PASSWORD)
    await page.check('input[value="teacher"]')
    await page.click('button[type="submit"]')
    await expect(page).toHaveURL(/\/dashboard/)
    await use(page)
  },
  studentPage: async ({ page }, use) => {
    await page.goto('/login')
    await page.fill('input[type="email"]', STUDENT_EMAIL)
    await page.fill('input[type="password"]', STUDENT_PASSWORD)
    await page.check('input[value="student"]')
    await page.click('button[type="submit"]')
    await expect(page).toHaveURL(/\/preferences/)
    await use(page)
  },
})
export { expect }