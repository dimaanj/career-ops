---
name: verification-before-completion
description: "Use before claiming any task is done, fixed, or passing: run the verification command fresh and report exact evidence."
---

# Verification Before Completion (project adaptation)

Адаптация `obra/superpowers:verification-before-completion` для этого проекта.

## Железное правило

```
NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE
```

Если команда не запущена в текущем сообщении/ходе, нельзя писать, что она прошла.
«Должно работать», «наверное», «выглядит правильно» — запрещены.

## Гейт перед любым заявлением об успехе

1. **Назови проверку.** Какая команда доказывает утверждение?
2. **Запусти полностью.** Нужный набор, а не только один счастливый тест.
3. **Прочитай вывод.** Exit code, число passed/failed/skipped, предупреждения.
4. **Сверь с утверждением.** Не сходится — напиши фактический статус.
5. **Только потом заявляй результат** с командой и выводом.

## Что считается доказательством

| Утверждение | Нужно | Недостаточно |
|---|---|---|
| Backend tests pass | `cd backend && uv run pytest` → 0 failed | прошлый прогон, «уверен» |
| Frontend types/build pass | `cd frontend && npm run typecheck` (и `npm run build`) | только lint |
| E2E pass | `cd frontend && npm run test:e2e` → счётчик passed | скриншот вручную |
| Bug fixed | RED-вывод до фикса + GREEN после | «код поправил» |
| Regression test works | Тест падал без фикса и прошёл с ним | «тест написал» |
| Worker completed | Проверены `git diff`/файлы и его команды | только отчёт воркера |
| Task done | Line-by-line по `tasks.md`, `FR-*`, ADR-чеклист | «тесты зелёные» |
| UI flow proven | Скриншоты из `docs/evidence/<spec-id>/` на текущем head + команда/источник | старый скриншот, макет или «выглядит нормально» |

## Обязательные действия агента

- Implementer: перед отчётом запускает релевантные проверки и полный набор для
  затронутой части; пишет точные команды и результат.
- Test-writer: прикладывает RED-вывод и итоговый прогон.
- Reviewer: указывает, что реально запускал, а что только просмотрел в диффе.
- Оркестратор: перед `VERIFY`/`DONE` запускает `./scripts/check.sh` или подтверждает
  свежий полный прогон; перед коммитом проверяет `git diff --check` и статус.
- E2E worker и оркестратор: для UI-изменений сохраняют 2–5 скриншотов ключевых флоу в
  `docs/evidence/<spec-id>/` по `docs/evidence/README.md` и прикладывают их в PR и issue.
  Если UI не менялся, пишут `Visual evidence: none — <reason>`.
- Перед `commit`/`push`/`PR`: отдельное подтверждение пользователя, проверки свежие.

## Красные флаги

- «Should pass», «probably», «looks good» про тесты или сборку.
- Радость/«готово» до прогона.
- Частичная проверка выдаётся за полную.
- Доверие отчёту воркера без проверки файлов.
- Пропущенный красный тест в выводе, о котором не сказали.
- «Один раз можно».

## Формат отчёта

```text
Checks:
- cd backend && uv run pytest — 53 passed, 0 failed
- cd frontend && npm run typecheck — exit 0
- cd frontend && npm run test:e2e — 4 passed, 0 failed
- ./scripts/check.sh — All checks passed
```
