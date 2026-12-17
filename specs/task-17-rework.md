# TASK-17 (доработка): вернуть единый публичный API пакета `app`

**Автор:** Еремичев Олег  **Роль:** бэкенд-инженер  **Дата:** 16.12.2026
**Связано с:** [`specs/task-17.md`](task-17.md), [`specs/rbac-01.md`](rbac-01.md), ревью `ai-journal/eremichev.md`

## 1. Контекст

Задача [`TASK-17`](task-17.md) ввела публичный API пакета через `backend/app/__init__.py`: внешние модули
(`routers/`, `services/`) должны брать зависимости из одного места — `from app import ...`, без импортов из подмодулей.

Фактическая проверка на 16.12.2026 показала, что инвариант соблюдён **не полностью**:

- Базовые потребители переведены корректно: [`backend/app/routers/auth.py`](../backend/app/routers/auth.py:9) и
  [`backend/app/services/auth.py`](../backend/app/services/auth.py:6) используют `from app import ...`.
- Роутеры, добавленные позже в рамках RBAC-01, снова импортируют из подмодулей:
  - [`backend/app/routers/topics.py`](../backend/app/routers/topics.py:13) — `from app.authorization import ...`,
    [`from app.models import Round, Topic, User`](../backend/app/routers/topics.py:14);
  - [`backend/app/routers/round.py`](../backend/app/routers/round.py:12) — `from app.authorization import ...`,
    [`from app.models import Round, User`](../backend/app/routers/round.py:13);
  - [`backend/app/routers/preferences.py`](../backend/app/routers/preferences.py:13) — `from app.authorization import ...`,
    [`from app.models import ...`](../backend/app/routers/preferences.py:14) и инлайновый
    [`from app.models import PreferenceChange`](../backend/app/routers/preferences.py:153).
- В публичном API отсутствуют имена, нужные роутерам: `check_round_deadline` не экспортируется
  (см. `__all__` в [`backend/app/__init__.py`](../backend/app/__init__.py:32)) — из-за этого роутеры тянутся в подмодуль.
- Найден скрытый дефект: [`get_current_user_from_token`](../backend/app/authorization.py:144) использует
  `Depends(get_db)`, но `get_db` не импортирован (см. [`import`-блок](../backend/app/authorization.py:20)). Проверка
  `typing.get_type_hints(...)` падает с `NameError: name 'get_db' is not defined`. Сейчас не ломает старт только
  потому, что зависимость не подключена ни к одному маршруту, хотя экспортируется в `__all__`
  ([`__init__.py:63`](../backend/app/__init__.py:63)).

Причина частично объективная: часть имён (`Round`, `Topic`, `User`, `StudentPreference`, `PreferenceChange`) уже есть в
публичном API — их можно брать через `from app import ...`; но `check_round_deadline` в API отсутствует.

### Что уже подтверждено проверкой (не переделывать)

- `from app import engine, SessionLocal, settings, get_current_user, authenticate` — проходит (`IMPORT_OK`).
- `import app.main` собирается; все имена из `__all__` доступны (`MISSING_IN_ALL: []`).
- Циклического импорта нет.

## 2. Цель

Восстановить инвариант **«`routers/` и `services/` импортируют зависимости только через `from app import ...`»**,
устранить дефект `get_db` и подтвердить поведение API тестами.

## 3. Scope

1. **Публичный API** ([`backend/app/__init__.py`](../backend/app/__init__.py:1)): экспортировать недостающие имена,
   которые нужны потребителям — `check_round_deadline` (при необходимости `check_ownership`). Добавить их в импорт и в
   `__all__`, сохранив текущий порядок импортов (листовые модули → сервисы → authorization).
2. **Дефект `get_db`** ([`backend/app/authorization.py`](../backend/app/authorization.py:20)): импортировать `get_db`
   (из `.db`) так, чтобы `typing.get_type_hints(get_current_user_from_token)` резолвился без ошибок.
3. **Роутеры** — заменить импорты из подмодулей на единый `from app import ...`:

   | Файл | Сейчас | Целевое |
   |---|---|---|
   | [`routers/topics.py`](../backend/app/routers/topics.py:12) | `from app.authorization import ...` + `from app.models import ...` | один `from app import ...` со всеми именами |
   | [`routers/round.py`](../backend/app/routers/round.py:11) | `from app.authorization import ...` + `from app.models import ...` | один `from app import ...` |
   | [`routers/preferences.py`](../backend/app/routers/preferences.py:12) | `from app.authorization import ...` + `from app.models import ...` + инлайн-импорт | один `from app import ...`, инлайн-импорт `PreferenceChange` убрать в шапку |

