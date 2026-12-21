# AGENTS.md

Инструкции для ИИ-агентов при работе с репозиторием **Ярмарка тем** (topic-fair).

---

## О проекте

Сервис распределения студентов по темам курсовых и элективов. Преподаватели публикуют темы с квотами, студенты расставляют темы по приоритетам до дедлайна, после чего система строит оптимальное распределение и объясняет результат.

**Роли:** студент, преподаватель, администратор раунда.

---

## Структура репозитория

```
topic-fair/
├── backend/              FastAPI-приложение
│   ├── app/              основной код
│   │   ├── routers/      эндпоинты (auth, topics, rounds,分配)
│   │   ├── services/     бизнес-логика
│   │   ├── models.py     SQLAlchemy модели
│   │   ├── schemas.py    Pydantic схемы
│   │   ├── config.py     настройки
│   │   ├── db.py         сессии БД
│   │   ├── deps.py       зависимости (зависимости FastAPI)
│   │   ├── security.py   JWT + argon2
│   │   └── main.py       точка входа
│   ├── migrations/       Alembic миграции
│   ├── tests/            pytest-тесты
│   ├── pyproject.toml    зависимости + ruff
│   ├── requirements.txt  pip-зависимости
│   ├── alembic.ini       конфиг Alembic
│   └── Dockerfile
├── frontend/             Vue 3 + Vite
│   ├── src/              исходный код
│   │   ├── components/   Vue-компоненты
│   │   ├── stores/       Pinia-сторы
│   │   ├── router/       vue-router
│   │   ├── api/          axios-запросы
│   │   └── views/        страницы
│   ├── vite.config.js
│   └── package.json
├── docs/                 документация
│   ├── BRD.md            бизнес-требования
│   ├── architecture-decisions.md
│   ├── backend.md        документация бэкенда
│   ├── checklists/       чек-листы
│   └── prototype/        прототип интерфейса
├── specs/                спецификации задач
├── tests/                интеграционные/скрипты тестов
├── docker-compose.yml    оркестрация PostgreSQL, API, web и reverse proxy
├── .env.example          пример переменных окружения
└── README.md
```

---

## Стек

| Слой | Технологии |
|---|---|
| **Backend** | Python 3.12, FastAPI, SQLAlchemy 2 (coordinator), psycopg 3, Alembic, Pydantic 2, JWT + argon2, structlog, ruff |
| **Frontend** | Vue 3 (Composition API), Vite, Pinia, vue-router, axios, ESLint 8, Prettier; Node.js по `frontend/package.json` |

Для frontend требуется Node.js `^22.18.0 || >=24.12.0` согласно `frontend/package.json`. Если версия Node в CI расходится с этим требованием, сообщи о несовпадении; не понижай требование проекта ради CI.
### Frontend-линтер (devDependencies)

- `eslint@^8.57.0` — линтер (ESLint 8, совместим с `.eslintrc.cjs`)
- `eslint-plugin-vue@^9.27.0` — правила для Vue SFC
- `eslint-plugin-prettier@^5.2.1` — интеграция Prettier с ESLint
- `eslint-config-prettier@^9.1.0` — отключает правила ESLint, конфликтующие с Prettier
- `@rushstack/eslint-patch@^1.10.4` — нужен для `require('@rushstack/eslint-patch/modern-module-resolution')` в `.eslintrc.cjs`

| **Database** | PostgreSQL 16 |
| **DevOps** | Docker Compose |

---

## Запуск

### Полный стек (Docker Compose)

```bash
cp .env.example .env
docker compose up -d
```

Compose поднимает четыре сервиса: `db`, `api`, `web`, `proxy`. Локально приложение доступно через Caddy по `https://localhost` (Swagger: `https://localhost/docs`; для локального сертификата браузер может показать предупреждение). В production адрес задаётся через `DOMAIN`.

### Backend локально

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend локально

```bash
cd frontend
npm install
npm run dev
```

В режиме разработки Vite проксирует `/api` на `http://localhost:8000`. В Compose браузер обращается к API через Caddy на том же origin (`/api`).

### Демонстрационные аккаунты

| Роль | Email | Пароль |
|---|---|---|
| Студент | `student@example.com` | `student123` |
| Преподаватель | `teacher@example.com` | `teacher123` |
| Администратор | `admin@example.com` | `admin123` |

---

