# Документация backend «Ярмарка тем»

Серверная часть сервиса распределения студентов по темам. Реализована по стеку курса: Python 3.12+, FastAPI,
SQLAlchemy 2, psycopg 3, Alembic, Pydantic 2, JWT + argon2, structlog. Развёртывание — Docker Compose.

На текущем этапе реализована **аутентификация и роли** (TASK-16). Профильная задача (распределение без блокирующей
пары) ещё не реализована — см. раздел «Что ещё не сделано».

---

## 1. Структура каталога

```
backend/
  Dockerfile                 образ api (python:3.12-slim, uvicorn)
  requirements.txt           зависимости (включая pytest/httpx для локального запуска)
  pyproject.toml             конфигурация ruff (line-length 120, py312)
  alembic.ini                настройки Alembic (script_location = migrations)
  .dockerignore              исключения для сборки образа
  app/
    main.py                  точка входа FastAPI: логи, CORS, health, роутеры, lifespan
    config.py                настройки через pydantic-settings (env / .env)
    db.py                    движок SQLAlchemy, сессии, Base, зависимость get_db
    models.py                модели данных (User, UserRole)
    schemas.py               Pydantic-схемы запросов/ответов
    security.py              хеширование паролей (argon2), выпуск/проверка JWT
    deps.py                  зависимости: get_current_user, require_roles
    routers/
      auth.py                POST /auth/login, GET /auth/me
    services/
      auth.py                бизнес-логика аутентификации
  scripts/
    init_env.py              инициализация локального .env: генерация JWT_SECRET (stdlib)
  migrations/
    env.py                   окружение Alembic (URL из настроек приложения)
    versions/0001_auth.py    миграция: таблица users, enum user_role, демо-данные
  tests/
    conftest.py              фикстуры (TestClient, env по умолчанию)
    test_auth.py             вход, /me, роли
    test_health.py           health
    test_init_env.py         инициализация окружения на временных файлах
```

## 2. Архитектура и слои

- **Слоистость:** `routers` (транспорт) → `services` (бизнес-логика) → `models`/`db` (данные). Роутер только
  принимает запрос и отдаёт ответ; бизнес-логика — в сервисах.
- **Контракт с фронтендом:** всё под префиксом `/api` ([`app/main.py`](../backend/app/main.py:54)).
- **Конфигурация:** только переменные окружения через `pydantic-settings` ([`app/config.py`](../backend/app/config.py:8)).
- **Доступ к БД:** сессия на запрос через зависимость `get_db` ([`app/db.py`](../backend/app/db.py:18)).

## 3. Конфигурация (переменные окружения)

| Переменная | Назначение | Значение по умолчанию |
|---|---|---|
| `DATABASE_URL` | строка подключения к PostgreSQL | `postgresql+psycopg://app:app@localhost:5432/app` |
| `JWT_SECRET` | секрет подписи JWT, не короче 32 символов | нет — обязательная; генерируется `init_env.py` |
| `JWT_ALGORITHM` | алгоритм подписи | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | срок жизни токена | `720` |
| `CORS_ORIGINS` | разрешённые источники через запятую | `http://localhost:5173` |

Образец — [`.env.example`](../.env.example:1). Файл `.env` не должен попадать в репозиторий.

Настройки читаются в порядке приоритета: переменные окружения процесса → `.env` текущего каталога →
корневой `.env` репозитория ([`app/config.py`](../backend/app/config.py:1)). Корневой `.env` читает и Docker Compose.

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

**Таблица `users`** ([`app/models.py`](../backend/app/models.py:23), миграция
[`0001_auth.py`](../backend/migrations/versions/0001_auth.py:49)):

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

**Демонстрационные учётные записи** (синтетические данные, ОГР-6) вставляются миграцией `0001`:

| Роль | Email | Пароль |
|---|---|---|
| Студент | `student@example.com` | `student123` |
| Преподаватель | `teacher@example.com` | `teacher123` |
| Администратор раунда | `admin@example.com` | `admin123` |

## 6. Миграции (Alembic)

