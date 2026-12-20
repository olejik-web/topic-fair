# Theme_Fair

This template should help get you started developing with Vue 3 in Vite.

## Recommended IDE Setup

[VS Code](https://code.visualstudio.com/) + [Vue (Official)](https://marketplace.visualstudio.com/items?itemName=Vue.volar) (and disable Vetur).

## Recommended Browser Setup

- Chromium-based browsers (Chrome, Edge, Brave, etc.):
  - [Vue.js devtools](https://chromewebstore.google.com/detail/vuejs-devtools/nhdogjmejiglipccpnnnanhbledajbpd)
  - [Turn on Custom Object Formatter in Chrome DevTools](http://bit.ly/object-formatters)
- Firefox:
  - [Vue.js devtools](https://addons.mozilla.org/en-US/firefox/addon/vue-js-devtools/)
  - [Turn on Custom Object Formatter in Firefox DevTools](https://fxdx.dev/firefox-devtools-custom-object-formatters/)

## Customize configuration

See [Vite Configuration Reference](https://vite.dev/config/).

## Project Setup

```sh
npm install
```

### Compile and Hot-Reload for Development

```sh
npm run dev
```

### Compile and Minify for Production

```sh
npm run build
```

## E2E-тесты (Playwright)

Сквозной сценарий проверяет публикацию темы, выбор предпочтений и результат распределения против реального backend (`#51`).

### Переменные окружения

| Переменная | Назначение | Значение по умолчанию |
|---|---|---|
| `E2E_BASE_URL` | адрес фронта | `http://localhost:5173` |
| `E2E_API_URL` | адрес backend | `http://localhost:8000` |
| `E2E_ADMIN_EMAIL` / `E2E_ADMIN_PASSWORD` | админ (создаёт раунд) | демо-пользователь из миграции |
| `E2E_TEACHER_EMAIL` / `E2E_TEACHER_PASSWORD` | преподаватель | демо-пользователь из миграции |
| `E2E_STUDENT_EMAIL` / `E2E_STUDENT_PASSWORD` | студент | демо-пользователь из миграции |

В CI значения берутся из GitHub Secrets; локально можно не задавать — используются демо-данные миграции `0001`.

### Локальный запуск

1. Поднимите `db`, `api` (можно через `docker compose up -d`).
2. Запустите фронт: `cd frontend && npm run dev` (порт 5173).
3. В другом терминале:

```sh
cd frontend
npm run test:e2e
```

### Изолированная БД

E2E-тесты не должны трогать основную/демо-БД. Для изоляции используется отдельная база `e2e_db` с теми же миграциями (`alembic upgrade head`), что и основная. `globalSetup` создаёт через admin API активный раунд и сохраняет его id в `test-results/e2e-state.json`; `globalTeardown` закрывает раунд (`PATCH /api/admin/rounds/{id}` с прошедшим `deadline`).

В CI job `e2e` поднимает `postgres:16` с `e2e_db`, накатывает миграции и запускает backend и Vite.

### Отчёт

```sh
npx playwright show-report
```