import { test, expect } from './fixtures.js'

test('преподаватель публикует тему: пустые и заполненные предпочтения', async ({
  teacherPage: page,
}) => {
  await expect(page.getByText(/Преподаватель/i)).toBeVisible()

  await page.click('text=+ Добавить тему')
  await page.fill('.modal input[type="text"]', 'E2E тема 1')
  await page.fill('.modal input[type="number"]', '1')
  await page.click('text=Опубликовать тему')
  await expect(page.getByText('Тема опубликована')).toBeVisible()
  await page.click('text=Вернуться к моим темам')

  await page.click('text=+ Добавить тему')
  await page.fill('.modal input[type="text"]', 'E2E тема 2')
  await page.fill('.modal input[type="number"]', '2')
  await page.fill('.modal textarea', 'Кузнецова Мария Дмитриевна')
  await page.click('text=Опубликовать тему')
  await expect(page.getByText('Тема опубликована')).toBeVisible()
  await expect(page.getByText('Кузнецова Мария Дмитриевна')).toBeVisible()
})