4. **Команда проверки**: в [`specs/task-17.md`](task-17.md) уточнить grep-команду — текущий шаблон
   `from app\.(db|security|config)` слишком узкий и не ловит `from app.models` / `from app.authorization`.
   Заменить на шаблон, покрывающий любые подмодульные импорты (см. раздел 6).

## 4. Границы: чего НЕ делать

- Не менять сигнатуры функций/классов и поведение эндпоинтов — только строки импортов, экспорт и фикс `get_db`.
- Не трогать содержимое [`main.py`](../backend/app/main.py:1), [`config.py`](../backend/app/config.py:1),
  [`db.py`](../backend/app/db.py:1) (кроме факта, что `authorization.py` импортирует из `.db`).
- Не менять бизнес-логику RBAC-01, модели, схемы, миграции, тесты и frontend.
- Не вводить в `__init__.py` бизнес-логику — только реэкспорт.
- Не добавлять новые зависимости и не менять `AGENTS.md`.

## 5. Критерии приёмки

1. Given свежий интерпретатор и заданные `DATABASE_URL`/`JWT_SECRET`, When выполняю
   `from app import engine, SessionLocal, settings, get_current_user, authenticate, check_round_deadline`,
   Then импорт проходит без ошибок.
2. Given пакет `app`, When выполняю `import app.main`, Then приложение собирается, а все имена из `__all__` доступны
   (`[n for n in app.__all__ if not hasattr(app, n)] == []`).
3. Given каталоги `backend/app/routers/` и `backend/app/services/`, When ищу импорты из подмодулей
   (`from app.<submodule> import`, `from ..<submodule> import`), Then **совпадений нет** — всё идёт через
   `from app import ...`.
4. Given модуль `app.authorization`, When выполняю
   `typing.get_type_hints(app.authorization.get_current_user_from_token)`, Then ошибки нет (в частности, `get_db`
   определён).
5. Given поднятая тестовая БД и применённые миграции, When вызываю `POST /api/auth/login` и `GET /api/auth/me`,
   Then поведение прежнее: `200` и корректный профиль; `/me` без токена — `401` с `WWW-Authenticate: Bearer`.
6. Given поднятая тестовая БД и применённые миграции, When запускаю `pytest -q`, Then все тесты проходят
   (включая существующие `test_auth.py`, `test_health.py`, `test_rbac_policy.py`).
7. Given импорт пакета `app`, When он выполняется, Then циклического импорта между `app/__init__.py`,
   `app/services/auth.py` и `app/authorization.py` нет.

## 6. Как проверю

Требуются заданные переменные окружения (`config.py` без них не создаётся).

```bash
# 1. Импорт публичного API (критерии 1, 2, 7)
cd backend
python -c "import app, app.main; from app import engine, SessionLocal, settings, get_current_user, authenticate, check_round_deadline; print('IMPORT_OK', [n for n in app.__all__ if not hasattr(app, n)])"

# 2. Дефект get_db (критерий 4)
python -c "import typing, app.authorization as a; print(typing.get_type_hints(a.get_current_user_from_token))"

# 3. Строгий grep по подмодульным импортам (критерий 3) — PowerShell, ноль совпадений
powershell -NoProfile -Command "Get-ChildItem -Recurse app/routers, app/services -Filter *.py | Select-String -Pattern 'from app\.\w+ import|from \.\.\w+ import'"
```

Тесты (критерии 5, 6) требуют реальной тестовой PostgreSQL. В этом проекте порт 5432 наружу не публикуется
(см. [`docker-compose.yml`](../docker-compose.yml:1)), поэтому запускать внутри контейнера:

```bash
docker compose up -d db
docker compose run --rm api alembic upgrade head
docker compose run --rm api pytest -q
```

Если среда не позволяет поднять БД — **прямо указать блокер**, не помечать критерии 5 и 6 пройденными.

## 7. Оценка размера

- `app/__init__.py`: +2–3 имени в импорт и `__all__`.
- `app/authorization.py`: +1 строка импорта.
- Три роутера: замена 2–3 строк импорта на 1 (у `preferences.py` — убрать инлайновый импорт).
- Итого ~12–18 строк правок, без изменения логики.

## 8. Примечания и риски

- Порядок импортов в `__init__.py` сохранять: сначала листовые модули (`config`, `db`, `models`, `schemas`, `security`,
  `deps`), затем `services.auth`, затем `authorization`. Иначе вернётся циклический импорт.
- `check_round_deadline` внутри делает `from .models import Round` — это внутренний импорт листового модуля, под
  критерий 3 (только `routers/` и `services/`) не попадает.
- Если при экспорте `check_ownership` он не нужен потребителям — не добавлять «на будущее».
- После правок сверить, что не ослаблена RBAC-логика (см. [`specs/rbac-01.md`](rbac-01.md)) — доработка чисто
  структурная.
