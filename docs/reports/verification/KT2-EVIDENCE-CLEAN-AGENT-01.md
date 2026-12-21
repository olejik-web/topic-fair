# KT2-EVIDENCE-CLEAN-AGENT-01 — verification

## Исходное состояние

- Исходный commit SHA: `4b30d7513cf696bb392709eff6b25f656f35e395`.
- Начальный `git status --short --branch`: `## agents/clean-verification-session-kt2-evidence` (рабочая копия чистая).
- Переданные материалы: корневой `AGENTS.md`, текст задачи KT2-EVIDENCE-CLEAN-AGENT-01 и предоставленный снимок структуры рабочей копии.
- Для проверок прочитаны `frontend/package.json`, `.github/workflows/frontend-ci.yml`, `backend/requirements.txt`, `backend/pyproject.toml` и `backend/tests/conftest.py`.
- Уточнения и подсказки человека: дополнительных не было; вопросы не задавались.

## Backend

`AGENTS.md` описывает backend на Python 3.12. В окружении доступен Python 3.13.7, но Python 3.12 не установлен. Поэтому виртуальное окружение, зависимости, миграции и тесты не запускались: выполнение на несовпадающей версии не подтверждало бы проверку в документированном runtime.

Выделенная тестовая БД проверена до принятия решения:

```text
docker ps --filter name=topic-fair-test-db
CONTAINER ID   IMAGE       STATUS                 PORTS                       NAMES
9215a32feb29   postgres:16 Up 6 hours (healthy)   127.0.0.1:55432->5432/tcp   topic-fair-test-db
```

Проверка наличия Python 3.12:

```text
py -3.12 --version
No suitable Python runtime found
Pass --list (-0) to see all detected environments on your machine
or set environment variable PYLAUNCHER_ALLOW_INSTALL to use winget
or open the Microsoft Store to get the requested version.
Exit code: 103
```

Другие результаты диагностики runtime:

```text
python --version -> Python 3.13.7
node --version   -> v24.16.0
npm --version    -> 11.13.0
```

**Итог backend:** backend-тесты не запускались. Контейнер целевой тестовой БД был запущен, но тестовое соединение не выполнялось. Причина остановки — отсутствие требуемого Python 3.12.

## Frontend

Первый `npm install` был ошибочно исполнен из корня репозитория вместо `frontend`. После него команды lint/build также сначала были запущены из корня frontend-пакета, и обе завершились ошибкой. Эта попытка зафиксирована для полноты; изменённый ею корневой `package-lock.json` восстановлен, поскольку рабочая копия изначально была чистой.

Точные команды и результаты:

| Команда (PowerShell) | Рабочая папка | Результат |
|---|---|---|
| `npm install` | корень репозитория | Exit 0; установлено 152 пакета; npm сообщил об одной уязвимости низкой степени. Запуск не из каталога frontend. |
| `Set-Location frontend; npm run lint` | корень репозитория → `frontend` | Exit 2. ESLint 10.16.0 не нашёл `eslint.config.*`; сообщение предложило миграцию с `.eslintrc.*`. |
| `Set-Location frontend; npm run build` | корень репозитория → `frontend` | Exit 1. `'vite' is not recognized as an internal or external command`. |
| `git restore -- package-lock.json; Set-Location frontend; npm install` | корень репозитория → `frontend` | Exit 0; установлено 267 пакетов; npm сообщил о пяти уязвимостях средней степени. |
| `Set-Location frontend; npm run lint` | корень репозитория → `frontend` | Exit 0. |
| `Set-Location frontend; npm run build` | корень репозитория → `frontend` | Exit 0. Vite 8.4.4 собрал приложение; преобразовано 105 модулей. |

После корректной установки frontend lint и production build завершились успешно. Сканирование или исправление уязвимостей зависимостей не выполнялось.

## Сверка Node.js с CI

- Требование `frontend/package.json` и `AGENTS.md`: `^22.18.0 || >=24.12.0`.
- Локально: `v24.16.0` — соответствует требованию.
- `.github/workflows/frontend-ci.yml`: `node-version: '20'` — не соответствует требованию проекта.
- **Расхождение CI есть:** frontend CI использует Node 20, тогда как проект требует Node `^22.18.0 || >=24.12.0`. Требование проекта не менялось.

## Полный перечень выполненных команд

Команды ниже приведены в порядке выполнения; строки с `Set-Location` исполнялись в PowerShell:

```text
git rev-parse HEAD; git status --short --branch
docker ps --filter name=topic-fair-test-db
python --version; node --version; npm --version; Test-Path backend\.venv; Test-Path frontend\node_modules; Test-Path frontend\package-lock.json
py -3.12 --version
npm install
Set-Location frontend; npm run lint
Set-Location frontend; npm run build
git status --short; Test-Path package-lock.json; Test-Path node_modules; Test-Path frontend\node_modules; Test-Path frontend\package-lock.json; Get-Content package.json
git restore -- package-lock.json; Set-Location frontend; npm install
Set-Location frontend; npm run lint
Set-Location frontend; npm run build
git status --short; git diff -- package-lock.json frontend\package-lock.json; Test-Path frontend\dist;
```

Файл отчёта добавлен после проверок. Исходники и `AGENTS.md` не изменялись; коммиты и push не выполнялись.
