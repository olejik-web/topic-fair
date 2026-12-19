# Документация frontend «Ярмарка тем»

Клиентская часть сервиса распределения студентов по темам. Реализована по стеку курса: Vue 3 (Composition API, `<script setup>`), Vite 8, Pinia, Vue Router 4, axios, ESLint + Prettier. Сборка — Vite; раздача статики — nginx; в dev — Vite dev server с прокси `/api` на backend. Развёртывание — Docker Compose (сервис web) + Caddy как reverse proxy.

На текущем этапе реализованы: вход и выход, хранение JWT, guard по ролям в роутере и навигации, страницы дашборда преподавателя (публикация и список своих тем), выбора предпочтений студента (с рангами и валидацией дублей) и результата распределения (включая объяснения BR-06 и состояния pending / no-round / no-participation). Демо-режим входа доступен по флагу `VITE_DEMO_MODE`.

## 1. Структура каталога

frontend/
  Dockerfile                 образ web: node:22-alpine (build) → nginx:1.27-alpine (runtime)
  nginx.conf                 конфигурация раздачи статики и SPA-fallback
  Caddyfile                  (корень репозитория) reverse proxy / HTTPS
  .dockerignore              исключения для сборки образа
  package.json               зависимости и скрипты (dev, build, preview, lint, format)
  package-lock.json          lock-файл
  vite.config.js             Vite: alias @ → src, прокси /api → http://localhost:8000
  jsconfig.json              настройки путей для редактора
  .eslintrc.cjs              ESLint: vue3-recommended + prettier
  .prettierrc.json           Prettier
  .env.development           VITE_API_URL=/api, опционально VITE_DEMO_MODE=true
  .env.production            VITE_API_URL=/api
  .env.example               образец переменных окружения (в корне репозитория)
  index.html                 HTML-точка входа
  src/
    main.js                  точка входа: createApp, Pinia, router, mount
    App.vue                  каркас: навигация по роли, кнопка выхода, <router-view>
    assets/                  статические ресурсы
    ax/
      query.js               axios-инстанс: baseURL, Bearer-интерцептор, обработка 401
      auth.js                [вспомогательные вызовы аутентификации]
    router/
      index.js               маршруты и beforeEach-guard по ролям
    stores/
      app.js                 Pinia-стор: роль, темы преподавателя, предпочтения, результат
    views/
      Login.vue              форма входа + демо-режим
      Dashboard.vue          темы преподавателя: список + модалка публикации
      Preferences.vue        выбор и ранжирование предпочтений студента
      Results.vue            результат распределения и объяснения
  prompts/                   [промпты/заметки команды]
  specs/                     [спецификации фронтенда]
  README.md                  краткое описание запуска

CI-конфигурация — в корне репозитория: `.github/workflows/frontend-ci.yml`.
Общие документы — в корне: `AGENTS.md`, `docker-compose.yml`, `Caddyfile`, `package.json` (корневой).

## 2. Архитектура и слои

Слоистость: `views` (страницы и композиция) → `stores` (состояние и вызовы API) → `ax` (транспорт). Компоненты презентационные; бизнес-логики на клиенте минимум — права и валидация дублируются только для UX, окончательное решение за backend.

Контракт с backend: всё под префиксом `/api`. В dev Vite проксирует `/api` на `http://localhost:8000` (`vite.config.js`); в production nginx раздаёт SPA, а `/api` проксирует Caddy на сервис `api`.

Аутентификация: JWT хранится в `localStorage` под ключом `apiToken`, шлётся заголовком `Authorization: Bearer <jwt>` (интерцептор в `ax/query.js`). Роль хранится в `localStorage` (`userRole`) и в Pinia-сторе (`stores/app.js`). Имя — `userName`.

RBAC на клиенте: маршруты закрыты `meta.roles` в `router/index.js`; пункты навигации в `App.vue` скрываются через `store.hasRole(...)`. Соответствие действий и ролей синхронизировано с `BusinessAction` из `backend/app/authorization.py`:

| Экран / действие | Роли |
|---|---|
| `/login` (публичный) | все |
| `/dashboard` — свои темы, публикация | teacher, admin |
| `/preferences` — доступные темы, список предпочтений | student |
| `/results` — результат распределения и объяснения | student |

Обработка ошибок API: 401 → сообщение «Нет авторизации» (интерцептор; при необходимости — редирект на логин); 409 на `/me/result` → состояние `pending` (дедлайн не наступил); 404 с `detail.code = no_participation` → `no-participation`; 404 с `no_round` → `no-round`; прочее → `error`.

