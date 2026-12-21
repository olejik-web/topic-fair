# Ярмарка тем

Сервис распределения студентов по темам курсовых и элективов без преимущества тому, кто
быстрее написал в личку. Преподаватели публикуют темы с квотами, студенты до общего дедлайна
расставляют темы по порядку, после дедлайна система строит распределение и объясняет результат.

Роли: студент, преподаватель, администратор раунда.

## Стек

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2, psycopg 3, Alembic, Pydantic 2, JWT + argon2, structlog
- **Frontend:** Vue 3, Vite, Pinia, vue-router, axios
- **БД:** PostgreSQL 16
- **Запуск:** Docker Compose

## Запуск одной командой

```bash
python backend/scripts/init_env.py   # Windows: py backend\scripts\init_env.py
docker compose up -d --build
curl -kfsS https://localhost/health
```

Поднимаются четыре сервиса: `proxy` (Caddy), `web` (собранный фронтенд), `api` и `db`.
Наружу опубликованы только порты 80 и 443 у `proxy`, поэтому база и API напрямую
из интернета недоступны. Продукт открывается на `https://localhost`, там же API:
`/api`, `/health`, `/docs`. `api` при старте применяет миграции.

Локально Caddy выпускает самоподписанный сертификат, поэтому браузер и `curl` предупреждают
о недоверенном сертификате: в браузере примите исключение, в `curl` используйте `-k`.

### Деплой на сервер

Production-запуск требует отдельный файл `.env.production` на сервере. Не запускайте production
с `.env.example`: в нём только локальные значения. Создайте VM Linux в VK Cloud, направьте A-запись
домена на публичный IP. В security group разрешите TCP 80/443; SSH ограничьте своим IP, PostgreSQL
не открывайте. Установите Docker Engine и Compose plugin.

```bash
cp .env.production.example .env.production
chmod 600 .env.production
```

Отредактируйте `.env.production`: задайте реальный `DOMAIN`, собственный `COMPOSE_PROJECT_NAME`,
`JWT_SECRET` и `POSTGRES_PASSWORD`. Для секретов используйте случайные строки не короче 32 символов
из букв и цифр; задайте `DATABASE_URL` с тем же паролем. `CORS_ORIGINS` должен содержать ровно
`https://ваш-домен`. Храните env-файл только на сервере. Запуск и проверка:

```bash
docker compose --env-file .env.production -f docker-compose.yml -f docker-compose.prod.yml config
docker compose --env-file .env.production -f docker-compose.yml -f docker-compose.prod.yml up -d --build
curl -fsS https://ваш-домен/health
docker compose --env-file .env.production -f docker-compose.yml -f docker-compose.prod.yml ps
```

Caddy получает и продлевает сертификат Let's Encrypt; убедитесь, что DNS уже указывает на VM и порты
80/443 доступны. Swagger (`/docs`) и OpenAPI (`/openapi.json`) доступны по HTTPS вместе с приложением.

Перед обновлением зафиксируйте текущую версию и сделайте backup. Получите конкретный тег/коммит,
проверьте diff и примените:

```bash
git checkout <тег-или-коммит>
docker compose --env-file .env.production -f docker-compose.yml -f docker-compose.prod.yml up -d --build
docker compose --env-file .env.production -f docker-compose.yml -f docker-compose.prod.yml logs --tail=200 api proxy
curl -fsS https://ваш-домен/health
```

Миграции Alembic выполняются при старте API. Следите за логами при первом запуске и обновлении.
Демо-аккаунты создаются миграциями и остаются доступными в production. Перед публичным запуском
смените им пароли или ограничьте доступ к сайту; известные пароли опубликованы в разделе ниже.

#### Резервное копирование и восстановление

Скрипт создаёт gzip-сжатый `pg_dump`, выставляет права каталога/файла и удаляет копии старше
`BACKUP_RETENTION_DAYS`. Настройте ежедневный запуск через systemd timer или cron от пользователя
с доступом к Docker. Каталог `BACKUP_DIR` должен быть на диске хоста вне контейнера; для отказа VM
копируйте зашифрованные backup-файлы во внешнее хранилище.

