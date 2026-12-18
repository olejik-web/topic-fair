# 18.12 – RUFF-CLEANUP-01

- **Режим:** агент
- **Цель:** код, CI
- **Инструмент/модель:** Claude (Opus 5.5), агентный режим; исходные правки ruff подготовлены другим агентом в
  рабочем дереве `feature/jwt-config-02`
- **Связано с:** BACKEND-CI-01, PR #33
- **Спецификация:** `specs/ruff-cleanup-01.md`
- **Источники на входе:** результаты Backend CI run 50362345467, незакоммиченные ruff-правки из `feature/jwt-config-02`,
  backend/pyproject.toml, backend/requirements-ci.txt
- **Как проверил:** `ruff check .` — All checks passed; `ruff format --check .` — 26 files already formatted.
  Сравнение кодов ответов бизнес-маршрутов для teacher и student на заглушке БД: исходная `feature/backend-rbac-01`
  и эта ветка совпадают (404/200/403/403 и 404/403/200/200), версия с переписанной лямбдой давала 500 на всех.
  Тесты без PostgreSQL: 66 passed, 21 падают только на подключении к БД. Полный прогон на тестовой PostgreSQL
  (`topic-fair-tests.bat`, 18.12, 22:50): 87 passed, 0 failed; в составе INTEGRATION-01 (23:21) — 601 passed.
- **Результат:** ruff-правки перенесены на `feature/backend-rbac-01`; шесть зависимостей RBAC возвращены к рабочей
  форме, B008 для FastAPI закрыт `extend-immutable-calls`; pre-commit с ruff v0.17.7.

## Промпт

Ревью ruff-правок в `feature/jwt-config-02` выявило, что исправление B008 ломает проверку прав (500 на всех
бизнес-маршрутах). Разнеси правки: ruff — в отдельную ветку `chore/ruff-cleanup-01` от `feature/backend-rbac-01`
с правильным исправлением B008 через настройку ruff, `.pre-commit-config.yaml` с версией ruff как в CI,
спецификация и промпт. Цель — зелёный backend-lint в PR #33 без изменения поведения.
