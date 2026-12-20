import { test, expect } from '@playwright/test'

test('smoke: страница логина открывается', async ({ page }) => {
  await page.goto('/login')
  await expect(page.getByRole('heading', { name: 'Логин' })).toBeVisible()
})
