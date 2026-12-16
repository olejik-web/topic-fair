# TASK-17: публичный API пакета app через __init__.py

**Автор:** Еремичев Олег  **Роль:** бэкенд-инженер  **Дата:** 14.12.2026
**Связано с:** рефакторинг структуры импортов, backend/app/

## Контекст

Сейчас каждый модуль импортирует зависимости напрямую из внутренних файлов:
`from app.db import engine`, `from app.security import get_current_user` и т.д.
При росте проекта это приводит к глубоким путям импортов и дублированию.
Нужно вынести публичный API в `app/__init__.py`, чтобы внешние модули
(рутеры, сервисы) брали зависимости из одного места.

## Вход и выход

- **Вход:** текущая структура `backend/app/` с 6 модулями и двумя подпакетами
- **Выход:**
  - `app/__init__.py` экспортирует публичные зависимости: `engine`, `SessionLocal`, `settings`, `get_current_user` и т.д.
  - Все внутренние импорты в `routers/` и `services/` переписаны на `from app import ...`
  - Circular import отсутствует, `pytest` проходит

## Критерии приемки

1. Given свежий интерпретатор, When выполняю `from app import engine, SessionLocal, settings, get_current_user, authenticate`, Then импорт проходит без ошибок
2. Given пакет `app`, When выполняю `import app.main`, Then приложение собирается, а в `app` доступны имена из `__all__` (ImportError нет)
3. Given каталоги `backend/app/routers/` и `backend/app/services/`, When ищу импорты из подмодулей (`from app.db`, `from ..models`, `from ..security`, `from ..schemas`, `from ..deps`), Then совпадений нет — всё идёт через `from app import ...`
4. Given поднятая БД и применённые миграции, When вызываю `POST /api/auth/login` и `GET /api/auth/me`, Then поведение прежнее: `200` и корректный профиль; `/me` без токена — `401`
5. Given импорт пакета `app`, When он выполняется, Then нет циклического импорта между `app/__init__.py` и `app/services/auth.py` (порядок: листовые модули → сервисы)
6. Given поднятая БД и применённые миграции, When запускаю `pytest -q`, Then все тесты проходят

## Границы: чего НЕ делать

- Не менять сигнатуры функций и классы внутри модулей
- Не трогать `main.py`, `config.py`, `db.py` по содержимому — только `__init__.py` и импорты в потребителях
- Не добавлять бизнес-логику в `__init__.py`
- Не рефакторить `services/` и `routers/` ради красоты кода — только импорты

## Как проверю

`python -c "from app import engine, SessionLocal, settings; import app.main"` — без ошибок.
`rg "from app\.(db|security|config)|from \.\.(db|security|config|models|schemas)" backend/app` — ноль результатов.
`pytest -q` на поднятой БД — все тесты проходят (нужен PostgreSQL и применённые миграции).

## Оценка размера

~20 строк в `__init__.py`, правки в 4–5 файлах-потребителях.
