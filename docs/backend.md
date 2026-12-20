# Документация backend «Ярмарка тем»

Серверная часть сервиса распределения студентов по темам. Реализована по стеку курса: Python 3.12+, FastAPI,
SQLAlchemy 2, psycopg 3, Alembic, Pydantic 2, JWT + argon2, structlog. Развёртывание — Docker Compose.

На текущем этапе реализованы **аутентификация и роли (TASK-16)**, **RBAC-политика бизнес-действий (RBAC-01)**,
**доменный слой раунда, тем и предпочтений** (`/api/round`, `/api/topics`, `/api/me/preferences`) и **CI (backend-ci-01)**.
Профильная задача — построение распределения без блокирующей пары — ещё не реализована (см. раздел «Что ещё не сделано»).

---

## 1. Структура каталога

```
backend/
  Dockerfile                 образ api (python:3.12-slim, uvicorn)
  requirements.txt           зависимости (включая pytest/httpx для локального запуска)
  requirements-ci.txt        CI-зависимости (ruff, bandit)
  pyproject.toml             конфигурация ruff (line-length 120, py312)
  alembic.ini                настройки Alembic (script_location = migrations)
  .dockerignore              исключения для сборки образа
  app/
    __init__.py              публичный API пакета (TASK-17): единая точка импортов
    main.py                  точка входа FastAPI: логи, CORS, health, роутеры, lifespan
    config.py                настройки через pydantic-settings (env / .env)
    db.py                    движок SQLAlchemy, сессии, Base, зависимость get_db
    models.py                модели: User, Round, Topic, StudentPreference, PreferenceChange
    schemas.py               Pydantic-схемы запросов/ответов
    security.py              хеширование паролей (argon2), выпуск/проверка JWT
    deps.py                  зависимости: get_current_user, require_roles
    authorization.py         RBAC-политика: BusinessAction, require_permission, проверка дедлайна
    routers/
      auth.py                POST /api/auth/login, GET /api/auth/me
      round.py               GET /api/round
      topics.py              POST /api/topics, GET /api/topics, GET /api/topics/available
      preferences.py         GET /api/me/preferences, POST /api/me/preferences
      results.py             GET /api/me/result
    services/
      auth.py                бизнес-логика аутентификации
      allocation.py          ядро распределения без блокирующих пар и объяснения
      allocation_run.py      запуск ядра после дедлайна, сохранение результата
  scripts/
    init_env.py              инициализация локального .env: генерация JWT_SECRET (stdlib)
  migrations/
    env.py                   окружение Alembic (URL из настроек приложения)
    versions/0001_auth.py    миграция: таблица users, enum user_role, демо-данные
    versions/0002_round_topic_preferences.py  миграция: rounds, topics, student_preferences, preference_changes
    versions/0003_allocation_api.py  миграция: seed раунда, allocation_run_at, allocation_results
  tests/
    conftest.py              фикстуры (TestClient, env по умолчанию)
    test_auth.py             вход, /me, роли, валидация JWT
    test_health.py           health
    test_init_env.py         инициализация окружения на временных файлах
    test_rbac_policy.py      полнота и корректность RBAC-политики (без БД)
    test_rbac_business_api.py  интеграционные тесты бизнес-API и RBAC с БД
    test_allocation.py       ядро распределения (без БД)
    test_allocation_api.py   подключение ядра к API и GET /api/me/result
```

CI-конфигурация — в корне репозитория: [`.github/workflows/backend-ci.yml`](../.github/workflows/backend-ci.yml:1).

## 2. Архитектура и слои

- **Слоистость:** `routers` (транспорт) → `services` (бизнес-логика) → `models`/`db` (данные). Роутер только
  принимает запрос и отдаёт ответ; бизнес-логика — в сервисах.
- **Публичный API пакета:** [`app/__init__.py`](../backend/app/__init__.py:1) — единая точка импортов для
  `routers/` и `services/` (TASK-17); порядок импортов подобран так, чтобы не возникало циклических зависимостей.
- **RBAC вынесен отдельно:** политика бизнес-действий централизована в
  [`app/authorization.py`](../backend/app/authorization.py:1); роутеры не дублируют проверки ролей.
