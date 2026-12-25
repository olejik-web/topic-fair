# 2026-12-21 — Git stash fix / checkout conflict fix

- Режим: чат
- Цель: разбор ошибки checkout и работа с git-состоянием
- Инструмент/модель: ChatGPT
- Связано с: ветки 51/E2E-frontend, fix/48-topic-theme (#51)
- Источники на входе: выводы git (git status, git stash list,
  git branch -a, git diff, git log --all), локальный репозиторий,
  список untracked-файлов (e2e/*, playwright.config.js, .eslintignore)
- Как проверил: прошёл весь сценарий на реальном состоянии репо —
  stash → checkout → pop; проверил вывод git status после restore;
  переключение на 51/E2E-frontend и восстановление файлов из
  fix/48-topic-theme прошло успешно
- Результат: конфликт checkout разрешён; состояние репо приведено
  к рабочему виду

## Промпт (суть)
Разобрать `error: Your local changes would be overwritten by checkout`
и понять, как не «сражаться» с git: сначала причина, потом команда.
Проверить `git status`, `git stash list`, `git branch -a`, `git diff`,
`git log --all`.

## Что получил
Гипотеза «stash → checkout → pop», применение на реальном состоянии
(untracked `e2e/*`, `playwright.config.js`, `.eslintignore`).

## Уточнения / что пришлось править руками
- `git stash push -u`, `git checkout`, `git stash pop`;
- «зависание» `git branch -a` / `git diff` — pager (`less`); `--no-pager`
  / `q`, поставил `core.pager ""`;
- 7 E2E-файлов в `git status` изменены только из-за CRLF/LF —
  `git restore`;
- решения по индексу: `E2E` vs `e2e`; `openapi.json`, `test-results/`,
  `playwright-report/` — артефакты;
- переключение на `51/E2E-frontend` (через stash), восстановление
  файлов из `fix/48-topic-theme`.
