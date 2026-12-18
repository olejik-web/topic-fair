# Архитектурные решения проекта «Ярмарка тем»

Документ описывает **фактически принятые** архитектурные решения — выведены из кода и конфигурации репозитория.
Формат близок к ADR: **Решение → Обоснование → Где в коде → Цена / альтернатива**.
Открытые и ещё не принятые решения — в последнем разделе.

---

## 1. Платформа и стек

### AD-1. Стек задан курсом и не пересматривается
- **Решение:** Backend — Python 3.12, FastAPI, SQLAlchemy 2, psycopg 3, Alembic, Pydantic 2, JWT + argon2, structlog.
  Frontend — Vue 3, Vite, Pinia, vue-router, axios. БД — PostgreSQL 16. Запуск — Docker Compose.
- **Обоснование:** стек задан преподавателем (stack.md), команда его не защищает и не выбирает.
- **Где:** [`README.md`](../README.md:9), [`backend/requirements.txt`](../backend/requirements.txt:1), [`frontend/package.json`](../frontend/package.json:13).
- **Цена:** свобода выбора технологии отсутствует; решения принимаются внутри заданного стека.

### AD-2. Монорепозиторий с разделением по приложениям
- **Решение:** один репозиторий, каталоги `backend/` (API + миграции + тесты), `frontend/` (SPA), `docs/`, `specs/`.
- **Обоснование:** одна команда, один продукт, общие артефакты процесса (BRD, спеки, ADR).
- **Где:** структура репозитория, [`README.md`](../README.md:73).

---

## 2. Структура backend

### AD-3. Слоистая архитектура: роутер → сервис → модель
- **Решение:** HTTP-слой (`routers/`) только принимает запрос и отдаёт ответ; бизнес-логика — в сервисах
  (`services/`); доступ к БД — через модели SQLAlchemy (`models.py`) и сессию.
- **Обоснование:** правило проекта; проверка в роутере обходится, как только появляется вторая точка входа.
- **Где:** [`backend/app/routers/auth.py`](../backend/app/routers/auth.py:24) вызывает
  [`backend/app/services/auth.py`](../backend/app/services/auth.py:10); схема ответов — [`backend/app/schemas.py`](../backend/app/schemas.py:1).
- **Цена:** больше файлов на одну функцию; требует дисциплины на ревью.

### AD-4. Контракт backend↔frontend по HTTP, префикс `/api`
- **Решение:** API монтируется под `/api`; фронтенд обращается к относительному `/api`, в dev-режиме Vite
  проксирует `/api` на `http://localhost:8000`.
- **Обоснование:** единый префикс упрощает проксирование и развёртывание за reverse-proxy.
- **Где:** [`backend/app/main.py`](../backend/app/main.py:54), [`frontend/vite.config.js`](../frontend/vite.config.js:13),
  [`frontend/src/ax/query.js`](../frontend/src/ax/query.js:1).

---

## 3. Данные и схема БД

### AD-5. Схема меняется только миграцией Alembic
- **Решение:** любые изменения схемы — только новой миграцией; применённая миграция не правится; миграции применяются
  при старте API (`alembic upgrade head`).
- **Обоснование:** правило курса; гарантирует одинаковую схему у всех и на пустой базе.
- **Где:** [`backend/migrations/versions/0001_auth.py`](../backend/migrations/versions/0001_auth.py:45),
  [`docker-compose.yml`](../docker-compose.yml:22).
- **Цена:** ручные правки в БД запрещены; накат обязателен в любом окружении.

### AD-6. Модель данных: UUID-ключи, timestamptz, роль как enum
- **Решение:** первичный ключ — `uuid` со `server_default gen_random_uuid()`; временные поля — `timestamptz`;
  роль пользователя — PostgreSQL-`enum user_role` (`student`, `teacher`, `admin`); уникальность e-mail —
  функциональный уникальный индекс по `lower(email)`.
- **Обоснование:** устойчивые идентификаторы, корректные часовые пояса, целостность ролей, регистронезависимый e-mail.
- **Где:** [`backend/app/models.py`](../backend/app/models.py:23), [`backend/migrations/versions/0001_auth.py`](../backend/migrations/versions/0001_auth.py:49).