- **Контракт с фронтендом:** всё под префиксом `/api` ([`app/main.py`](../backend/app/main.py:54)).
- **Конфигурация:** только переменные окружения через `pydantic-settings` ([`app/config.py`](../backend/app/config.py:15)).
- **Доступ к БД:** сессия на запрос через зависимость `get_db` ([`app/db.py`](../backend/app/db.py:18)).

## 3. Конфигурация (переменные окружения)

| Переменная | Назначение | Значение по умолчанию |
|---|---|---|
| `DATABASE_URL` | строка подключения к PostgreSQL | нет — обязательная; задаётся в `.env` (образец — [`.env.example`](../.env.example:8)) |
| `JWT_SECRET` | секрет подписи JWT, не короче 32 символов | нет — обязательная; генерируется `init_env.py` |
| `JWT_ALGORITHM` | алгоритм подписи | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | срок жизни токена | `720` |
| `CORS_ORIGINS` | разрешённые источники через запятую | `http://localhost:5173` |

Образец — [`.env.example`](../.env.example:1). Файл `.env` не должен попадать в репозиторий.

Настройки читаются в порядке приоритета: переменные окружения процесса → `.env` текущего каталога →
корневой `.env` репозитория ([`app/config.py`](../backend/app/config.py:12)). Корневой `.env` читает и Docker Compose.

### Инициализация окружения

```bash
python backend/scripts/init_env.py            # из корня репозитория
python backend/scripts/init_env.py --help     # параметры: --env-file, --template
```

Скрипт [`scripts/init_env.py`](../backend/scripts/init_env.py:1) использует только стандартную библиотеку:

- создаёт `.env` из `.env.example`, если файла нет; в существующий `.env` дописывает только отсутствующие переменные;
- если `JWT_SECRET` пуст или отсутствует, генерирует его через `secrets.token_urlsafe` с длиной ключа по
  `JWT_ALGORITHM`: HS256 — 32 байта, HS384 — 48, HS512 — 64 (RFC 7518, разд. 3.2);
- не перезаписывает непустые значения в `.env` и переменные окружения процесса (если `JWT_SECRET` задан
  в окружении, в `.env` он не пишется);
- идемпотентен: повторный запуск не меняет файл, поэтому перезапуск приложения не меняет `JWT_SECRET`;
- пишет файл атомарно; новый файл на Linux/macOS получает права `0600`;
- не выводит значения секретов; сообщает только, что сделано. Код возврата `1` — ошибка (неподдерживаемый
  алгоритм, нет шаблона, существующий `JWT_SECRET` короче 32 символов).

Без `JWT_SECRET` приложение не стартует: `docker-compose.yml` требует переменную (`${JWT_SECRET:?...}`),
а `Settings` отклоняет отсутствующее или короткое значение.

## 4. Запуск

**Через Docker (рекомендуется), из корня репозитория:**

```bash
python backend/scripts/init_env.py
docker compose up -d
curl -fsS http://localhost:8000/health
```

Сервис `api` при старте применяет миграции (`alembic upgrade head`), затем поднимает uvicorn.

**Локально:**

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Интерактивная документация API — `http://localhost:8000/docs`, схема — `/openapi.json`.

## 5. Модель данных

**Таблица `users`** ([`app/models.py`](../backend/app/models.py:24), миграция
[`0001_auth.py`](../backend/migrations/versions/0001_auth.py:1)):

| Колонка | Тип | Примечание |
|---|---|---|
| `id` | `uuid` | PK, `server_default gen_random_uuid()` |
| `email` | `varchar(255)` | уникальность без учёта регистра (индекс `uq_users_email` по `lower(email)`) |
| `password_hash` | `varchar(255)` | argon2 |
| `full_name` | `varchar(255)` | |
| `role` | `user_role` (enum) | `student`, `teacher`, `admin` |
| `is_active` | `boolean` | по умолчанию `true` |
| `created_at` | `timestamptz` | `server_default now()` |

**Enum `user_role`** — три роли из BRD: студент, преподаватель, администратор раунда.

