# Отчёт INTEGRATION-01 — сводная ветка бэкенда

- **Ветка:** `integration/backend-consolidation-01`, ответвлена от `origin/main` (`903f146`)
- **Дата:** 18.12.2026
- **Исполнитель:** Claude (Opus 5.5), агентный режим, по поручению Еремичева О.
- **Спецификация:** [`specs/integration-01.md`](../../specs/integration-01.md)
- **Вердикт:** **READY** для бэкенда, с замечаниями ниже. Независимого ревью ещё не было: сливал тот же
  исполнитель, который готовил большинство веток.

## Включённые ветки

Все ветки влиты обычными merge-коммитами (`--no-ff`), без squash и cherry-pick, в таком порядке:

| # | Ветка | HEAD | Конфликты |
|---|---|---|---|
| 1 | `feature/backend-rbac-01` | `db79bd9` | нет |
| 2 | `feature/jwt-config-02` | `c5f7a80` | нет |
| 3 | `feature/rbac-jwt-tests-01` | `b991d24` | нет |
| 4 | `feature/allocation-core-01` | `44fe2c4` | `docs/backend.md` |
| 5 | `chore/ruff-cleanup-01` | `3d16721` | нет |
| 6 | `docs/adr-0002-deepseek-harness` | `e2afb1d` | нет |

`feature/frontend-ci-workflow-path` (`450272e`) не вливалась: тот же workflow уже вошёл через ветку 1
(коммит `39dfc2a`). Каждый HEAD из таблицы — предок сводной ветки (`git merge-base --is-ancestor`).

**Как разрешён конфликт в `docs/backend.md`.** Сохранены обе части. В структуре каталога есть и
`services/allocation.py`, и `scripts/init_env.py`; в списке перечислены тесты обеих веток. Раздел о ядре
распределения стал разделом 13, «Что ещё не сделано» — разделом 14. Строку о профильной задаче взяли из
allocation-core-01. Строку «бизнес-логика тем не реализована» убрали: эта логика уже реализована в rbac-01.

**Исправление после слияния.** Три демо-пароля в `migrations/versions/0001_auth.py` помечены
`# nosec B105`. Это синтетические учётные записи для демо (BRD: данные только синтетические), а не
секреты. Остальной код не менялся.

## Проверки

| Проверка | Результат |
|---|---|
| Тесты на чистой PostgreSQL 16 (`alembic upgrade head` + `pytest`, `topic-fair-tests.bat`, 23:21) | **601 passed**, 0 failed |
| `ruff check .` / `ruff format --check .` | passed / 32 files already formatted |
| `pre-commit run --all-files` | ruff check Passed, ruff format Passed |
| `bandit -r app migrations` (как в CI) | без находок, код возврата 0 (после `nosec`; до правки было 3× B105 Low) |
| JWT требует `sub`, `exp`, `iat` | на месте (`app/security.py`) |
| RBAC-зависимости `Depends(lambda u=Depends(get_current_user): ...)` | все 6 на месте |

Число 601 сходится с ветками по отдельности: 87 тестов базовой линии и 15 тестов `init_env` (вместе 102,
jwt-config-02), 30 тестов защиты JWT и 469 тестов ядра распределения.

## Замечания, которые были до интеграции (не исправлялись)

- **Фронтенд** совпадает с `main`. Единственное отличие — неиспользуемый файл `frontend/src/ax/auth.js` из
  коммита `77fa20f` ветки rbac-01. Сборку и линтинг фронтенда в этой задаче не запускали; известные
  дефекты `main` остаются: повторное объявление `topicById` в `Preferences.vue`, в devDependencies нет
  ESLint, прокси Vite смотрит на порт 8080 вместо 8000. Черновики задач на них подготовлены для фронтендера.
- В GitHub Actions предупреждение о прекращении поддержки Node.js 20.
- В compose нет сервисов `web` и `proxy`, публичного деплоя нет — это задачи после КТ2.
- Окончания строк смешанные (CRLF и LF); исправление описано в `specs/lf-normalize-01.md` и
  запланировано после слияния в `main`.

## Что осталось сделать

1. Отправить ветки на GitHub и открыть PR `integration/backend-consolidation-01` → `main`.
2. Получить в PR зелёные `backend-tests`, `backend-lint` и `backend-sast`.
3. Провести независимое ревью (например, Codex) до слияния в `main`.
