# 18.12 – ADR-0002: резервная связка DeepSeek Harness

- **Режим:** агент
- **Цель:** документация
- **Инструмент/модель:** Claude (Opus 5.5), агентный режим
- **Связано с:** ADR-0001, гейт КТ1
- **Спецификация:** `specs/adr-0002-reserve-toolchain.md`
- **Источники на входе:** docs/adr/0001-ai-toolchain.md, docs/adr/template.md, docs/adr/README.md, docs/tools-trial.md,
  docs/checklists/backend-teamlead-checklist.md, `.wiki/Свод правил.md`, веб-поиск о DeepSeek Harness и оплате API из РФ
- **Как проверил:** сверка ADR-0002 с шаблоном; ADR-0001 не переписан, добавлены статус и ссылка; результаты прогона
  в протоколе пробы оставлены плейсхолдерами.
- **Результат:** `docs/adr/0002-reserve-deepseek-harness.md`, отметки о замене в ADR-0001 и указателе, строка прогона
  и лимиты в `docs/tools-trial.md`, обновлённый чек-лист. Модель для harness выбрана автором: API DeepSeek V4-Flash.
  Проверка боем не выполнена — нужен прогон автором после пополнения баланса API.

## Промпт

Резервную связку поменяй на deepseek harness.

Уточнение в ходе работы: модель для harness — API DeepSeek V4-Flash.