## Конвенции кода

### Backend (Python)

- **Ruff** как линтер: `ruff check .`, форматирование: `ruff format .`
- **line-length:** 120 символов
- **target-version:** py312
- SQLAlchemy 2 — только синтаксис 2.x (select-style queries, `session.execute()`)
- Pydantic v2 — модели с `model_config`, валидация через `model_validator`
- Зависимости внедряются через `deps.py` (get_db, get_current_user и т.д.)
- Логирование через `structlog`
- Роуты разбиты по модулям в `app/routers/`
- Бизнес-логика вынесена в `app/services/`, не писать в роутерах

### Frontend (Vue 3)

- **Composition API** с `<script setup>`, без Options API
- **ESLint** + **Prettier**: `npm run lint`, `npm run format`
- Стиль именования: camelCase для переменных/функций, PascalCase для компонентов
- Pinia-сторы для глобального состояния
- Axios-обёртка в `src/api/` с базовым URL из env
- Прокси `/api` → `http://localhost:8000` настроен в `vite.config.js`

### Общие

- Идентификаторы в БД — `uuid`
- Названия таблиц — множественное число, snake_case (`topics`, `rounds`, `user_topic_selections`)
- Названия колонок — snake_case
- Внешние ключи — `table_name_id` (например `user_id`, `round_id`)
- Каждый модельный класс имеет `__tablename__` и `__table_args__` для индексов

---

## Тестирование

### Тестовая база данных уже есть — не создавай новую

Для тестов используется **уже запущенный** контейнер PostgreSQL 16 `topic-fair-test-db` на `127.0.0.1:55432`
(база, пользователь и пароль — `app`). `backend/tests/conftest.py` подключается к нему по умолчанию.

- **Не поднимай отдельный контейнер** и не меняй порт, а сначала проверь, что база работает:
  `docker ps --filter name=topic-fair-test-db`. Если контейнер остановлен — `docker start topic-fair-test-db`.
- **Тесты удаляют и создают таблицы** (`drop_all`/`create_all`). Запускай их только на `topic-fair-test-db`
  (порт 55432), **никогда** — на базе из `docker compose` (`db:5432`) или на любой другой базе с данными.
- Создавать новый контейнер можно только на машине, где `topic-fair-test-db` нет вовсе, и с тем же именем и
  портом: `docker run -d --name topic-fair-test-db -e POSTGRES_USER=app -e POSTGRES_PASSWORD=app -e POSTGRES_DB=app -p 127.0.0.1:55432:5432 postgres:16`.

```bash
cd backend
export DATABASE_URL=postgresql+psycopg://app:app@127.0.0.1:55432/app
export JWT_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"  # временный, только для тестов
alembic upgrade head
python -m pytest tests/ -v
```

- pytest + httpx (тестирование FastAPI-приложения)
- Тесты в `backend/tests/`
- Покрытие: unit-тесты сервисов + интеграционные тесты роутов

---

## Миграции БД

```bash
cd backend
alembic revision --autogenerate -m "description"
alembic upgrade head      # применить
alembic downgrade -1      # откатить на один шаг
```

Миграции хранятся в `backend/migrations/versions/`.

---

## Переменные окружения

| Переменная | Описание | По умолчанию |
|---|---|---|
| `DATABASE_URL` | Подключение к PostgreSQL | `postgresql+psycopg://app:app@db:5432/app` |
| `JWT_SECRET` | Секрет для JWT | не задан (генерируется скриптом `init_env.py`) |
| `CORS_ORIGINS` | Разрешённые CORS-источники | `http://localhost:5173,http://localhost:8080` |

См. `.env.example` для полного списка.

### Инициализация окружения

Скрипт `backend/scripts/init_env.py` — создаёт или дополняет `.env` в корне репозитория.

**Поведение:**
- Если `.env` нет — создаётся из `.env.example`
- Если `.env` есть — добавляются отсутствующие переменные
- Если `JWT_SECRET` не задан — генерируется криптографически стойкое значение (32 байта для HS256)
- Повторный запуск идемпотентен: существующие значения не перезаписываются
- Значения секретов не выводятся в консоль

**Запуск из корня репозитория:**
```bash
python backend/scripts/init_env.py
```

**Гарантии:**
- Существующие непустые значения в `.env` и переменные окружения процесса не перезаписываются
- Файл записывается атомарно (через временный файл)
- Если `.env` не в `.gitignore` — выводится предупреждение

