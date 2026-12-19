# 19.12 – ALLOCATION-API-01 и RESULT-SCREEN-01

- **Режим:** агент
- **Цель:** код, тестирование, фронтенд
- **Инструмент/модель:** Perplexity Computer (Computer-1), агентный режим
- **Связано с:** ALLOCATION-API-01, RESULT-SCREEN-01, RUFF-CLEANUP-01, ALLOCATION-CORE-01
- **Спецификация:** `specs/allocation-api-01.md`, `specs/result-screen-01.md`
- **Источники на входе:** AGENTS.md, `specs/allocation-core-01.md`, `docs/backend.md`, `docs/BRD.md`
  (BR-06, UC-03, US-02), `backend/app/services/allocation.py`, модели и миграции `0001`–`0002`,
  `frontend/src/views/Results.vue`, `frontend/src/stores/app.js`, `frontend/package.json`
- **Как проверил:** backend — 616 passed на тестовой PostgreSQL 16 (до задачи 601), 7 новых тестов API,
  `ruff check .` без замечаний, bandit без новых находок (только существующие `# nosec` в миграции `0001`),
  миграции `0001`→`0003` и откат до `0002` проходят; CI PR #41, run
  [50489329130](https://github.com/olejik-web/topic-fair/actions/runs/50489329130) — lint, SAST и тесты зелёные.
  Frontend — `npm run lint` и `npm run build` проходят, CI PR #42, run
  [50489402133](https://github.com/olejik-web/topic-fair/actions/runs/50489402133) зелёный; ручная проверка экрана
  в браузере не выполнялась, стенд с бэкендом в этой сессии не поднимался.
- **Результат:** PR [#41](https://github.com/olejik-web/topic-fair/pull/41) — миграция `0003`, сервис
  `allocation_run`, `GET /api/me/result`, RBAC-действие, тесты, документация. PR
  [#42](https://github.com/olejik-web/topic-fair/pull/42) — экран результата. Задача про ruff оказалась уже
  закрытой в RUFF-CLEANUP-01 (`c7205ce`): на версии из CI 0.17.7 замечаний нет, правок не потребовалось.
- **Заметка:** при коммите обнаружился шум в диффе — правки нормализовали переводы строк в четырёх файлах.
  Окончания строк возвращены к исходным, в коммите остались только содержательные изменения.

## Промпт

В topic fair Claude написал вычислительное ядро и собирался интегрировать его с бэкендом, но потом запросил
верификацию и наше общение закончилось. Сможешь его задачи взять на себя?

| № | Задача | Сложность | Почему |
|---|---|---|---|
| 1 | ALLOCATION-API-01: подключить ядро — зерно жеребьёвки в Round и миграция, запуск после дедлайна, сохранение результата, GET /api/me/result | средний | без этого ядро не видно пользователю |
| 2 | Починить ruff: 35 замечаний в существующем коде | средний | сейчас backend-lint в CI будет красным |
| 3 | Экран результата с объяснениями на фронтенде | средний | US-02/BR-06 глазами студента |