Доменные таблицы (миграция [`0002_round_topic_preferences.py`](../backend/migrations/versions/0002_round_topic_preferences.py:24)):

**Таблица `rounds`** ([`app/models.py`](../backend/app/models.py:40)) — текущий раунд:

| Колонка | Тип | Примечание |
|---|---|---|
| `id` | `uuid` | PK |
| `deadline` | `timestamptz` | дедлайн раунда |
| `status` | `varchar(20)` | по умолчанию `open` |
| `seed` | `varchar(64)` | зерно жеребьёвки, фиксируется до дедлайна (ОГР-3) |
| `is_active` | `boolean` | по умолчанию `true` (индекс `ix_rounds_active`) |
| `allocation_run_at` | `timestamptz` | когда построено распределение; `NULL` — ещё не запускалось |
| `created_at` | `timestamptz` | `server_default now()` |

**Таблица `topics`** ([`app/models.py`](../backend/app/models.py:60)) — тема курсовой/электива:

| Колонка | Тип | Примечание |
|---|---|---|
| `id` | `uuid` | PK |
| `title` | `varchar(500)` | |
| `slots` | `integer` | `> 0` (constraint `ck_topics_slots_positive`) |
| `owner_id` | `uuid` → `users.id` | индекс `ix_topics_owner` |
| `round_id` | `uuid` → `rounds.id` | индекс `ix_topics_round` |
| `candidate_prefs` | `jsonb` | необязательное поле владельца |
| `created_at` | `timestamptz` | `server_default now()` |

**Таблица `student_preferences`** ([`app/models.py`](../backend/app/models.py:90)) — ранжированный список студента:

| Колонка | Тип | Примечание |
|---|---|---|
| `id` | `uuid` | PK |
| `user_id` | `uuid` → `users.id` | индекс `ix_student_prefs_user` |
| `round_id` | `uuid` → `rounds.id` | |
| `topic_id` | `uuid` → `topics.id` | |
| `rank` | `integer` | `> 0`; уникальность `(user, round, rank)` и `(user, round, topic)` |
| `updated_at` | `timestamptz` | |

**Таблица `preference_changes`** ([`app/models.py`](../backend/app/models.py:120)) — журнал изменений:

| Колонка | Тип | Примечание |
|---|---|---|
| `id` | `uuid` | PK |
| `user_id` | `uuid` → `users.id` | индекс `ix_pref_changes_user` |
| `round_id` | `uuid` → `rounds.id` | |
| `old_snapshot` | `jsonb` | список тем до изменения |
| `new_snapshot` | `jsonb` | список тем после изменения |
| `changed_at` | `timestamptz` | |

**Таблица `allocation_results`** ([`app/models.py`](../backend/app/models.py:145)) — сохранённый результат распределения:

| Колонка | Тип | Примечание |
|---|---|---|
| `id` | `uuid` | PK |
| `round_id` | `uuid` → `rounds.id` | индекс `ix_allocation_results_round` |
| `user_id` | `uuid` → `users.id` | уникальность `(round_id, user_id)` |
| `topic_id` | `uuid` → `topics.id` | `NULL` — студент не получил тему |
| `rank_received` | `integer` | место полученной темы в списке студента, с 1 |
| `explanations` | `jsonb` | объяснения по темам выше полученной (BR-06) |
| `created_at` | `timestamptz` | `server_default now()` |

**Демонстрационные учётные записи** (синтетические данные, ОГР-6) вставляются миграцией `0001`:

| Роль | Email | Пароль |
|---|---|---|
| Студент | `student@example.com` | `student123` |
| Преподаватель | `teacher@example.com` | `teacher123` |
| Администратор раунда | `admin@example.com` | `admin123` |

## 6. Миграции (Alembic)

- Схема меняется **только** миграцией; применённая миграция не правится — изменения только новой миграцией.
- URL берётся из настроек приложения ([`migrations/env.py`](../backend/migrations/env.py:17)).
- `0001_auth` — таблица `users`, enum `user_role`, демо-данные.
- `0002_round_topic_preferences` — `rounds`, `topics`, `student_preferences`, `preference_changes`.
- `0003_allocation_api` — `rounds.seed`, `rounds.allocation_run_at`, таблица `allocation_results`.
- Накат на пустой базе: `alembic upgrade head`. Откат: `alembic downgrade base`.

