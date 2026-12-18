# JWT-CONFIG-02: автоматизация первоначальной настройки окружения backend

**Автор:** Еремичев Олег  **Роль:** бэкенд-инженер  **Дата:** 18.12.2026
**Связано с:** `specs/jwt-secret-config.md` (JWT-CONFIG-01), конфигурация секретов, запуск backend

## Контекст

После JWT-CONFIG-01 `JWT_SECRET` обязателен (`min_length=32`), Compose без него не стартует
(`${JWT_SECRET:?JWT_SECRET is required}`), `.env.example` не содержит рабочего секрета. Но секрет разработчик
генерирует и вписывает вручную, а README и `docs/backend.md` предлагают ручные способы и предсказуемый пример
`change-me-in-env-at-least-32-bytes-long`. Кроме того, приложение читает `.env` только из текущего каталога,
поэтому при запуске из `backend/` корневой `.env` (тот же, что читает Compose) не подхватывается.

Работа ведётся в отдельной ветке `feature/jwt-config-02` от `feature/backend-ci-01`.

## Вход и выход

- **Вход:** `AGENTS.md`, `backend/app/config.py`, `docker-compose.yml`, `.env.example`, `README.md`,
  `backend/README.md`, `docs/backend.md`.
- **Выход:**
  - `backend/scripts/init_env.py` — скрипт инициализации на стандартной библиотеке Python;
  - `backend/tests/test_init_env.py` — тесты механизма на временных файлах;
  - `backend/app/config.py` — дополнительно читает корневой `.env` (приоритет: окружение → `.env` текущего
    каталога → корневой `.env`);
  - обновлённые `README.md`, `backend/README.md`, `docs/backend.md`, комментарии `.env.example`.

## Требования

1. Если `.env` нет — создать его из `.env.example`; в существующий `.env` дописывать только отсутствующие переменные.
2. Если `JWT_SECRET` пуст или отсутствует — сгенерировать `secrets.token_urlsafe` с длиной ключа по
   `JWT_ALGORITHM`: HS256 — 32 байта, HS384 — 48, HS512 — 64 (RFC 7518, разд. 3.2). Иные алгоритмы — ошибка.
3. Не перезаписывать непустые значения в `.env` и переменные окружения процесса.
4. Идемпотентность: повторный запуск не меняет файл.
5. Не выводить секреты в консоль и логи. Запись атомарная, новый файл — права `0600` (POSIX).
6. Существующий `JWT_SECRET` короче 32 символов не менять, но сообщить и вернуть код 1.

## Критерии приёмки

1. Given нет `.env`, When запускаю `python backend/scripts/init_env.py`, Then создаётся `.env` со всеми
   переменными шаблона и уникальным `JWT_SECRET`; значение секрета не выводится.
2. Given `.env` уже инициализирован, When запускаю скрипт повторно, Then файл не меняется, сообщение «Изменений нет».
3. Given инициализированный `.env`, When перезапускаю приложение (Compose или из `backend/`), Then `JWT_SECRET` тот же.
4. Given нет `JWT_SECRET`, When запускаю приложение или `docker compose config`, Then старт завершается ошибкой.
5. Given `cd backend`, When `python -m pytest tests/test_init_env.py -q`, Then все тесты проходят.

## Границы: чего НЕ делать

- Не менять алгоритмы аутентификации, JWT-контракт, матрицу RBAC, бизнес-логику и CI.
- Не добавлять зависимости: только стандартная библиотека.
- Не коммитить, не пушить и не сливать; работать только в ветке `feature/jwt-config-02`.
- Не править `AGENTS.md` (вне объёма; предсказуемый пример там остаётся отдельным замечанием).

## Как проверю

```bash
python backend/scripts/init_env.py            # создан .env, секрет не выведен
python backend/scripts/init_env.py            # «Изменений нет»
git check-ignore -v .env                      # .env исключён из Git
cd backend && python -m pytest tests/test_init_env.py -q
python -c "from app.config import Settings; Settings(_env_file=None)"   # без JWT_SECRET -> ValidationError
```

## Оценка размера

~240 строк скрипта, ~190 строк тестов, ~8 строк `config.py`, ~60 строк документации.
