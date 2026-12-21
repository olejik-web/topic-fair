# Theme_Fair

This template should help get you started developing with Vue 3 in Vite.

## Recommended IDE Setup

[VS Code](https://code.visualstudio.com/) + [Vue (Official)](https://marketplace.visualstudio.com/items?itemName=Vue.volar) (and disable Vetur).

## Recommended Browser Setup

- Chromium-based browsers (Chrome, Edge, Brave, etc.):
  - [Vue.js devtools](https://chromewebstore.google.com/detail/vuejs-devtools/nhdogjmejiglipccpnnnanhbledajbpd)
  - [Turn on Custom Object Formatter in Chrome DevTools](http://bit.ly/object-formatters)
- Firefox:
  - [Vue.js devtools](https://addons.mozilla.org/en-US/firefox/addon/vue-js-devtools/)
  - [Turn on Custom Object Formatter in Firefox DevTools](https://fxdx.dev/firefox-devtools-custom-object-formatters/)

## Customize configuration

See [Vite Configuration Reference](https://vite.dev/config/).

## Project Setup

```sh
npm install
```

### Compile and Hot-Reload for Development

```sh
npm run dev
```

### Compile and Minify for Production

```sh
npm run build
```

## E2E-тесты (Playwright)

Сквозной сценарий проверяет публикацию темы, предпочтения студента и результат распределения против backend.

### Защита данных

E2E создаёт темы и предпочтения, меняет дедлайн и запрашивает результат, который может закрыть раунд. Поэтому тесты запускаются только против отдельной одноразовой базы `e2e_db`, не связанной с ручным стендом, демонстрационной или production-базой.

- Не указывайте backend обычного `docker compose` стенда (порт 8000).
- Локальный E2E backend должен слушать только `127.0.0.1:8001` и быть настроен на `e2e_db`.
- Playwright откажется работать без `E2E_DATABASE_ISOLATED=true`, без явно заданного API и если локальный API не на `localhost:8001`.
- Setup не меняет существующий активный раунд. Если он найден, прогон останавливается до мутаций; сбросьте только отдельную E2E-базу.
- В CI используется новый PostgreSQL 16, созданный только для job.

### Переменные окружения

Скопируйте `.env.e2e.example` в `.env.e2e`. Пользователи-примеры годятся только для тестовой базы, созданной миграциями.

| Переменная | Назначение |
|---|---|
| `E2E_DATABASE_ISOLATED` | подтверждение, что API подключён к отдельной одноразовой базе; строго `true` |
| `E2E_BASE_URL` | адрес E2E-фронтенда; по умолчанию `http://127.0.0.1:5174` |
| `E2E_API_URL` | отдельный тестовый backend; локально `http://127.0.0.1:8001` |
| `E2E_ADMIN_EMAIL` / `E2E_ADMIN_PASSWORD` | тестовый администратор |
| `E2E_TEACHER_EMAIL` / `E2E_TEACHER_PASSWORD` | тестовый преподаватель |
| `E2E_STUDENT_EMAIL` / `E2E_STUDENT_PASSWORD` | тестовый студент |

Учётные данные обязательны. Значения из `.env.e2e.example` применимы только к пустой тестовой базе с демонстрационными пользователями.

### Локальный запуск

1. Создайте отдельную PostgreSQL-базу `e2e_db` и примените к ней миграции. Не используйте базу `app` из полного Compose-стенда.
2. Запустите backend на `127.0.0.1:8001` с `DATABASE_URL`, указывающим только на `e2e_db`.
3. Скопируйте и проверьте `.env.e2e.example` → `.env.e2e`.
4. Выполните из `frontend/`:

```sh
npm run test:e2e
```

Playwright сам запускает отдельный Vite на порту 5174 и направляет его API proxy в адрес из `E2E_API_URL`. Если порт 5174 занят, запуск завершится ошибкой вместо использования уже работающего фронтенда.

Если E2E-прогон оборвался и оставил активный раунд, setup не будет его менять. Сбросьте только одноразовую E2E-базу перед повторным запуском.

### CI и отчёт

CI поднимает отдельную PostgreSQL 16, применяет миграции и запускает backend и Playwright. Отчёт сохраняется как artifact при падении E2E.

Локально открыть последний отчёт:

```sh
npx playwright show-report
```
