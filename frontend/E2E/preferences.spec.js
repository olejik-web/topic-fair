import { test, expect } from './fixtures.js'

test('студент выбирает темы и сохраняет предпочтения', async ({ studentPage: page}) => {
    await expect(page.getByText(/student/i)).toBeVisible()
    await page.getByText('E2E тема 1').click()
    await page.getByText('E2E тема 2').click()
    await page.click('text=Сохранить')
    await expect(page.getByText('Изменение записано в журнал')).toBeVisible()
})