## 7. API

| Метод | Путь | Роль | Назначение |
|---|---|---|---|
| `POST` | `/api/auth/login` | публичный | вход по email/паролю, возвращает JWT и профиль |
| `GET` | `/api/auth/me` | любой авторизованный | профиль текущего пользователя по токену |
| `GET` | `/api/round` | student / teacher / admin | метаданные текущего раунда |
| `POST` | `/api/topics` | teacher | публикация темы (до дедлайна) |
| `GET` | `/api/topics` | teacher | собственные темы текущего раунда |
| `GET` | `/api/topics/available` | student | опубликованные темы текущего раунда |
| `GET` | `/api/me/preferences` | student | собственный список предпочтений |
| `POST` | `/api/me/preferences` | student | замена списка предпочтений (до дедлайна) |
| `GET` | `/api/me/result` | student | результат после дедлайна: тема и объяснения (BR-06) |
| `GET` | `/health` | публичный | проверка живости, статус БД в поле `db` |

Роуты: [`auth.py`](../backend/app/routers/auth.py:28), [`round.py`](../backend/app/routers/round.py:25),
[`topics.py`](../backend/app/routers/topics.py:30), [`preferences.py`](../backend/app/routers/preferences.py:31),
[`results.py`](../backend/app/routers/results.py:1).

**Пример: вход**

```http
POST /api/auth/login
Content-Type: application/json

{"email": "student@example.com", "password": "student123"}
```

Ответ `200`:

```json
{
  "token": "<jwt>",
  "token_type": "bearer",
  "user": {"id": "<uuid>", "email": "student@example.com", "name": "Студент Демо", "role": "student"}
}
```

При неверных данных — `401` без раскрытия причины. Схемы — [`app/schemas.py`](../backend/app/schemas.py:11).

**Пример: публикация темы (преподаватель)**

```http
POST /api/topics
Authorization: Bearer <jwt>
Content-Type: application/json

{"title": "Анализ данных", "slots": 2, "candidate_names": ["Иванов Иван Иванович"]}
```

`candidate_names` — необязательные полные ФИО через API публикации. Backend сопоставляет их с активными студентами;
в `candidate_prefs` сохраняются ID студентов. Неизвестное или неоднозначное ФИО отклоняется с `422`.

**Пример: замена списка предпочтений (студент)**

```http
POST /api/me/preferences
Authorization: Bearer <jwt>
Content-Type: application/json

{"preferences": ["<topic-uuid-1>", "<topic-uuid-2>"]}
```

Список — массив `topic_id` в порядке приоритетов. Повтор темы, отсутствующая тема или тема другого раунда →
`422`; после дедлайна или при закрытом раунде → `409`.

## 8. Аутентификация и доступ

- **Пароли:** argon2 ([`app/security.py`](../backend/app/security.py:14)).
- **Токен:** JWT (HS256) с полями `sub`, `role`, `iat`, `exp`; срок — 720 минут ([`app/security.py`](../backend/app/security.py:25)).
- **Текущий пользователь:** `get_current_user` — 401 без/при неверном токене ([`app/deps.py`](../backend/app/deps.py:24)).
- **Проверка ролей (общая):** фабрика `require_roles(...)` — 403 для чужой роли ([`app/deps.py`](../backend/app/deps.py:42)).
- **RBAC бизнес-действий:** единая политика `BusinessAction → роли` ([`app/authorization.py`](../backend/app/authorization.py:42));
  зависимость `require_permission(action)` ([`app/authorization.py`](../backend/app/authorization.py:52)) возвращает
  `403` для чужой роли и `500` для неизвестного действия (ошибка конфигурации). Неизвестная роль/действие по
  умолчанию запрещены.

| Действие (`BusinessAction`) | Разрешённые роли |
|---|---|
| `get_round` | student, teacher, admin |
| `create_topic` | teacher |
| `read_own_topics` | teacher |
| `read_available_topics` | student |
| `get_my_preferences` | student |
| `post_my_preferences` | student |

