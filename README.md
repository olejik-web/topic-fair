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
python backend/scripts/init_env.py   # Windows: py backend\scripts\init_env.py
docker compose up -d --build
curl -kfsS https://localhost/health
```

Поднимаются четыре сервиса: `proxy` (Caddy), `web` (собранный фронтенд), `api` и `db`.
Наружу опубликованы только порты 80 и 443 у `proxy`, поэтому база и API напрямую
из интернета недоступны. Продукт открывается на `https://localhost`, там же API:
`/api`, `/health`, `/docs`. `api` при старте применяет миграции.

Локально Caddy выпускает самоподписанный сертификат, поэтому браузер и `curl` предупреждают
о недоверенном сертификате: в браузере примите исключение, в `curl` используйте `-k`.

### Деплой на сервер

1. Направьте A-запись домена на IP машины.
2. Впишите домен в `.env`: `DOMAIN=topicfair.example.ru` (без схемы).
3. Выполните `python backend/scripts/init_env.py && docker compose up -d --build`.

Caddy сам получает и продлевает сертификат Let's Encrypt, сертификаты хранятся в томе
`caddy_data`. Проверка: `curl -fsS https://topicfair.example.ru/health`.

### Инициализация окружения

`backend/scripts/init_env.py` готовит локальный `.env` в корне репозитория (нужен только Python 3, без зависимостей):

- если `.env` нет — создаёт его из `.env.example`;
- если `JWT_SECRET` не задан — генерирует случайный ключ модулем `secrets` под алгоритм `JWT_ALGORITHM`
  (по умолчанию HS256 — 32 байта);
- существующие значения в `.env` и переменные окружения не перезаписывает, недостающие переменные дописывает;
- повторный запуск ничего не меняет, поэтому `JWT_SECRET` сохраняется между перезапусками;
- значение секрета никуда не выводит.

`.env` исключён из Git. Без `JWT_SECRET` приложение не запускается: Docker Compose и настройки приложения
требуют его явно. Не копируйте секреты из документации и чужих `.env` — каждое окружение генерирует свой.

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

Приложение читает корневой `.env` (созданный `init_env.py`) и при запуске из `backend/`.
Для запуска без Docker укажите в нём `DATABASE_URL` своей базы.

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

Дополнительные демо-студенты для ввода предпочтений по ФИО:

| Email | Пароль | ФИО |
|---|---|---|
| `ivanov@example.com` | `ivanov123` | Иванов Иван Иванович |
| `petrova@example.com` | `petrova123` | Петрова Анна Сергеевна |
| `smirnov@example.com` | `smirnov123` | Смирнов Алексей Павлович |
| `kuznetsova@example.com` | `kuznetsova123` | Кузнецова Мария Дмитриевна |
| `sokolova@example.com` | `sokolova123` | Соколова Елена Олеговна |
| `eremicheva@example.com` | `eremicheva123` | Еремичева Диана Денисовна |

## Структура

```
backend/      приложение FastAPI, миграции, тесты
frontend/     приложение Vue, стор, роутер
docs/         BRD, прототип, чек-листы
specs/        спецификации задач
```
