# COMPOSE-PROD-01: четыре сервиса в Compose и HTTPS через Caddy

**Автор:** Еремичев Олег  **Роль:** бэкенд-инженер  **Дата:** 19.12.2026
**Связано с:** базовый пакет DoD п. 4 и 8, «живой деплой hello» КТ1, `docker-compose.yml`, `README.md`

## Контекст

Стандарт требует четыре сервиса, которые поднимаются одной командой. Сейчас в `docker-compose.yml` только два:
`api` и `db`, причём `api` опубликован наружу на порту 8000. Фронтенд запускается отдельно через `npm run dev`,
поэтому продукт нельзя показать целиком одной командой, а база и API доступны из интернета напрямую.

Нужна схема: `Интернет → HTTPS 443 → proxy (Caddy) → /api/*, /health, /docs → api :8000 → db`, всё остальное —
на статику собранного фронтенда `web`. Наружу публикуются только 80 и 443 у прокси.

Работа ведётся в ветке `feature/compose-caddy-01` от `main`.

## Вход и выход

- **Вход:** `docker-compose.yml` с `db` и `api`, `backend/Dockerfile`, `frontend/` с `package.json`,
  `frontend/vite.config.js`, `.env.example`, `backend/scripts/init_env.py`, `README.md`.
- **Выход:**
  - `frontend/Dockerfile` — двухстадийная сборка статики;
  - `frontend/Caddyfile` — раздача статики с fallback на `index.html`;
  - `Caddyfile` в корне — маршрутизация и HTTPS;
  - обновлённый `docker-compose.yml` с сервисами `proxy`, `web`, `api`, `db`;
  - `DOMAIN` в `.env.example`, правки `vite.config.js` и `VITE_API_URL`, разделы в `README.md`.

## Требования

1. `web` собирается из `./frontend`: стадия `node:22` выполняет `npm ci && npm run build`, финальная стадия —
   лёгкий веб-сервер со статикой. Node в финальный образ не попадает, Vite в продакшене не используется.
2. Для SPA все неизвестные пути отдают `index.html`, чтобы `vue-router` работал при обновлении страницы.
3. `proxy` — Caddy с HTTPS. Запросы `/api/*`, `/health`, `/docs*`, `/openapi.json` уходят на `api:8000`,
   всё остальное — на `web`. Для домена из `DOMAIN` Caddy сам получает и продлевает сертификат Let's Encrypt,
   для `localhost` выпускает собственный самоподписанный. Сертификаты хранятся в томе `caddy_data`.
4. Наружу публикуются только порты 80 и 443 у `proxy`. У `api` убирается публикация `8000:8000`, `db` не
   публикуется. База и API из интернета напрямую недоступны.
5. `web` и `api` имеют healthcheck; `proxy` стартует после того, как оба стали здоровыми. Добавляются тома
   `caddy_data` и `caddy_config`.
6. В `.env.example` добавляется `DOMAIN` со значением `localhost`; `init_env.py` подставляет её сам, менять скрипт
   не требуется. `CORS_ORIGINS` в Compose соответствует домену стенда.
7. Фронтенд и API — один origin: `VITE_API_URL` в dev и prod равен `/api`, запросы идут относительным путём.
   В dev-режиме прокси Vite ведёт на `http://localhost:8000` (сейчас ошибочно на 8080).
8. Сборка фронтенда не содержит абсолютных адресов API: старый `https://api.yourdomain.com/api` не попадает
   в бандл, `VITE_API_URL` передаётся аргументом сборки.
9. `README.md`: запуск `python backend/scripts/init_env.py && docker compose up -d --build`, адрес `https://localhost`,
   предупреждение о самоподписанном сертификате, порядок деплоя на сервер (DNS-запись, `DOMAIN`, та же команда).

## Критерии приёмки

1. Given `docker-compose.yml`, When `docker compose config`, Then в конфигурации четыре сервиса `proxy`, `web`,
   `api`, `db`, и только у `proxy` опубликованы порты 80 и 443.
2. Given чистая машина с Docker, When `docker compose up -d --build`, Then все сервисы поднимаются, `curl -kfsS
   https://localhost/health` отвечает `200`.
3. Given поднятый стенд, When открываю `https://localhost/docs` и `/openapi.json`, Then Swagger UI и схема
   загружаются через прокси.
4. Given поднятый стенд, When открываю `https://localhost/` и обновляю страницу на `/results`, Then отдаётся
   приложение, а не 404.
5. Given HTTP-запрос на порт 80, When открываю адрес, Then происходит перенаправление на HTTPS.
6. Given перезапуск `proxy`, When контейнер стартует снова, Then сертификаты читаются из `caddy_data` и не
   выпускаются заново.
7. Given собранный фронтенд, When ищу абсолютные адреса API, Then в бандле только относительный `/api`.
8. Given dev-режим, When запускаю `npm run dev` и обращаюсь к `/api`, Then запрос доходит до API на порту 8000.
9. Given репозиторий, When проверяю diff, Then секретов и сгенерированных сертификатов в нём нет.

## Границы: чего НЕ делать

- Не менять бизнес-логику, модели, миграции и эндпоинты бэкенда.
- Не менять workflow CI и не добавлять смоук-тест Compose: это отдельная задача.
- Не добавлять зависимости фронтенду и не переводить сборку на другой сборщик.
- Не коммитить, не пушить и не сливать без согласования.

## Как проверю

```bash
docker compose config
docker compose up -d --build
curl -kfsS https://localhost/health
curl -kfsS https://localhost/openapi.json
docker compose ps
docker compose down -v
```

Проверка Caddyfile — `caddy adapt --config Caddyfile --adapter caddyfile`; фронтенд — `npm run lint && npm run build`
с последующим поиском абсолютных адресов API в `dist`.

## Оценка размера

~50 строк compose, ~25 строк Dockerfile, ~35 строк обоих Caddyfile, ~15 строк конфигурации окружения,
~25 строк README.