- **Проверка дедлайна:** `check_round_deadline` ([`app/authorization.py`](../backend/app/authorization.py:102))
  блокирует запись после дедлайна или при закрытом раунде (`409`); раунд читается с `FOR UPDATE`.
- **Валидация JWT:** `validate_jwt_token` ([`app/authorization.py`](../backend/app/authorization.py:75)) требует
  `sub` (строка) и `exp`, иначе `401` — не `500`.
- **Фронтенд:** хранит токен в `localStorage`, шлёт `Bearer`, закрывает маршруты по ролям.

## 9. Наблюдаемость

- **Логи:** structlog в JSON ([`app/main.py`](../backend/app/main.py:16)); события `app_startup`, `app_shutdown`,
  `health_check`, `login_success`, `login_failed`, `topic_created`, `preferences_updated`, `rbac_forbidden`,
  `rbac_unknown_action`. Секреты и пароли не логируются.
- **Health:** `GET /health` отвечает `200` даже без БД; статус БД — в поле `db` (`ok` / `down`)
  ([`app/main.py`](../backend/app/main.py:60)).

## 10. Тесты

```bash
cd backend
pytest -q
```

- [`tests/test_health.py`](../backend/tests/test_health.py:1) — health отвечает `200`, есть поле `db`.
- [`tests/test_auth.py`](../backend/tests/test_auth.py:1) — вход под тремя ролями, неверный пароль/email → 401,
  `/me` без токена → 401, ролевой гард: студент → 403, преподаватель → 200, проверка обязательных claims JWT
  (`exp`, `sub`) и некорректных типов.
- [`tests/test_rbac_policy.py`](../backend/tests/test_rbac_policy.py:1) — полнота и корректность RBAC-политики
  (без БД): покрытие всех действий, права ролей, отсутствие автоматического наследования у `admin`.
- [`tests/test_rbac_business_api.py`](../backend/tests/test_rbac_business_api.py:1) — интеграционные тесты
  бизнес-API с БД: скоуп тем по владельцу и раунду, приватность предпочтений, откат после дедлайна, атомарность
  записи предпочтений и журнала, конкурентные замены.
- [`tests/test_init_env.py`](../backend/tests/test_init_env.py:1) — инициализация окружения на временных файлах.
- Фикстуры `client` (session-scoped `TestClient`) и `db_session`; env по умолчанию совпадает с `docker-compose`
  ([`tests/conftest.py`](../backend/tests/conftest.py:1)).

> Тесты работают с реальной БД из `DATABASE_URL` (в `conftest.py` по умолчанию `localhost:55432`), поэтому перед
> прогоном примените миграции.

## 11. CI (непрерывная интеграция)

Workflow [`backend-ci.yml`](../.github/workflows/backend-ci.yml:1) запускается на `push`/`pull_request` в `main`
(только при изменениях в `backend/**`) и вручную (`workflow_dispatch`). Три job:

| Job | Что делает |
|---|---|
| `backend-tests` | поднимает сервис `postgres:16`, генерирует одноразовый `JWT_SECRET` (маскируется в логах), применяет миграции и запускает `pytest` |
| `backend-lint` | `ruff check .` |
| `backend-sast` | `bandit -r app migrations` (SAST) |

CI-инструменты — в [`requirements-ci.txt`](../backend/requirements-ci.txt:1) (`ruff`, `bandit`); production-зависимости
не трогаются.

## 12. Docker и сервисы

- Образ: [`backend/Dockerfile`](../backend/Dockerfile:1) — `python:3.12-slim`, установка `requirements.txt`, uvicorn.
- `docker-compose.yml`: сервисы `db` (postgres:16, healthcheck, том `pgdata`, порт не публикуется) и `api`
  (сборка из `./backend`, `depends_on: service_healthy`, миграции при старте, порт `8000`).
- CORS настраивается через `CORS_ORIGINS`.

## 13. Ядро распределения