### AD-7. Сессии SQLAlchemy 2: движок с `pool_pre_ping`, сессия на запрос
- **Решение:** синхронный `create_engine` с `pool_pre_ping`; сессия выдаётся зависимостью `get_db` на запрос;
  запросы через `select()` (стиль SQLAlchemy 2), без `session.query()`.
- **Обоснование:** переживание обрывов соединения, чистое освобождение ресурсов, единый стиль.
- **Где:** [`backend/app/db.py`](../backend/app/db.py:10), [`backend/app/services/auth.py`](../backend/app/services/auth.py:12).

### AD-8. Синтетические демо-данные сеются миграцией
- **Решение:** три демонстрационные учётные записи (по одной на роль) вставляются в миграции `0001`.
- **Обоснование:** BRD требует только синтетические данные (ОГР-6); позволяет сразу проверять вход и роли.
- **Где:** [`backend/migrations/versions/0001_auth.py`](../backend/migrations/versions/0001_auth.py:20),
  [`README.md`](../README.md:65).

---

## 4. Аутентификация и доступ

### AD-9. JWT (HS256) + argon2
- **Решение:** пароли хешируются argon2; вход выпускает JWT с `sub`, `role`, `iat`, `exp`; срок жизни —
  720 минут (настраивается).
- **Обоснование:** базовый пакет DoD (аутентификация), без состояния на сервере.
- **Где:** [`backend/app/security.py`](../backend/app/security.py:14).

### AD-10. Роли в БД и в токене, проверка зависимостью
- **Решение:** роль хранится в БД и дублируется в JWT; `get_current_user` даёт 401 без токена,
  `require_roles(...)` — фабрика зависимости с 403 для чужой роли.
- **Обоснование:** три роли из BRD, защита методов на уровне зависимостей FastAPI.
- **Где:** [`backend/app/deps.py`](../backend/app/deps.py:24), [`backend/app/models.py`](../backend/app/models.py:15).
- **Цена:** проверка роли в токене не отменяет проверку в БД; при смене роли нужно обновлять токен.

### AD-11. Хранение сессии на фронтенде и гарды роутера по ролям
- **Решение:** токен/роль/имя — в `localStorage` и в Pinia-сторе; `isAuthenticated`; глобальный `beforeEach`
  проверяет `meta.public`/`meta.roles` и редиректит по роли (студент → предпочтения, преподаватель/админ → дашборд).
- **Обоснование:** закрытие маршрутов и корректный вход для каждой роли.
- **Где:** [`frontend/src/stores/app.js`](../frontend/src/stores/app.js:6), [`frontend/src/router/index.js`](../frontend/src/router/index.js:45).

### AD-12. Единый axios-клиент
- **Решение:** один экземпляр axios с `baseURL: '/api'`, интерсептор подставляет `Bearer`-токен, ответы с 401
  обрабатываются централизованно; вызовы входа/профиля вынесены в `ax/auth.js`.
- **Где:** [`frontend/src/ax/query.js`](../frontend/src/ax/query.js:1), [`frontend/src/ax/auth.js`](../frontend/src/ax/auth.js:1).

---

## 5. Конфигурация и секреты

### AD-13. Конфигурация только через переменные окружения
- **Решение:** настройки через `pydantic-settings`, читаются из env и `.env`; в репозитории только `.env.example`;
  секреты (JWT, строка БД, CORS) не коммитятся.
- **Обоснование:** базовый пакет DoD (секреты), 12-factor-подход.
- **Где:** [`backend/app/config.py`](../backend/app/config.py:8), [`.env.example`](.env.example:1).

---

## 6. Наблюдаемость

### AD-14. Структурированные JSON-логи и «мягкий» health
- **Решение:** логи через structlog в JSON; `GET /health` отвечает `200` даже без БД, статус БД — в поле `db`.
- **Обоснование:** базовый пакет DoD (логи + health); health не должен падать из-за недоступной БД.
- **Где:** [`backend/app/main.py`](../backend/app/main.py:16), [`backend/app/main.py`](../backend/app/main.py:57).

---

## 7. Развёртывание

### AD-15. Docker Compose, миграции при старте, БД без публикации порта
- **Решение:** сервисы `db` (postgres:16, healthcheck, том `pgdata`, порт наружу не публикуется) и `api`
  (build из `backend/`, `depends_on: service_healthy`, применяет миграции и поднимает uvicorn).