---

## Архитектурные решения

Ключевые архитектурные решения задокументированы в `docs/architecture-decisions.md` и папке `docs/adr/`.

Перед внесением изменений, затрагивающих архитектуру, ознакомьтесь с ADR.

---

## Чек-листы

Готовые чек-листы для ревью и проверки качества:

- `docs/checklists/backend-teamlead-checklist.md` — чек-лист для ревью backend-изменений

---

## Что нужно знать агенту

1. **Не меняй структуру проекта** без согласования. Папки `backend/app/`, `frontend/src/`, `docs/`, `specs/` — стабильны.
2. **Backend-first.** Большинство изменений начинаются с моделей (`models.py`) → схем (`schemas.py`) → сервисов → роутов.
3. **Миграции обязательны.** Любое изменение моделей требует миграции Alembic.
4. **Frontend не знает о БД.** Весь доступ к данным идёт через API (`/api/*`).
5. **CORS и прокси:** локальный Vite работает на `5173` и проксирует API на `8000`; Compose задаёт CORS для origin `https://${DOMAIN:-localhost}`. Сверяйся с `backend/app/config.py`, `frontend/vite.config.js` и `docker-compose.yml` перед изменением.
6. **JWT + argon2.** Хеширование паролей — через `security.py`, не обходи.
7. **Студенты выбирают темы через `user_topic_selections`.** Это связующая таблица с приоритетами.
8. **Распределение — отдельный сервис.** Логика назначения студентов на темы в `app/services/`.

## Безопасная работа с Git-ветками

- Имя каталога worktree должно соответствовать ветке: `<repo>-worktree-<branch>`, заменяя `/` в имени ветки на `-` (например, `feature/student-name-candidates-01` → `topic-fair-worktree-feature-student-name-candidates-01`).
- Если задача предполагает изменение более 30 строк, до начала реализации попроси пользователя предоставить спецификацию и промпт. Сохрани спецификацию в `specs/`, а промпт в `prompts/` в отдельной ветке задачи. Внимательно изучи оба материала до реализации; если формулировки, критерии приёмки или ожидаемое поведение недостаточно точны, задай пользователю вопросы и дождись уточнений. Создай отдельную ветку задачи и начинай реализацию в ней только после сохранения и изучения обоих материалов и разрешения неясностей.
- Все пояснения, ответы, отчёты, комментарии в коде и документации, сообщения коммитов и прочие текстовые материалы по работе с репозиторием пиши на русском языке, если пользователь явно не попросил другой язык.
- Пиши сообщения всех коммитов на русском языке: кратко и по существу описывай изменение.
- Не переписывай опубликованную историю `main` и не делай force-push без явного поручения пользователя. Если такое поручение дано, сначала проверь, что `origin/main` не продвинулся; используй `--force-with-lease` и после операции восстанови защиту ветки.
- Перед удалением ветки проверь `git status`, `git worktree list`, upstream и состояние соответствующего PR. Не удаляй ветку, пока в её worktree есть незакоммиченные изменения или работающие процессы.
- Считай ветку слитой только после проверки, что её коммиты доступны из актуального `origin/main`, либо соответствующий PR имеет состояние `MERGED`. Закрытый PR без слияния не означает, что ветку можно удалить.
- Перед удалением убедись, что все нужные коммиты достижимы из сохранённой ветки. Для незлитой или сомнительной истории сначала создай резервную ветку на удалённом репозитории и сообщи пользователю её имя.
- Удаляй только перечисленные и проверенные ветки. Не выполняй массовое удаление по шаблону и не удаляй все ветки, кроме `main`.
- После слияния ветки в `main` удаляй ветку локально и на удалённом репозитории, а также удаляй отдельный worktree, который был привязан к этой ветке. Сначала убедись, что PR имеет состояние `MERGED` или все коммиты ветки доступны из актуального `origin/main`, и что в worktree нет незакоммиченных изменений или работающих процессов.
- Для веток, которые не слиты в `main`, удаление удалённой ветки выполняй только по явному поручению пользователя; если статус или принадлежность ветки неясны, оставь её и уточни.
- После удаления проверь `git ls-remote --heads origin` и `git worktree list`, чтобы подтвердить результат и не оставить worktree с потерянной привязкой.
