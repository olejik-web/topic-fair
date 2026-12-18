# Ярмарка тем

Сервис распределения студентов по темам курсовых и элективов без преимущества тому, кто
быстрее написал в личку. Преподаватели публикуют темы с квотами, студенты до общего дедлайна
расставляют темы по порядку, после дедлайна система строит распределение и объясняет результат.

Роли: студент, преподаватель, администратор раунда.

## Стек

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2, psycopg 3, Alembic, Pydantic 2, JWT + argon2, structlog
- **Frontend:** Vue 3, Vite, Pinia, vue-router, axios
- **БД:** PostgreSQL 16
- **Запуск:** Docker Compose

## Запуск одной командой

```bash
cp .env.example .env
# Сгенерируйте случайный JWT_SECRET ≥ 32 символов:
#   PowerShell: -join (1..32 | ForEach-Object { 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'.ToCharArray() | Get-Random })
#   Linux/macOS: openssl rand -base64 32
# Заполните JWT_SECRET=... в .env
docker compose up -d
curl -fsS http://localhost:8000/health
```

Сервис API поднимется на `http://localhost:8000`, при старте применит миграции.

## Запуск для разработки

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Dev-сервер Vite проксирует `/api` на `http://localhost:8000`.

## Запуск без базы данных (только интерфейс)

Полноценный вход требует PostgreSQL, но интерфейс можно открыть без БД:

```bash
cd frontend
npm install
npm run dev
```

Если бэкенд или БД недоступны, форма входа переходит в демо-режим: выберите роль
и нажмите «Демо-вход». Так можно кликать по экранам без поднятия сервисов.

Backend тоже стартует без БД: `GET /health` отвечает `200` (поле `db` будет `down`),
а `/docs` открывается. Но вход `POST /api/auth/login` без БД работать не будет.

## Демонстрационные учётные записи

| Роль | Email | Пароль |
|---|---|---|
| Студент | `student@example.com` | `student123` |
| Преподаватель | `teacher@example.com` | `teacher123` |
| Администратор раунда | `admin@example.com` | `admin123` |

## Структура

```
backend/      приложение FastAPI, миграции, тесты
frontend/     приложение Vue, стор, роутер
docs/         BRD, прототип, чек-листы
specs/        спецификации задач
```