Конфигурация: только переменные окружения Vite (`VITE_*`), читаются через `import.meta.env`. В коде используются `VITE_API_URL` и `VITE_DEMO_MODE`.

## 3. Конфигурация (переменные окружения)

| Переменная | Назначение | Значение по умолчанию |
|---|---|---|
| VITE_API_URL | базовый URL API (за прокси — `/api`) | `/api` |
| VITE_DEMO_MODE | включает кнопку демо-входа при недоступном backend | не задано (выкл.) |

Файлы: `.env.development`, `.env.production`; образец — `.env.example` в корне. `.env.*.local` и `.env.local` в репозиторий не попадают (см. `.gitignore`, `.dockerignore`).

В `Dockerfile` `VITE_API_URL` передаётся как build-arg (`ARG VITE_API_URL=/api`) и попадает в собранный бандл на этапе `npm run build`.

## 4. Запуск

Через Docker (рекомендуется), из корня репозитория:

python backend/scripts/init_env.py
docker compose up -d
# фронтенд — через Caddy/прокси; напрямую web слушает 80 внутри сети compose

Локально:

cd frontend
npm ci
npm run dev
# http://localhost:5173, /api проксируется на http://localhost:8000

Сборка и предпросмотр production-бандла:

npm run build
npm run preview

Проверки качества:

npm run lint
npm run lint:fix
npm run format

## 5. Работа с API

Все запросы идут через `src/ax/query.js`: `baseURL = import.meta.env.VITE_API_URL || '/api'`, таймаут 5000 мс (для `/me/result` — 120000 мс, т.к. первый запрос после дедлайна запускает расчёт на backend).

Пример: вход.

POST /api/auth/login
Content-Type: application/json

{"email": "student@example.com", "password": "student123"}

Ответ 200:

{
  "token": "<jwt>",
  "token_type": "bearer",
  "user": {"id": "<uuid>", "email": "student@example.com", "name": "Студент Демо", "role": "student"}
}

Токен сохраняется в `localStorage.apiToken`, роль — в `localStorage.userRole` и `store.setRole(...)`, имя — в `localStorage.userName`. После входа — редирект по роли: student → `/preferences`, teacher/admin → `/dashboard`.

Пример: замена списка предпочтений (студент).

POST /api/me/preferences
Authorization: Bearer <jwt>
Content-Type: application/json

{"preferences": ["<topic-uuid-1>", "<topic-uuid-2>"]}

Массив `topic_id` в порядке приоритета. UI не даёт добавить дубль темы (повторный клик игнорируется), проверяет уникальность рангов и непустоту перед сохранением; сортирует список по введённым рангам и перенумеровывает 1..N перед отправкой.

Сводка используемых эндпоинтов:

| Метод | Путь | Роль | Где используется |
|---|---|---|---|
| POST | /api/auth/login | публичный | Login.vue |
| GET | /api/round | student / teacher / admin | store.fetchRoundInfo (Dashboard, Preferences) |
| POST | /api/topics | teacher | store.publishDraft (Dashboard) |
| GET | /api/topics | teacher | store.fetchPublishedTopics (Dashboard) |
| GET | /api/topics/available | student | store.fetchAllTopics (Preferences) |
| GET | /api/me/preferences | student | [загрузка предпочтений — см. «Что ещё не сделано»] |
| POST | /api/me/preferences | student | store.savePreferences (Preferences) |
| GET | /api/me/result | student | store.fetchResult (Results) |

## 6. Аутентификация и доступ

- Токен: JWT в `localStorage.apiToken`, заголовок `Authorization: Bearer <jwt>` (интерцептор запроса).
- Роль: `localStorage.userRole` + Pinia (`stores/app.js`); `hasRole(...)` используется в навигации и шаблонах.
- Guard маршрутов: `router.beforeEach` — публичные маршруты пропускаются; без роли → `/login`; при несовпадении `meta.roles` — редирект на домашнюю страницу роли (`/preferences` для student, `/dashboard` для teacher/admin).
- Навигация (`App.vue`): «Логин» — только без роли; «Дашборд» — teacher/admin; «Предпочтения» и «Результаты» — student; кнопка «Выйти» — при наличии роли.
- Выход: очистка `apiToken`, `userName`, `userRole`, `store.setRole('')`, редирект на `/login`.
- Демо-режим: кнопка появляется только при `VITE_DEMO_MODE === 'true'`; генерирует фиктивный токен и роль из формы, без обращения к backend. В production-конфиге флаг выключен.
- Секреты и пароли не логируются; токен не выводится в консоль.