- **Обоснование:** запуск «одной командой», изоляция БД, готовность к внешнему прокси.
- **Где:** [`docker-compose.yml`](../docker-compose.yml:1).
- **Цена:** по материалам курса сервисов должно быть **четыре** (`api`, `web`, `db`, `proxy`/Caddy) — сейчас
  только два (см. «Открытые решения»).

### AD-16. CORS настраивается через окружение
- **Решение:** список разрешённых origin берётся из `CORS_ORIGINS` и парсится в список.
- **Где:** [`backend/app/main.py`](../backend/app/main.py:46), [`backend/app/config.py`](../backend/app/config.py:19).

---

## 8. Непрерывная интеграция и тесты

### AD-17. Frontend CI: lint + build
- **Решение:** workflow запускается на push/PR в `main`/`master` только при изменениях в `frontend/**`;
  шаги — `npm ci`, `npm run lint`, `npm run build` (Node 20, кэш npm).
- **Где:** [`.github_workflows/frontend-ci.yml`](.github_workflows/frontend-ci.yml:1).
- **⚠️ Проблема:** каталог назван `.github_workflows` (с подчёркиванием). GitHub Actions читает только
  `.github/workflows/` — workflow **не запустится**, пока папку не переименуют.

### AD-18. Тесты backend: pytest + httpx TestClient
- **Решение:** `pytest` с `fastapi.testclient.TestClient`; session-scoped фикстура `client`; переменные окружения
  по умолчанию совпадают с `docker-compose`.
- **Где:** [`backend/tests/conftest.py`](../backend/tests/conftest.py:1), [`backend/tests/test_auth.py`](../backend/tests/test_auth.py:1),
  [`backend/tests/test_health.py`](../backend/tests/test_health.py:1).

---

## 9. Процессные решения

### AD-19. ADR и протокол пробы как процессные артефакты
- **Решение:** решения фиксируются записями ADR (`docs/adr/`), обязательная запись — основная и резервная
  ИИ-связки; основание — командный протокол пробы `docs/tools-trial.md`.
- **Где:** [`docs/adr/README.md`](adr/README.md:1), [`docs/adr/0001-ai-toolchain.md`](adr/0001-ai-toolchain.md:1),
  [`docs/tools-trial.md`](tools-trial.md:1).

### AD-20. Спецификация задачи до запуска агента
- **Решение:** на задачу с диффом > 30 строк сначала пишется `specs/TASK-<id>.md`, сессии фиксируются в
  `ai-journal/<фамилия>.md` и `prompts/<фамилия>/`.
- **Где:** [`specs/task-16.md`](specs/task-16.md:1), [`specs/task-13.md`](specs/task-13.md:1).

---

## 10. Открытые / ожидающие решения

Ниже — то, что ещё **не** решено или решено частично и требует отдельной фиксации (кандидаты в ADR и задачи).

| Область | Состояние | Что требуется |
|---|---|---|
| Профильная задача (распределение без блокирующей пары) | Не реализована: на фронте заглушка ([`frontend/src/stores/app.js`](../frontend/src/stores/app.js:157)), backend-метода нет | Реализовать ядро по спецификации системы (кандидат — отложенное принятие, student-proposing DA) + зафиксировать решение записью |
| Развёртывание | В compose только `db` и `api` | Добавить `web` (статика) и `proxy` (Caddy/HTTPS) — по курсу четыре сервиса |
| Интеграция фронтенда с API | Реализован только вход/профиль; темы, предпочтения, результат — мок в Pinia | Вынести доменную логику в API-слой |
| `AGENTS.md` | Отсутствует | Завести (версии зависимостей, команды запуска, правила проекта) |
| CI backend | Не найден workflow `backend-ci` (есть только frontend) | Добавить backend CI (ruff, bandit, pytest) и обязательную проверку |
| UI-набор | Кастомный CSS, сторонний кит не подключён | При необходимости зафиксировать выбор записью ADR |

---

**Связанные документы:** [`docs/BRD.md`](BRD.md:1), [`docs/checklists/backend-teamlead-checklist.md`](checklists/backend-teamlead-checklist.md:1),
[`docs/adr/README.md`](adr/README.md:1).
