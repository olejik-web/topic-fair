# BACKEND-CI-01: CI и статический анализ бэкенда

**Автор:** Еремичев Олег  **Роль:** бэкенд-инженер  **Дата:** 17.12.2026
**Связано с:** DoD п. 5–6, `docs/architecture-decisions.md`, `docs/checklists/backend-teamlead-checklist.md`

## Контекст

Backend на FastAPI и PostgreSQL уже создан, есть миграции Alembic и pytest. Backend CI отсутствует.
Работа выполняется параллельно с RBAC-01 в отдельной ветке `feature/backend-ci-01`
и отдельном Git worktree от актуальной удалённой ветки `feature/backend-rbac-01`.

## Вход и выход

- **Вход:** `backend/requirements.txt`, `backend/pyproject.toml`, миграции, существующие тесты.
- **Выход:** `.github/workflows/backend-ci.yml` с тремя независимыми jobs:
  - `backend-tests` — Python 3.12, временная PostgreSQL 16, `alembic upgrade head`, полный `python -m pytest -q`;
  - `backend-lint` — `ruff check .` из `backend`;
  - `backend-sast` — `bandit -r app migrations` из `backend`.

## Критерии приёмки

1. Given push или pull request, When GitHub Actions, Then запускаются все три jobs.
2. Given пустая тестовая БД CI, When выполняются миграции, Then `alembic upgrade head` проходит до pytest. `DATABASE_URL` указывает только на выделенный PostgreSQL, `JWT_SECRET` — случайный тестовый секрет ≥32 символов.
3. Given backend, When запускаются pytest, Ruff и Bandit, Then видны результаты проверок; ненулевой exit code приводит к failed, найденные дефекты не скрываются.
4. Given diff ветки, When проверяю изменения, Then RBAC, модели, миграции, существующие тесты и frontend не изменены.
5. Given доступ к Actions, When проверяю запуск workflow, Then фиксируются фактические статусы jobs. При отсутствии разрешения на push запуск отмечается как BLOCKED.

## Границы: чего НЕ делать

- Не исправлять приложение и тесты ради зелёного CI, не менять конфигурацию Ruff, не использовать `continue-on-error`, `|| true`, пропуск проверок.
- Менять только новый workflow и при необходимости отдельный файл зависимостей CI. Не трогать production Compose, зависимости приложения и frontend workflow.
- Не использовать рабочую БД и секреты, не выводить секрет в логи. Права workflow — `contents: read`.
- Не менять правила веток, не пушить без согласования и не сливать в main.

## Как проверю

Проверка YAML (actionlint при доступности), запуск GitHub Actions на отдельной ветке после разрешения,
проверка diff и логов. Зафиксировать версии CI-инструментов, команды, exit codes и выявленные дефекты.
Если исходный backend падает, CI обязан показать красный статус; зелёный CI подтверждается только реальным прогоном.
Настройка обязательных checks в ruleset — отдельное действие владельца после интеграции.

## Оценка размера

~80–120 строк workflow, при необходимости отдельный короткий файл зависимостей CI.