## 7. Наблюдаемость

- В dev ошибки API логируются в консоль (`console.error`) без токена и тела с паролем.
- [Опционально: подключение Sentry / иного сборщика ошибок.]
- Health backend `GET /health` на клиенте не используется; при необходимости — баннер «сервис недоступен».

## 8. Тесты

Тестовые скрипты в `package.json` пока не настроены. Целевой набор:

npm run test        # unit (Vitest + @vue/test-utils)
npm run test:e2e    # e2e (Playwright/Cypress), если будет настроено
npm run lint
npm run typecheck   # [если добавите TypeScript / vue-tsc]

Целевое покрытие:
- Login.vue: успешный вход, 401 → «Неверный email или пароль», демо-режим по флагу.
- router guard: student не попадает в `/dashboard`, teacher — в `/preferences`; без роли — на `/login`.
- Preferences.vue: добавление/удаление тем, дубли рангов блокируют сохранение, сортировка перед POST, 409 после дедлайна.
- Dashboard.vue: валидация черновика (title, slots ≥ 1), успешная публикация → экран подтверждения, сброс черновика.
- Results.vue: состояния `pending`, `no-round`, `no-participation`, `assigned`, `unassigned`; отображение объяснений.
- ax/query.js: подстановка Bearer, реакция на 401.

## 9. CI (непрерывная интеграция)

Workflow `.github/workflows/frontend-ci.yml` запускается на push/pull_request в main (только при изменениях в `frontend/**`) и вручную (`workflow_dispatch`). Job:

| Job | Что делает |
|---|---|
| frontend-lint | `npm ci` + `npm run lint` |
| frontend-build | `npm ci` + `npm run build` (проверка, что бандл собирается) |
| [frontend-tests] | `npm ci` + `npm run test` — когда тесты будут настроены |

## 10. Docker и сервисы

Образ: `frontend/Dockerfile` — multi-stage: `node:22-alpine` собирает бандл (`npm ci`, `npm run build`), `nginx:1.27-alpine` раздаёт `/usr/share/nginx/html`; `nginx.conf` — SPA-fallback `try_files $uri $uri/ /index.html`, долгий кэш для `/assets/`, порт 80.

`docker-compose.yml`: сервис `web` (сборка из `./frontend`, depends_on: api) и `proxy` (Caddy/HTTPS, `Caddyfile` в корне). `CORS_ORIGINS` на backend при работе через прокси не требуется; в dev-режиме backend разрешает `http://localhost:5173`.

## 11. Что ещё не сделано

| Область | Состояние |
|---|---|
| Загрузка сохранённых предпочтений при открытии `/preferences` | `GET /api/me/preferences` в store не вызывается: список предпочтений студента живёт только в памяти до перезагрузки страницы; нужно добавить `fetchPreferences()` и вызов в `Preferences.vue` |
| Автоматическое восстановление сессии | Профиль по токену (`GET /api/auth/me`) не запрашивается при старте; роль берётся из `localStorage`. Просроченный/подменённый токен выявится только при первом запросе |
| Реакция на 401 | Интерцептор только логирует; нужно централизованно очищать `apiToken` и уводить на `/login` |
| Типизация | Проект на JS (`jsconfig.json`); переход на TypeScript / генерация типов из `/openapi.json` — в плане |
| Unit/e2e-тесты | Не настроены (`package.json` без test-скриптов и зависимостей) |
| Подключение `Caddyfile` / сервиса `proxy` в compose | [проверить актуальное состояние в корневом `docker-compose.yml`; в backend.md числится в «не сделано»] |
| Публичный деплой | Не выполнен |
| Объяснения результата (BR-06) | Отображаются, если backend вернул `explanations`; формулировки причин — на стороне backend, на клиенте только рендер |
| Доступность (a11y), i18n | Не проработаны |

Ранее перечисленные здесь пункты уже закрыты: контракт результата `GET /api/me/result` с кодами ошибок (`no_participation`, `no_round`), объяснения BR-06 в `Results.vue`, ранжирование предпочтений с валидацией дублей, Docker-образ web на nginx и CI-workflow `frontend-ci.yml`.

Связанные документы: `docs/architecture-decisions.md`, `docs/BRD.md`, `docs/backend.md`, `docs/checklists/backend-teamlead-checklist.md`.