```bash
sudo install -d -m 700 /var/backups/topic-fair
sudo ENV_FILE=.env.production bash backend/scripts/backup_postgres.sh
```

Проверяйте восстановление на отдельной временной БД. Создайте пустую целевую БД и восстановите туда
дамп, не направляя команду на текущую production БД:

```bash
gzip -dc /var/backups/topic-fair/topic-fair-YYYYMMDDTHHMMSSZ.sql.gz \
  | docker compose --env-file .env.production -f docker-compose.yml -f docker-compose.prod.yml \
      exec -T db sh -c 'psql --username="$POSTGRES_USER" --dbname=restore_check'
```

Сначала создайте отдельную пустую БД `restore_check` в контейнере:

```bash
docker compose --env-file .env.production -f docker-compose.yml -f docker-compose.prod.yml \
  exec -T db sh -c 'createdb --username="$POSTGRES_USER" restore_check'
```

После импорта проверьте таблицы и число пользователей в `restore_check`. Для настоящего
восстановления остановите приложение и отдельно согласуйте целевую БД и точку восстановления,
чтобы случайно не затереть актуальные данные.

Проверяйте основной сценарий после деплоя: вход, просмотр тем, сохранение приоритетов и результат
распределения. Просмотр логов: `docker compose ... logs -f api proxy`.

### Инициализация окружения

`backend/scripts/init_env.py` готовит локальный `.env` в корне репозитория (нужен только Python 3, без зависимостей):

- если `.env` нет — создаёт его из `.env.example`;
- если `JWT_SECRET` не задан — генерирует случайный ключ модулем `secrets` под алгоритм `JWT_ALGORITHM`
  (по умолчанию HS256 — 32 байта);
- существующие значения в `.env` и переменные окружения не перезаписывает, недостающие переменные дописывает;
- повторный запуск ничего не меняет, поэтому `JWT_SECRET` сохраняется между перезапусками;
- значение секрета никуда не выводит.

`.env` исключён из Git. Без `JWT_SECRET` приложение не запускается: Docker Compose и настройки приложения
требуют его явно. Не копируйте секреты из документации и чужих `.env` — каждое окружение генерирует свой.

## Запуск для разработки

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Приложение читает корневой `.env` (созданный `init_env.py`) и при запуске из `backend/`.
Для запуска без Docker укажите в нём `DATABASE_URL` своей базы.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Dev-сервер Vite проксирует `/api` на `http://localhost:8000`.

## Запуск без базы данных (только интерфейс)

Полноценный вход требует PostgreSQL, но интерфейс можно открыть без БД:

```bash
cd frontend
npm install
npm run dev
```

Если бэкенд или БД недоступны, форма входа переходит в демо-режим: выберите роль
и нажмите «Демо-вход». Так можно кликать по экранам без поднятия сервисов.

Backend тоже стартует без БД: `GET /health` отвечает `200` (поле `db` будет `down`),
а `/docs` открывается. Но вход `POST /api/auth/login` без БД работать не будет.

## Демонстрационные учётные записи

Эти аккаунты предназначены для демонстрационной базы и также создаются при миграции production-БД.

| Роль | Email | Пароль |
|---|---|---|
| Студент | `student@example.com` | `student123` |
| Преподаватель | `teacher@example.com` | `teacher123` |
| Администратор раунда | `admin@example.com` | `admin123` |

Дополнительные демо-студенты для ввода предпочтений по ФИО:

| Email | Пароль | ФИО |
|---|---|---|
| `ivanov@example.com` | `ivanov123` | Иванов Иван Иванович |
| `petrova@example.com` | `petrova123` | Петрова Анна Сергеевна |
| `smirnov@example.com` | `smirnov123` | Смирнов Алексей Павлович |
| `kuznetsova@example.com` | `kuznetsova123` | Кузнецова Мария Дмитриевна |
| `sokolova@example.com` | `sokolova123` | Соколова Елена Олеговна |
| `eremicheva@example.com` | `eremicheva123` | Еремичева Диана Денисовна |

## Структура

```
backend/      приложение FastAPI, миграции, тесты
frontend/     приложение Vue, стор, роутер
docs/         BRD, прототип, чек-листы
specs/        спецификации задач
```
