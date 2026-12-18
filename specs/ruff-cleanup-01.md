# RUFF-CLEANUP-01: зелёный backend-lint без изменения поведения

**Автор:** Еремичев Олег  **Роль:** бэкенд-инженер  **Дата:** 18.12.2026
**Связано с:** BACKEND-CI-01 (`specs/backend-ci-01.md`), PR #33, базовый пакет п. 5

## Контекст

Первый реальный запуск Backend CI (PR #33, run 50362345467) упал на `backend-lint`: `ruff check .` нашёл 34 ошибки
в существующем коде (E501, B008, E712, I001, F401, F841, B007). Исправления ruff были подготовлены в рабочем дереве
`feature/jwt-config-02`, но шесть замечаний B008 там «исправлены» неверно: лямбда зависимости потеряла параметр, и
`require_permission` получал объект `Depends` вместо пользователя — все бизнес-маршруты отвечали 500.

Работа ведётся в ветке `chore/ruff-cleanup-01` от `feature/backend-rbac-01`, worktree `topic-fair-worktree-ruff`.

## Требования

1. `ruff check .` и `ruff format --check .` в `backend/` проходят на версии из `requirements-ci.txt` (0.17.7).
2. B008 для зависимостей FastAPI закрывается настройкой ruff (`extend-immutable-calls` для `fastapi.Depends`,
   `Query`, `Path`), а не переписыванием зависимостей; рабочая форма `lambda u=Depends(get_current_user): ...`
   сохраняется.
3. Поведение API не меняется: коды ответов бизнес-маршрутов для ролей совпадают с исходной веткой.
4. `.pre-commit-config.yaml` с хуками ruff той же версии, что в CI.
5. RBAC-матрицу, JWT-контракт, схему БД и CI не менять; миграцию `0002` — только форматирование, без изменения схемы.

## Критерии приёмки

1. Given `backend/`, When `ruff check .` и `ruff format --check .`, Then exit code 0.
2. Given роли teacher и student, When GET `/api/round`, `/api/topics`, `/api/topics/available`, `/api/me/preferences`,
   Then коды ответов совпадают с `feature/backend-rbac-01` (сравнение до/после).
3. Given тестовая PostgreSQL, When `python -m pytest -q`, Then регрессий нет относительно исходной ветки.
4. Given diff, When проверяю миграции, Then схема не изменилась.

## Границы: чего НЕ делать

- Не исправлять находки bandit (отдельная задача) и не ослаблять правила ruff, кроме объявления зависимостей FastAPI.
- Не коммитить в `main`, не пушить без согласования.

## Оценка размера

~200 строк форматирования и исправлений, ~5 строк конфигурации.
