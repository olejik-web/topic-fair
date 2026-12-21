# 19.12 – COMPOSE-PROD-01

- **Режим:** агент
- **Цель:** инфраструктура, деплой
- **Инструмент/модель:** Perplexity Computer (Computer-1), агентный режим
- **Связано с:** COMPOSE-PROD-01, базовый пакет DoD п. 4 и 8, деплой КТ1
- **Спецификация:** `specs/compose-prod-01.md`
- **Источники на входе:** `docker-compose.yml`, `backend/Dockerfile`, `frontend/package.json`,
  `frontend/.env.production`, `frontend/.env.development`, `frontend/vite.config.js`, `.env.example`,
  `backend/scripts/init_env.py`, `README.md`
- **Как проверил:** `docker-compose.yml` разобран программно — четыре сервиса `db`, `api`, `web`, `proxy`,
  синтаксис YAML валиден. Оба Caddyfile проверены `caddy adapt` (Caddy 2.11.9): маршруты `/api/*`, `/health`,
  `/docs*`, `/openapi.json` ведут на `api:8000`, fallback на `web:80`, `try_files` на месте. Frontend —
  `npm run lint` и `npm run build` проходят, в `dist` нет старого домена `api.yourdomain.com`, API вызывается
  относительным `/api`. CI PR #43, run
  [50491120009](https://github.com/olejik-web/topic-fair/actions/runs/50491120009) зелёный. Запуск
  `docker compose up` не выполнялся: в окружении нет Docker, поэтому старт контейнеров и выпуск сертификата
  остаются для проверки на машине с Docker.
- **Результат:** PR [#43](https://github.com/olejik-web/topic-fair/pull/43) — четыре сервиса, `frontend/Dockerfile`,
  два Caddyfile, `DOMAIN` в `.env.example`, исправленный dev-прокси и относительный `VITE_API_URL`, разделы
  README про запуск и деплой.

## Промпт

Чего не хватает в Compose: web и reverse-proxy. Стандарт требует четыре сервиса, запускаемых одной командой,
сейчас есть два: `api` с опубликованным наружу портом 8000 и `db`, а фронтенд запускается отдельно через
`npm run dev`. Надо: `Интернет → HTTPS 443 → proxy (Caddy) → /api/*, /health, /docs → api :8000 → db`,
всё остальное — на `web` со статикой Vue.

1. `web` — собранный фронтенд. Новый `frontend/Dockerfile` из двух стадий: `node:22` выполняет
   `npm ci && npm run build`, получается `dist/`; вторая стадия — лёгкий веб-сервер отдаёт статику. Для SPA все
   неизвестные пути отдают `index.html`, чтобы `vue-router` работал при обновлении страницы. Node на сервере
   после сборки не нужен, Vite и его прокси работают только при разработке.
2. `proxy` — Caddy с HTTPS. Новый `Caddyfile` в корне примерно на 10 строк: `/api/*`, `/health` и `/docs` уходят
   на `api:8000`, всё остальное — на `web`; для домена из `.env` Caddy сам получает и продлевает сертификат
   Let's Encrypt; локально для `localhost` выпускает собственный самоподписанный сертификат, и всё работает без
   домена; сертификаты хранятся в томе `caddy_data`, иначе при перезапуске Caddy упрётся в лимиты Let's Encrypt.

Как это встраивается: наружу публикуются только 80 и 443 у `proxy`, у `api` убрать `ports: "8000:8000"`, `db`
уже не публикуется. Фронтенд и API становятся одним origin, фронтенд ходит на относительный `/api`, поэтому
через прокси всё заработает без правок кода и без проблем с CORS. В `.env` добавится `DOMAIN`, её нужно вписать
в `.env.example`, тогда `init_env.py` подставит её автоматически. README: запуск
`python backend/scripts/init_env.py && docker compose up -d --build`, продукт открывается по `https://localhost`.
Деплой на ВМ — та же команда плюс DNS-запись домена на IP, так закрываются пункты 4 и 8 и «живой деплой hello»
для КТ1.

Попутно ошибка: в `vite.config.js` прокси для разработки смотрит на `localhost:8080`, а API работает на 8000.
В продакшене через Caddy это неважно, но для разработки стоит поправить.

Сейчас там 2 сервиса вместо 4. Расскажи, как будешь исправлять.

Подготовь прежде всего хороший compose, который будет соответствовать требованию о наличии четырёх сервисов.
