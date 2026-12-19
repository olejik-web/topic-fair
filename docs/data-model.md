# Модель данных: Ярмарка тем

Модель хранит пользователей, раунды распределения, темы преподавателей, ранжированные предпочтения студентов и историю их изменений. Ядро алгоритма распределения в этой версии работает с входными данными независимо от БД; сохранение результатов и зерна жеребьёвки в схеме пока не предусмотрено.

## История изменений

| Дата | Автор | Изменения |
|---|---|---|
| 18.12.2026 | Еремичев Олег | Черновик v1 по миграциям Alembic `0001` и `0002` ветки `feature/backend-rbac-01` |

## Логическая модель

```mermaid
erDiagram
    Пользователь ||--o{ Тема : "публикует"
    Раунд ||--o{ Тема : "содержит"
    Пользователь ||--o{ Предпочтение : "задаёт"
    Раунд ||--o{ Предпочтение : "собирает"
    Тема ||--o{ Предпочтение : "выбирается"
    Пользователь ||--o{ ИзменениеПредпочтений : "изменяет"
    Раунд ||--o{ ИзменениеПредпочтений : "фиксирует"
```

| Сущность | Термин BRD | Таблица |
|---|---|---|
| Пользователь | Роль пользователя | users |
| Раунд | Раунд | rounds |
| Тема | Тема | topics |
| Предпочтение | Список предпочтений студента | student_preferences |
| Изменение предпочтений | Журнал изменения списка | preference_changes |

## Физическая модель и ER-диаграмма

```mermaid
erDiagram
    users ||--o{ topics : owner_id
    rounds ||--o{ topics : round_id
    users ||--o{ student_preferences : user_id
    rounds ||--o{ student_preferences : round_id
    topics ||--o{ student_preferences : topic_id
    users ||--o{ preference_changes : user_id
    rounds ||--o{ preference_changes : round_id
    users {
        uuid id PK
        varchar email UK
        varchar password_hash
        varchar full_name
        user_role role
        boolean is_active
        timestamptz created_at
    }
    rounds {
        uuid id PK
        timestamptz deadline
        varchar status
        boolean is_active
        timestamptz created_at
    }
    topics {
        uuid id PK
        varchar title
        integer slots
        uuid owner_id FK
        uuid round_id FK
        jsonb candidate_prefs "O"
        timestamptz created_at
    }
    student_preferences {
        uuid id PK
        uuid user_id FK
        uuid round_id FK
        uuid topic_id FK
        integer rank
        timestamptz updated_at
    }
    preference_changes {
        uuid id PK
        uuid user_id FK
        uuid round_id FK
        jsonb old_snapshot "O"
        jsonb new_snapshot "O"
        timestamptz changed_at
    }
```

## Связи между таблицами

| Поле | → Таблица | Смысл |
|---|---|---|
| topics.owner_id | users | Преподаватель, опубликовавший тему |
| topics.round_id | rounds | Раунд, к которому относится тема |
| student_preferences.user_id | users | Студент, задавший предпочтение |
| student_preferences.round_id | rounds | Раунд, для которого задано предпочтение |
| student_preferences.topic_id | topics | Выбранная тема |
| preference_changes.user_id | users | Автор изменения списка |
| preference_changes.round_id | rounds | Раунд изменённого списка |

## DBML

```dbml
Enum user_role {
  student
  teacher
  admin
}

Table users {
  id uuid [pk, not null, default: `gen_random_uuid()`]
  email varchar(255) [not null]
  password_hash varchar(255) [not null]
  full_name varchar(255) [not null]
  role user_role [not null]
  is_active boolean [not null, default: true]
  created_at timestamptz [not null, default: `now()`]
  indexes { (lower(email)) [unique, name: 'uq_users_email'] }
}

Table rounds {
  id uuid [pk, not null, default: `gen_random_uuid()`]
  deadline timestamptz [not null]
  status varchar(20) [not null, default: 'open']
  is_active boolean [not null, default: true]
  created_at timestamptz [not null, default: `now()`]
  indexes { (is_active) [name: 'ix_rounds_active'] }
}

Table topics {
  id uuid [pk, not null, default: `gen_random_uuid()`]
  title varchar(500) [not null]
  slots integer [not null]
  owner_id uuid [not null, ref: > users.id]
  round_id uuid [not null, ref: > rounds.id]
  candidate_prefs jsonb
  created_at timestamptz [not null, default: `now()`]
  checks { `slots > 0` [name: 'ck_topics_slots_positive'] }
  indexes { (owner_id) [name: 'ix_topics_owner'] (round_id) [name: 'ix_topics_round'] }
}

Table student_preferences {
  id uuid [pk, not null, default: `gen_random_uuid()`]
  user_id uuid [not null, ref: > users.id]
  round_id uuid [not null, ref: > rounds.id]
  topic_id uuid [not null, ref: > topics.id]
  rank integer [not null]
  updated_at timestamptz [not null, default: `now()`]
  checks { `rank > 0` [name: 'ck_student_prefs_rank_positive'] }
  indexes {
    (user_id, round_id) [name: 'ix_student_prefs_user']
    (user_id, round_id, rank) [unique, name: 'uq_student_prefs_user_round_rank']
    (user_id, round_id, topic_id) [unique, name: 'uq_student_prefs_user_round_topic']
  }
}

Table preference_changes {
  id uuid [pk, not null, default: `gen_random_uuid()`]
  user_id uuid [not null, ref: > users.id]
  round_id uuid [not null, ref: > rounds.id]
  old_snapshot jsonb
  new_snapshot jsonb
  changed_at timestamptz [not null, default: `now()`]
  indexes { (user_id, round_id) [name: 'ix_pref_changes_user'] }
}
```

## Ограничения и примечания

| Таблица | CHECK / UNIQUE | Индексы и назначение |
|---|---|---|
| users | `uq_users_email`: уникальность `lower(email)` | уникальный функциональный индекс |
| rounds | — | `ix_rounds_active` для поиска активного раунда |
| topics | `ck_topics_slots_positive`: квота больше нуля | `ix_topics_owner`, `ix_topics_round` |
| student_preferences | `ck_student_prefs_rank_positive`; уникальные тема и ранг в списке студента раунда | `ix_student_prefs_user` |
| preference_changes | — | `ix_pref_changes_user` для журнала пользователя в раунде |

`candidate_prefs` хранит необязательный упорядоченный список идентификаторов кандидатов преподавателя. `old_snapshot` и `new_snapshot` допускают `NULL`; приложение записывает снимки последовательности идентификаторов при фактическом изменении.

## Перечисления

| Перечисление | Значения | Назначение |
|---|---|---|
| user_role | `student`, `teacher`, `admin` | Роль пользователя |

## Границы версии

Модель отражает ревизии `0001` и `0002`; в `topic-fair-worktree-integration` также остаются ровно эти две миграции. Слияние `feature/allocation-core-01` не добавило миграций или таблиц: согласно `docs/backend.md` интеграционной ветки, ядро работает как чистая функция вне БД и API. Хранение жеребьёвочного seed, итоговых назначений и объяснений потребует отдельного решения: сейчас API `GET /api/me/result` и соответствующей таблицы результата нет.
