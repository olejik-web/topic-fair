# Модель данных

**Проверено:** 2026-12-19; **снимок `main`:** `4b30d7513cf696bb392709eff6b25f656f35e395`

Описание сверено с [SQLAlchemy-моделями](../backend/app/models.py) и миграциями [0001](../backend/migrations/versions/0001_auth.py), [0002](../backend/migrations/versions/0002_round_topic_preferences.py), [0003](../backend/migrations/versions/0003_allocation_api.py) и [0004](../backend/migrations/versions/0004_single_active_round.py). Миграции — источник истины о физической схеме.

## Сущности и связи

```mermaid
erDiagram
    users ||--o{ topics : "создает"
    rounds ||--o{ topics : "содержит"
    users ||--o{ student_preferences : "составляет"
    rounds ||--o{ student_preferences : "принимает"
    topics ||--o{ student_preferences : "выбирается"
    users ||--o{ preference_changes : "изменяет"
    rounds ||--o{ preference_changes : "фиксирует"
    rounds ||--o{ allocation_results : "сохраняет"
    users ||--o{ allocation_results : "получает"
    topics o|--o{ allocation_results : "назначается"
```

`allocation_results.topic_id` допускает `NULL`: это сохраненное неназначение, а не отсутствие строки результата. Состояние `assigned`/`unassigned` вычисляется API и отдельно в БД не хранится.

## Таблицы

### `users`

| Поле | Тип | Ограничения / назначение |
|---|---|---|
| `id` | UUID | Первичный ключ |
| `email` | `VARCHAR(255)` | Обязательное; уникальность без учета регистра обеспечена индексом по `lower(email)` |
| `password_hash` | `VARCHAR(255)` | Обязательное; хранится хеш пароля |
| `full_name` | `VARCHAR(255)` | Обязательное |
| `role` | PostgreSQL enum `user_role` | `student`, `teacher` или `admin` |
| `is_active` | `BOOLEAN` | Обязательное, по умолчанию `true` |
| `created_at` | `TIMESTAMPTZ` | Обязательное, по умолчанию текущее время |

### `rounds`

| Поле | Тип | Ограничения / назначение |
|---|---|---|
| `id` | UUID | Первичный ключ |
| `status` | `VARCHAR(20)` | Обязательное; строковый статус раунда |
| `is_active` | `BOOLEAN` | Обязательное, по умолчанию `true` |
| `deadline` | `TIMESTAMPTZ` | Обязательное |
| `seed` | `VARCHAR(64)` | Обязательное; генерируется сервером и используется при распределении |
| `allocation_run_at` | `TIMESTAMPTZ` | Nullable; время однократного запуска распределения |
| `created_at` | `TIMESTAMPTZ` | Обязательное, по умолчанию текущее время |

### `topics`

| Поле | Тип | Ограничения / назначение |
|---|---|---|
| `id` | UUID | Первичный ключ |
| `round_id` | UUID | Обязательный внешний ключ на `rounds.id` |
| `owner_id` | UUID | Обязательный внешний ключ на `users.id` |
| `title` | `VARCHAR(500)` | Обязательное |
| `slots` | `INTEGER` | Обязательное, строго больше нуля |
| `candidate_prefs` | `JSONB` | Nullable; настройки/список предпочтений кандидатов, не внешний ключ |
| `created_at` | `TIMESTAMPTZ` | Обязательное, по умолчанию текущее время |

### `student_preferences`

| Поле | Тип | Ограничения / назначение |
|---|---|---|
| `id` | UUID | Первичный ключ |
| `user_id` | UUID | Обязательный внешний ключ на `users.id` |
| `round_id` | UUID | Обязательный внешний ключ на `rounds.id` |
| `topic_id` | UUID | Обязательный внешний ключ на `topics.id` |
| `rank` | `INTEGER` | Обязательный, строго больше нуля |
| `updated_at` | `TIMESTAMPTZ` | Обязательное, по умолчанию текущее время |

Для одной пары `(user_id, round_id)` значения `rank` и `topic_id` уникальны: студент не может поставить одинаковый ранг двум темам или выбрать одну тему дважды.

### `preference_changes`

| Поле | Тип | Ограничения / назначение |
|---|---|---|
| `id` | UUID | Первичный ключ |
| `user_id` | UUID | Обязательный внешний ключ на `users.id` |
| `round_id` | UUID | Обязательный внешний ключ на `rounds.id` |
| `old_snapshot` | `JSONB` | Nullable; предыдущее состояние списка |
| `new_snapshot` | `JSONB` | Nullable; новое состояние списка |
| `changed_at` | `TIMESTAMPTZ` | Обязательное, по умолчанию текущее время |

### `allocation_results`

| Поле | Тип | Ограничения / назначение |
|---|---|---|
| `id` | UUID | Первичный ключ |
| `round_id` | UUID | Обязательный внешний ключ на `rounds.id` |
| `user_id` | UUID | Обязательный внешний ключ на `users.id` |
| `topic_id` | UUID | Nullable; внешний ключ на `topics.id`, `NULL` означает неназначение |
| `rank_received` | `INTEGER` | Nullable; если задан, строго больше нуля |
| `explanations` | `JSONB` | Обязательное, по умолчанию пустой массив; объяснения результата |
| `created_at` | `TIMESTAMPTZ` | Обязательное, по умолчанию текущее время |

Для пары `(round_id, user_id)` допускается не более одной строки результата.

## Ключевые индексы и ограничения

| Объект | Гарантия |
|---|---|
| `uq_users_email` | Email уникален без учета регистра (`lower(email)`) |
| `uq_student_prefs_user_round_rank` | У студента в раунде нет повторяющихся рангов |
| `uq_student_prefs_user_round_topic` | У студента в раунде нет повторяющихся тем |
| `uq_allocation_results_round_user` | Не более одного результата на студента в раунде |
| `ck_topics_slots_positive` | Квота темы больше нуля |
| `ck_student_prefs_rank_positive` | Ранг предпочтения больше нуля |
| `ck_allocation_results_rank_positive` | Полученный ранг больше нуля либо `NULL` |
| `uq_rounds_single_active` | Частичный уникальный индекс по `is_active`, только для строк `is_active IS TRUE`; допускается не более одного активного раунда |

Миграция 0004 создаёт частичный индекс `uq_rounds_single_active`; если в существующих данных несколько активных раундов, миграция не сможет примениться до устранения конфликта.

## Поведение, связанное с моделью

- Предпочтения записываются вместе с записью об изменении в одной транзакции; детали API — в [preferences router](../backend/app/routers/preferences.py).
- [GET `/api/me/result`](../backend/app/routers/results.py) после дедлайна запускает распределение при первом запросе. [Сервис запуска](../backend/app/services/allocation_run.py) блокирует строку раунда, сохраняет `allocation_results` и устанавливает `allocation_run_at`; повторный запрос возвращает сохраненный результат.
- Студент без сохраненных предпочтений не получает строку в `allocation_results`; API возвращает `404 no_participation`. До дедлайна распределение не запускается.
- `seed` принадлежит серверу: клиент не задает его при создании раунда.

## История миграций

| Ревизия | Изменение |
|---|---|
| `0001_auth` | Пользователи и enum роли |
| `0002_round_topic_preferences` | Раунды, темы, предпочтения студентов и журнал изменений |
| `0003_allocation_api` | Seed и отметка запуска на раунде, сохраненные результаты распределения |
| `0004_single_active_round` | Частичный уникальный индекс для единственного активного раунда |
