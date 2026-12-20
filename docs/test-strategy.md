# Стратегия тестирования

**Проверено:** 2026-12-19; **снимок `main`:** `4b30d7513cf696bb392709eff6b25f656f35e395`

Это карта имеющихся проверок и границ доказательств, а не утверждение, что все проверки прошли на этом снимке. Основные источники: [backend CI](../.github/workflows/backend-ci.yml), [frontend CI](../.github/workflows/frontend-ci.yml), [backend tests](../backend/tests/) и [frontend package scripts](../frontend/package.json).

## Автоматические проверки

| Уровень | Что проверяет | Основные тесты / команда |
|---|---|---|
| Unit, алгоритм | Распределение, квоты, воспроизводимость и качество решения | [`test_allocation.py`](../backend/tests/test_allocation.py): прямые тесты сервиса, 300 случайных случаев и 150 небольших случаев со сравнением с перебором |
| API + PostgreSQL | Получение результата, отложенный запуск после дедлайна, сохранение результата и повторные запросы | [`test_allocation_api.py`](../backend/tests/test_allocation_api.py); endpoint реализован в [`results.py`](../backend/app/routers/results.py), запуск — в [`allocation_run.py`](../backend/app/services/allocation_run.py) |
| API + PostgreSQL | Права, владение темами, предпочтения, недопустимые изменения и конкурентные операции | [`test_rbac_business_api.py`](../backend/tests/test_rbac_business_api.py) |
| API + PostgreSQL | Управление раундами и административные сценарии | [`test_round_admin.py`](../backend/tests/test_round_admin.py) |
| Auth / RBAC | Регистрация и вход, защита auth-сценариев и проверка политик доступа | [`test_auth.py`](../backend/tests/test_auth.py), [`test_auth_hardening.py`](../backend/tests/test_auth_hardening.py), [`test_rbac_policy.py`](../backend/tests/test_rbac_policy.py) |
| Прочее backend | Health endpoint и скрипт инициализации окружения | [`test_health.py`](../backend/tests/test_health.py), [`test_init_env.py`](../backend/tests/test_init_env.py) |
| Frontend | Статический анализ и production build | Workflow запускает `npm run lint` и `npm run build`; автоматические browser/unit-тесты в этом workflow не запускаются |

### Backend CI и локальный запуск

Backend workflow поднимает PostgreSQL 16, применяет `alembic upgrade head`, запускает pytest для `backend/tests/`, Ruff и отдельную задачу Bandit. Workflow запускается для backend-изменений и вручную через `workflow_dispatch`; документальные изменения сами по себе не подтверждают запуск CI или успешные проверки.

Локальная конфигурация тестов по умолчанию использует `localhost:55432`, как указано в [`conftest.py`](../backend/tests/conftest.py). Фикстура `db_session` создаёт и удаляет таблицы. Переменная `DATABASE_URL` процесса может переопределить значение по умолчанию, поэтому перед запуском необходимо убедиться, что подключение ведёт только к выделенной тестовой БД `topic-fair-test-db`, а не к БД приложения или Docker Compose. Не запускать тесты на БД с нужными данными.

Для локального запуска следовать инструкциям [`AGENTS.md`](../AGENTS.md): сначала проверить тестовый контейнер, задать тестовый `DATABASE_URL`, применить миграции и запускать pytest только на тестовой БД. Для документационного изменения тесты не запускались.

### Frontend CI

Workflow выполняет `npm ci`, lint и build при изменениях в `frontend/**`. Это проверяет статический анализ и сборку, но не поведение UI в браузере. В workflow задан Node 20, тогда как [`package.json`](../frontend/package.json) требует `^22.18.0 || >=24.12.0`; это несоответствие окружений следует учитывать при оценке воспроизводимости.

## Сквозная проверка и ограничения доказательств

- Автоматического browser E2E-набора в frontend workflow нет; наличие backend API-тестов не доказывает прохождение пользовательского сценария в браузере.
- На снимке `4b30d7513cf696bb392709eff6b25f656f35e395` ручная проверка UI не дошла до получения результата: публикация темы завершилась HTTP 422 из-за отправки `candidatePrefs` вместо ожидаемого `candidate_prefs`. Поэтому полный сценарий преподаватель → предпочтения студента → результат нельзя считать пройденным.
- Наличие job Bandit в workflow подтверждено; успешный результат конкретного запуска и статус устранения его находок здесь не подтверждаются.
- Настройки branch protection, обязательность CI-checks и работа публичного развертывания в рамках этой сверки не проверялись.

## Риски и соответствующие проверки

| Риск / инвариант | Где проверяется | Граница проверки |
|---|---|---|
| Квоты тем соблюдаются, результат воспроизводим для одинаковых входных данных | [`test_allocation.py`](../backend/tests/test_allocation.py) | Unit-тесты алгоритма не проверяют полноценный UI-путь |
| Решение не содержит блокирующих пар и сравнимо с оптимумом для небольших случаев | [`test_allocation.py`](../backend/tests/test_allocation.py) | Перебор ограничен небольшими тестовыми экземплярами |
| Распределение запускается после дедлайна и повторный запрос использует сохранённый результат | [`test_allocation_api.py`](../backend/tests/test_allocation_api.py) | Backend API/DB-проверка; не является browser E2E |
| Сохраняется максимум один результат на студента и раунд | Модель/миграции [`0003`](../backend/migrations/versions/0003_allocation_api.py), тесты [`test_allocation_api.py`](../backend/tests/test_allocation_api.py) | Ограничение БД и API-тесты не подтверждают корректность клиентского payload |
| Активен максимум один раунд | Частичный индекс в миграции [`0004`](../backend/migrations/versions/0004_single_active_round.py), [`test_round_admin.py`](../backend/tests/test_round_admin.py) | CI проверяет применение миграции на чистой PostgreSQL; поведение при конфликтующих существующих данных — отдельный сценарий миграции |
| API соблюдает роли и границы доступа | [`test_rbac_policy.py`](../backend/tests/test_rbac_policy.py), [`test_rbac_business_api.py`](../backend/tests/test_rbac_business_api.py) | Эти проверки не заменяют ручную проверку интерфейса для каждой роли |
| Фронтенд соответствует контракту API | Backend API-тесты и frontend lint/build | Не покрыто browser E2E; известное несовпадение `candidatePrefs`/`candidate_prefs` блокировало ручной сценарий на указанном SHA |
