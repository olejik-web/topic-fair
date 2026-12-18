# LF-NORMALIZE-01: единые окончания строк для Windows и Linux

**Автор:** Еремичев Олег  **Роль:** бэкенд-инженер  **Дата:** 18.12.2026
**Связано с:** INTEGRATION-01 (`specs/integration-01.md`), RUFF-CLEANUP-01, запуск одной командой (базовый пакет п. 8)

## Контекст

Команда работает на Windows, а продукт запускается в Linux-контейнерах, CI — на `ubuntu-latest`. Правил окончаний
строк в репозитории нет (`.gitattributes` и `.editorconfig` отсутствуют). По `git ls-files --eol` на 18.12:
53 текстовых файла хранятся с CRLF, 57 — с LF, 2 — смешанные (`ai-journal/eremichev.md`, `backend/tests/conftest.py`).

Последствия уже проявились: локальный pre-commit хук, сгенерированный на Windows с CRLF, не запускается в Linux
(`/bin/sh\r` — «No such file or directory»); правки с одной машины переписывают окончания всего файла, и diff на
несколько строк выглядит как изменение сотен строк, что мешает ревью и порождает ложные конфликты.

**Выполнять после слияния INTEGRATION-01 в `main`.** Нормализация затрагивает почти каждый текстовый файл:
до интеграции она вызвала бы конфликты в каждой из открытых веток.

## Вход и выход

- **Вход:** `main` после INTEGRATION-01, `.pre-commit-config.yaml` из RUFF-CLEANUP-01, `AGENTS.md`, `README.md`.
- **Выход:** ветка `chore/lf-normalize-01` от `main`:
  - `.gitattributes` — LF для всего текстового, CRLF для `*.bat`, `*.cmd`, `*.ps1`, явные `binary` для
    `*.png`, `*.jpg`, `*.ico`, `*.pdf`;
  - `.editorconfig` — `end_of_line = lf`, `charset = utf-8`, `insert_final_newline = true`; исключения для
    Windows-скриптов (CRLF) и `*.md` (без обрезки пробелов в конце строк);
  - отдельный коммит нормализации: `git add --renormalize .`;
  - `.pre-commit-config.yaml` — хуки `mixed-line-ending` (`--fix=lf`) и `end-of-file-fixer` из `pre-commit-hooks`,
    чтобы CRLF не возвращался;
  - раздел «Окончания строк» в `AGENTS.md` и шаг настройки Git для Windows в `README.md`
    (`git config --global core.autocrlf input`, VS Code `"files.eol": "\n"`).

## Требования

1. Нормализация — **отдельный коммит**, без иных изменений: в нём только смена окончаний строк.
2. Содержимое файлов не меняется: `git diff --ignore-cr-at-eol` между `main` и коммитом нормализации пуст
   (кроме новых файлов `.gitattributes`, `.editorconfig`).
3. Бинарные файлы (`docs/brief.pdf`, `frontend/public/favicon.ico`, изображения) не изменены побайтово.
4. После нормализации проект собирается и тесты проходят так же, как до неё.
5. Локальный pre-commit хук переустановлен (`pre-commit install`) и запускается на Windows и в Linux.

## Критерии приёмки

1. Given `chore/lf-normalize-01`, When `git ls-files --eol`, Then нет `i/crlf` и `i/mixed`, кроме файлов `*.bat`,
   `*.cmd`, `*.ps1`.
2. Given коммит нормализации, When `git diff --ignore-cr-at-eol HEAD~1 HEAD`, Then вывод пуст.
3. Given чистый клон на Windows и в Linux, When выполняю `git status`, Then рабочее дерево чистое, ложных изменений нет.
4. Given бинарные файлы, When сравниваю SHA-256 до и после, Then совпадают.
5. Given тестовая PostgreSQL, When `python -m pytest -q`, `ruff check .`, `npm run build`, Then результат не хуже, чем
   на `main` до нормализации.
6. Given файл с CRLF в новом коммите, When срабатывает pre-commit, Then хук `mixed-line-ending` приводит его к LF.
7. Given `.git/hooks/pre-commit`, When запускаю коммит в Linux (WSL), Then хук выполняется без ошибки `/bin/sh\r`.

## Границы: чего НЕ делать

- Не запускать до слияния INTEGRATION-01 в `main`; ветки, начатые до нормализации, перед слиянием обновлять от `main`.
- Не смешивать нормализацию с правками кода, форматированием ruff или документацией — это отдельные коммиты.
- Не менять CI без согласования (проверку `git ls-files --eol` в CI можно предложить отдельной задачей).
- Не коммитить и не пушить без согласования.

## Как проверю

```bash
git ls-files --eol | grep -E 'i/(crlf|mixed)'          # пусто, кроме *.bat/*.cmd/*.ps1
git diff --ignore-cr-at-eol HEAD~1 HEAD --stat         # пусто для коммита нормализации
sha256sum docs/brief.pdf frontend/public/favicon.ico   # совпадает с main
pre-commit run --all-files                             # Passed
```

## Оценка размера

~25 строк новых файлов и документации; коммит нормализации затрагивает ~55 файлов без изменения содержимого.
