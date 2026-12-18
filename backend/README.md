# Backend «Ярмарка тем» (FastAPI)

Серверная часть сервиса распределения студентов по темам. Реализована по стеку курса:
Python 3.12+, FastAPI, SQLAlchemy 2, psycopg 3, Alembic, Pydantic 2, JWT + argon2, structlog.

## Что уже есть

- аутентификация по email и паролю, роли из BRD: `student`, `teacher`, `admin`
- `POST /api/auth/login` — вход, возвращает JWT и профиль пользователя
- `GET /api/auth/me` — текущий пользователь по токену
- `GET /api/round` — метаданные текущего раунда (student/teacher/admin)
- `POST /api/topics`, `GET /api/topics`, `GET /api/topics/available` — публикация и чтение тем
- `GET /api/me/preferences`, `POST /api/me/preferences` — список предпочтений студента
- RBAC-политика бизнес-действий (`app/authorization.py`): неизвестные действия/роли запрещены, запись — до дедлайна
- `GET /health` — проверка живости (структурированные JSON-логи)
- миграции Alembic `0001_auth` (таблица `users`, демо-учётки) и `0002_round_topic_preferences`
  (`rounds`, `topics`, `student_preferences`, `preference_changes`)

## Запуск через Docker (рекомендуется)

Из корня репозитория:

```bash
python backend/scripts/init_env.py   # создаёт .env и генерирует JWT_SECRET; повторный запуск безопасен
docker compose up -d
curl -fsS http://localhost:8000/health
```

`api` при старте сам применяет миграции (`alembic upgrade head`).

## Локальный запуск

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

Поднимите базу, выполните `python scripts/init_env.py` (из каталога `backend`) и при необходимости поправьте
`DATABASE_URL` в корневом `.env` — приложение читает его и при запуске из `backend/`. Затем:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

Документация API — `http://localhost:8000/docs`.

## Тесты

```bash
pytest -q
```

Тесты используют базу из `DATABASE_URL`, поэтому сначала примените миграции.

## Демонстрационные учётные записи (синтетические данные)

| Роль | Email | Пароль |
|---|---|---|
| Студент | `student@example.com` | `student123` |
| Преподаватель | `teacher@example.com` | `teacher123` |
| Администратор раунда | `admin@example.com` | `admin123` |

## Секреты

`JWT_SECRET` и `DATABASE_URL` задаются только переменными окружения и файлом `.env`.
Файл `.env` не должен попадать в репозиторий. `JWT_SECRET` генерирует `scripts/init_env.py`;
готовых значений-примеров для него нет, и вписывать их не нужно.
