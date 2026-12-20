# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: publish.spec.js >> преподаватель публикует тему: пустые и заполненные предпочтения
- Location: e2e\publish.spec.js:3:1

# Error details

```
Error: expect(locator).toBeVisible() failed

Locator: getByText('Тема опубликована')
Expected: visible
Timeout: 15000ms
Error: element(s) not found

Call log:
  - Expect "toBeVisible" getByText('Тема опубликована') with timeout 15000ms
  - waiting for getByText('Тема опубликована')

```

```yaml
- navigation:
  - text: "|"
  - link "Дашборд":
    - /url: /dashboard
  - text: "| |"
  - button "Выйти"
  - text: "Вы вошли как: Преподаватель"
- separator
- heading "Мои темы" [level=1]
- paragraph: Управляйте темами и количеством мест для студентов.
- button "+ Добавить тему"
- heading "Добавить тему" [level=2]
- paragraph: Шаг 1 из 1 · Все поля обязательны, кроме предпочтений
- text: Название темы
- textbox "Название темы": E2E тема 1
- text: Квота мест
- spinbutton "Квота мест": "1"
- text: Предпочтения по кандидатам (необязательно)
- textbox "Предпочтения по кандидатам (необязательно)":
  - /placeholder: Иванов А., Петрова В.
- button "Опубликовать тему"
- button "Отмена"
- img
- img
```

# Test source

```ts
  1  | import { test, expect } from './fixtures.js'
  2  | 
  3  | test('преподаватель публикует тему: пустые и заполненные предпочтения', async ({ teacherPage: page }) => {
  4  |   await expect(page.getByText(/Преподаватель/i)).toBeVisible()
  5  | 
  6  |   await page.click('text=+ Добавить тему')
  7  |   await page.fill('.modal input[type="text"]', 'E2E тема 1')
  8  |   await page.fill('.modal input[type="number"]', '1')
  9  |   await page.click('text=Опубликовать тему')
> 10 |   await expect(page.getByText('Тема опубликована')).toBeVisible()
     |                                                     ^ Error: expect(locator).toBeVisible() failed
  11 |   await page.click('text=Вернуться к моим темам')
  12 | 
  13 |   await page.click('text=+ Добавить тему')
  14 |   await page.fill('.modal input[type="text"]', 'E2E тема 2')
  15 |   await page.fill('.modal input[type="number"]', '2')
  16 |   await page.fill('.modal textarea', '11111111-1111-1111-1111-111111111111')
  17 |   await page.click('text=Опубликовать тему')
  18 |   await expect(page.getByText('Тема опубликована')).toBeVisible()
  19 | })
```