- Схема меняется **только** миграцией; применённая миграция не правится — изменения только новой миграцией.
- URL берётся из настроек приложения ([`migrations/env.py`](../backend/migrations/env.py:17)).
- Накат на пустой базе: `alembic upgrade head`. Откат: `alembic downgrade base`.

## 7. API

| Метод | Путь | Роль | Назначение |
|---|---|---|---|
| `POST` | `/api/auth/login` | публичный | вход по email/паролю, возвращает JWT и профиль |
| `GET` | `/api/auth/me` | любой авторизованный | профиль текущего пользователя по токену |
| `GET` | `/health` | публичный | проверка живости, статус БД в поле `db` |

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

При неверных данных — `401` без раскрытия причины. Схемы — [`app/schemas.py`](../backend/app/schemas.py:10).

## 8. Аутентификация и доступ

- **Пароли:** argon2 ([`app/security.py`](../backend/app/security.py:14)).
- **Токен:** JWT (HS256) с полями `sub`, `role`, `iat`, `exp`; срок — 720 минут ([`app/security.py`](../backend/app/security.py:25)).
- **Текущий пользователь:** `get_current_user` — 401 без/при неверном токене ([`app/deps.py`](../backend/app/deps.py:24)).
- **Проверка ролей:** фабрика `require_roles(...)` — 403 для чужой роли ([`app/deps.py`](../backend/app/deps.py:42)).
- **Фронтенд:** хранит токен в `localStorage`, шлёт `Bearer`, закрывает маршруты по ролям.

## 9. Наблюдаемость

- **Логи:** structlog в JSON ([`app/main.py`](../backend/app/main.py:16)); события `app_startup`, `health_check`,
  `login_success`, `login_failed`. Секреты и пароли не логируются.
- **Health:** `GET /health` отвечает `200` даже без БД; статус БД — в поле `db` (`ok` / `down`)
  ([`app/main.py`](../backend/app/main.py:57)).

## 10. Тесты

```bash
cd backend
pytest -q
```

- [`tests/test_health.py`](../backend/tests/test_health.py:1) — health отвечает `200`, есть поле `db`.
- [`tests/test_auth.py`](../backend/tests/test_auth.py:1) — вход под тремя ролями, неверный пароль/email → 401,
  `/me` без токена → 401, ролевой гард: студент → 403, преподаватель → 200.
- Фикстура `client` (session-scoped `TestClient`), env по умолчанию совпадает с `docker-compose`
  ([`tests/conftest.py`](../backend/tests/conftest.py:1)).

> Тесты работают с реальной БД из `DATABASE_URL`, поэтому перед прогоном примените миграции.

## 11. Docker и сервисы

- Образ: [`backend/Dockerfile`](../backend/Dockerfile:1) — `python:3.12-slim`, установка `requirements.txt`, uvicorn.
- `docker-compose.yml`: сервисы `db` (postgres:16, healthcheck, том `pgdata`, порт не публикуется) и `api`
  (сборка из `./backend`, `depends_on: service_healthy`, миграции при старте, порт `8000`).
- CORS настраивается через `CORS_ORIGINS`.

## 12. Что ещё не сделано

| Область | Состояние |
|---|---|
| Профильная задача: распределение без блокирующей пары | Не реализована (нет доменных моделей тем/предпочтений и сервиса распределения) |
| Бизнес-логика тем и списков предпочтений | Не реализована (BR-01..BR-05) |
| Сервисы `web` и `proxy` (Caddy/HTTPS) в compose | Отсутствуют (по курсу должно быть четыре сервиса) |
| Backend CI (`ruff`, `bandit`, `pytest`) | Отсутствует |
| Публичный деплой | Не выполнен |
| `AGENTS.md` | Отсутствует |
| Бэкапы/проверка резервной ИИ-связки | Не выполнены |

**Связанные документы:** [`docs/architecture-decisions.md`](architecture-decisions.md:1),
[`docs/BRD.md`](BRD.md:1), [`docs/checklists/backend-teamlead-checklist.md`](checklists/backend-teamlead-checklist.md:1).
