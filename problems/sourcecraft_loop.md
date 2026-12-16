Зациклился я на своём же вызове `update_todo_list` (повторял его вместо команды) — это баг на моей стороне, окружение тут ни при чём. Отвечаю по делу: как проверить PostgreSQL для этого проекта. Все команды выполняются из корня репозитория `topic-fair`, если не указано иное.

## Важный факт про этот проект

В [`docker-compose.yml`](docker-compose.yml:1) у сервиса `db` **нет `ports:`** — порт 5432 наружу не публикуется. База доступна только внутри docker-сети. Поэтому с хоста `localhost:5432` не отвечает, и `pytest` с хоста падает с «Connection refused» — это ожидаемо, а не поломка.

## Шаг 1. Есть ли Docker

```bat
docker --version
docker compose version
```

Ожидаемо: печатаются версии. Если `'docker' is not recognized` — Docker не установлен/не в PATH, путь через compose недоступен.

## Шаг 2. Поднять БД и проверить её внутри контейнера

```bat
docker compose up -d db
docker compose ps
docker compose exec db psql -U app -d app -c "select version();"
docker compose exec db psql -U app -d app -c "select 1;"
```

Ожидаемо: сервис `db` в статусе running/healthy; в ответ на `select version()` — строка с **PostgreSQL 16**, на `select 1` — `1`.

## Шаг 3. Применены ли миграции и есть ли демо-данные

```bat
docker compose exec db psql -U app -d app -c "\dt"
docker compose exec db psql -U app -d app -c "select email, role from users order by role;"
```

Ожидаемо: таблицы `users` и `alembic_version`; три записи `student@example.com / teacher@example.com / admin@example.com`.

Если таблиц нет — миграции не применены:
```bat
docker compose up -d
docker compose run --rm api alembic upgrade head
```

## Шаг 4. Прогнать тесты (внутри контейнера, не с хоста)

```bat
docker compose run --rm api pytest -q
```

Ожидаемо: все тесты зелёные. Именно так обходится непроброшенный порт 5432.

## Альтернатива — локальный PostgreSQL (без Docker)

```bat
psql --version
powershell -NoProfile -Command "Get-Service *postgres*"
powershell -NoProfile -Command "Test-NetConnection localhost -Port 5432"
```

Если Postgres стоит локально и порт 5432 слушает — тогда:
```bat
cd backend
alembic upgrade head
pytest -q
```
(в этом случае `DATABASE_URL=postgresql+psycopg://app:app@localhost:5432/app` из `.env` указывает на локальную базу).

## Если хотите тестировать с хоста через Docker

Добавьте сервису `db` в [`docker-compose.yml`](docker-compose.yml:1) проброс порта:

```yaml
  db:
    ports:
      - "5432:5432"
```

Поднимите заново, после чего `Test-NetConnection localhost -Port 5432` → `True`, и `pytest -q` с хоста заработает.

## Что пришлите мне в ответ (4 пункта)

1. `docker --version`
2. `docker compose ps`
3. вывод `docker compose exec db psql -U app -d app -c "select email, role from users;"`
4. вывод `docker compose run --rm api pytest -q`

По этим четырём выводам я точно скажу, настроено ли окружение и что осталось доделать.