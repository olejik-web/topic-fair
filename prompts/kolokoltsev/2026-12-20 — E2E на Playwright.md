# 2026-12-20 — E2E на Playwright (#51)

- Режим: агент
- Цель: E2E на Playwright
- Инструмент/модель: ChatGPT
- Связано с: задача #51
- Источники на входе: issue #51, playwright.config.js, e2e/*,
  .env.e2e, .github/workflows/frontend-ci.yml, results.py
- Как проверил: вручную прогнал каждый сценарий по отдельности
  (01-publish, 02-preferences, 03-result, smoke — 1 passed);
  с workers: 1 и чистой БД — 4 passed; по зелёному CI на PR
- Результат: принято с правками; PR merged

## Промпт (суть)
E2E-прогон Playwright по сценарию «преподаватель публикует темы → студент
выбирает и сохраняет предпочтения → раунд закрыт через admin API → студент
видит результат с объяснением». Требования: повторные прогоны не ломают
состояние; изолированная БД; данные — через API; пароли — из env/Secrets;
Playwright в Frontend CI.

## Что получил
`playwright.config.js`, `e2e/*` (`01-publish`, `02-preferences`,
`03-result`, `smoke`, `fixtures`, `global-setup`, `global-teardown`),
`.env.e2e`; CI job `e2e` с `postgres:16` (`e2e_db`), `alembic upgrade head`,
`uvicorn`, Vite, `npx playwright install --with-deps chromium`,
артефакты при падении.

## Уточнения / что пришлось править руками
- регистр: `testDir: './e2e'` vs папка `E2E` — переименовал `E2E → e2e`
  (git mv), иначе на Linux CI `No tests found`;
- `resetDb()` через `pg` (порядок FK: `allocation_results →
  preference_changes → student_preferences → topics` + деактивация
  раундов) — иначе `409 active_round_exists`;
- `workers: 1`, `fullyParallel: false` — 4 workers параллелили зависимые
  `01 → 02 → 03`;
- Vitest подхватывал `E2E/*.spec.js` → `Playwright Test did not expect
  test()`; задал `include: ['tests/**/*.spec.js']` +
  `exclude: ['E2E/**', 'e2e/**']`;
- закрытие раунда — `PATCH /api/admin/rounds/{id}` с прошедшим `deadline`
  (по `results.py`: проверка `datetime.now(UTC) < round_obj.deadline`);
- ручная проверка: по отдельности `01-publish`/`02-preferences`/
  `03-result`/`smoke` — 1 passed; с `workers: 1` и чистой БД — 4 passed.