Модуль [`app/services/allocation.py`](../backend/app/services/allocation.py:1) строит распределение студентов по темам
без блокирующей пары «студент и тема» (профильная задача BRD, ОГР-1…ОГР-3) и объясняет результат (BR-06).
Модуль не зависит от БД и FastAPI; спецификация — [`specs/allocation-core-01.md`](../specs/allocation-core-01.md:1).

| Функция | Назначение |
|---|---|
| `allocate(students, topics, seed)` | распределение: студенты предлагают себя темам по своему списку, тема держит не больше `slots` лучших по приоритету |
| `Allocation.explain(student)` | по каждой теме списка выше полученной: квота, ваше место в очереди темы, место последнего принятого, основание приоритета |
| `topic_priorities(...)` | приоритет у темы: кандидаты из `candidate_prefs` в порядке преподавателя, затем остальные по жребию |
| `lottery_order(seed, students)` | жребий: сортировка по SHA-256 от зерна и id студента; одно зерно — один результат |
| `find_blocking_pairs(...)` | независимая проверка: список блокирующих пар (пустой — распределение устойчиво) |

Алгоритм — студентопредлагающий алгоритм отложенного согласия (Гейл — Шепли, задача с квотами). Результат
не содержит блокирующих пар, лучший для каждого студента среди всех таких распределений и не зависит от порядка
входных данных. Студент получает тему только из своего списка; список без тем или исчерпанный список — без темы.
Некорректный вход (повтор темы в списке, неизвестная тема, квота ≤ 0, повтор id темы, пустое зерно) —
`AllocationInputError`.

Тесты — [`tests/test_allocation.py`](../backend/tests/test_allocation.py:1): известные случаи, граничные случаи,
детерминизм жребия, 300 случайных входов на устойчивость и 150 малых входов с перебором всех распределений
(результат лучший для каждого студента среди устойчивых).

## 13.1. Подключение ядра к API (ALLOCATION-API-01)

Ядро подключено к БД и API сервисом [`app/services/allocation_run.py`](../backend/app/services/allocation_run.py:1):

- у раунда есть `seed` — зерно жеребьёвки, зафиксированное до дедлайна; один раунд — одно зерно;
- после дедлайна первый запрос `GET /api/me/result` запускает расчёт (ленивый запуск). Строка раунда
  блокируется `SELECT … FOR UPDATE`, поэтому одновременные запросы не считают распределение дважды;
- результат сохраняется в `allocation_results` вместе с объяснениями, отметка `rounds.allocation_run_at`
  делает расчёт идемпотентным: последующие запросы читают снимок и не пересчитывают его;
- `GET /api/me/result` (только студент) отдаёт полученную тему, руководителя и по каждой теме списка выше
  полученной — квоту, ваше место в очереди темы, место последнего принятого и основание приоритета.
  До дедлайна — `409`, для студента без сохранённого списка — `404`. В теле ошибки есть машинный
  код `detail.code`: `deadline_not_reached`, `no_round`, `no_participation` — по нему интерфейс
  различает состояния, не разбирая текст сообщения.
- Тесты — [`tests/test_allocation_api.py`](../backend/tests/test_allocation_api.py:1): дедлайн, роли,
  сохранение и идемпотентность, сверка с ядром и отсутствие блокирующих пар.


## 14. Что ещё не сделано

| Область | Состояние |
|---|---|
| Сервисы `web` и `proxy` (Caddy/HTTPS) в compose | Отсутствуют (по курсу должно быть четыре сервиса) |
| Публичный деплой | Не выполнен |
| Бэкапы/проверка резервной ИИ-связки | Не выполнены |

> Ранее перечисленные здесь пункты уже закрыты: бизнес-логика тем и списков предпочтений (роутеры
> `topics`/`preferences`/`round`, RBAC-политика), backend CI (`.github/workflows/backend-ci.yml`) и `AGENTS.md`.

**Связанные документы:** [`docs/architecture-decisions.md`](architecture-decisions.md:1),
[`docs/BRD.md`](BRD.md:1), [`docs/checklists/backend-teamlead-checklist.md`](checklists/backend-teamlead-checklist.md:1).
