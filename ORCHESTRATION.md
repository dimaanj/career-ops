# Оркестрация разработки Telegram Mini App

Документ описывает рабочий флоу от идеи до принятого изменения. Оркестратор координирует
этапы и запускает воркеров через Orca. Реализацию, ревью и тесты делают отдельные
воркеры с чистым контекстом.

## 1. Где лежат скиллы и почему

OpenCode ищет скиллы в двух уровнях:

| Уровень | Путь | Назначение |
|---|---|---|
| Глобальный | `~/.config/opencode/skills/`, `~/.agents/skills/` | Общие скиллы для всех проектов: cmux, gitnexus, asd-ste100, grill-me и др. |
| Проектный | `<repo>/.opencode/skills/` | Скиллы конкретного проекта, версионируются вместе с кодом |
| Команды Spec Kit | `<repo>/.opencode/commands/` | `/speckit.*` ставит `specify init --integration opencode` |

Почему раньше скиллов не было в воркспейсе:

- `grill-me`, `grilling`, `asd-ste100` установлены глобально, чтобы работать в разных проектах.
- Многие глобальные скиллы — симлинки на `work/smn/...`, то есть принадлежат другому проекту.
- `orchestration` — заглушка, которая загружает версионный гайд из Orca.
- `career-ops` — не один SKILL.md, а отдельный workspace с Node-скриптами, поэтому живёт
  в `career-ops/` и не переносится в `.opencode/skills`.

Что сделано для переносимости проекта:

- В `.opencode/skills/` добавлены проектные копии: `grill-me`, `grilling`, `asd-ste100`,
  `orchestration`. Проектная копия имеет приоритет над глобальной.
- Команды Spec Kit уже лежат в `.opencode/commands/`.
- Агенты оркестратора лежат в `.opencode/agents/`.

Важно: если обновить глобальный `grill-me` или `asd-ste100`, проектная копия не обновится
автоматически. Обновляйте обе копии или удалите проектную, если нужна только глобальная.

## 2. Схема флоу

```mermaid
flowchart TD
  A[INTAKE: цель и блокеры] --> B[GRILL: grill-me / grilling]
  B --> C[SPEC: speckit.specify + clarify]
  C --> D[PLAN: speckit.plan + tasks]
  D --> E{Human gate: approve plan?}
  E -->|revise| C
  E -->|approve| F[Orca implementer worker]
  F --> G[Independent reviewer worker]
  G --> H{Verdict}
  H -->|CHANGES_REQUESTED| I[Fix via implementer + test-writer]
  I --> G
  H -->|APPROVE| J[Playwright E2E + regression gate]
  J --> J2[ADR: решения и ссылки в коде]
  J2 --> K[scripts/check.sh]
  K --> L{Human acceptance}
  L -->|accept| M[DONE]
  L -->|changes| I
```

## 3. Роли агентов

Файлы лежат в `.opencode/agents/`. В Orca воркер получает роль через handoff-файл.

| Агент | Режим | Зона ответственности |
|---|---|---|
| `jobsearch-orchestrator` | primary/all | Этапы, гейты, handoff-файлы, ADR-гейт, запуск и контроль Orca-воркеров |
| `jobsearch-implementer` | subagent | Код backend/frontend строго в allowed files, ADR-заметки и ссылки в коде |
| `jobsearch-reviewer` | subagent, read-only | Независимое ревью по спеке, конституции, безопасности, ADR и тестам |
| `jobsearch-test-writer` | subagent | Pytest-регрессии и точечные тесты; не правит production-код |
| `jobsearch-e2e-playwright` | subagent | Playwright E2E, конфиг, стабильные селекторы, отчёты о падениях |

## 4. Этапы работы оркестратора

| Этап | Кто | Инструмент | Артефакт | Гейт |
|---|---|---|---|---|
| 0. INTAKE | Оркестратор | чтение репозитория | формулировка цели, блокеры | нет |
| 1. GRILL | Оркестратор + пользователь | skill `grilling` или `/grill-me` в новом чате | решения в `specs/<feature>/grill.md` | ответы пользователя |
| 2. SPEC | Оркестратор | `/speckit.specify`, `/speckit.clarify` | `spec.md`, `plan.md`, `tasks.md` | нет |
| 3. PLAN | Оркестратор | `/speckit.plan`, `/speckit.tasks`, `speckit.analyze` | обновлённые планы и задачи | **Approve plan** от пользователя |
| 4. IMPLEMENT | Orca worker `--agent dsh` | `orca orchestration worker-start` | изменения кода + отчёт | проверка evidence |
| 5. REVIEW | Новый Orca worker, read-only | `.opencode/agents/jobsearch-reviewer.md` | P0/P1/P2 findings | вердикт |
| 6. FIX + TESTS | Implementer + test-writer / Playwright worker | `orca orchestration send`, `worker-start` | фиксы + регрессионные тесты | все P0/P1 закрыты |
| 6.5. ADR | Оркестратор + implementer | проверка `docs/adr/**` и ссылок в коде | ADR-заметки и `ADR:`-ссылки | на каждую задачу есть ADR или `no new decisions` |
| 7. VERIFY | Оркестратор | `./scripts/check.sh` | зелёные проверки | **Human acceptance** |
| 8. DONE | Оркестратор | — | итог: outcome, evidence, blockers | commit/PR только с разрешения |

## 5. Grill-me

Grill нужен до спецификации, когда идея ещё размыта. Запускайте в новом чате или попросите
оркестратора провести сессию через skill `grilling`.

Правила:

- Вопросы задаются раундами: весь текущий frontier за один раунд, с рекомендованным
  ответом на каждый вопрос.
- Факты о коде и окружении ищет агент, решения принимает пользователь.
- Итог сессии сохраняется в `specs/<feature>/grill.md` или в раздел Assumptions спеки.
- Grill не пишет код и не создаёт план реализации.

## 6. Spec Kit

Команды Spec Kit уже в `.opencode/commands/`. Текущая фича:
`specs/001-telegram-mini-app/`.

Порядок для фичи:

1. `/speckit.specify` — требования, истории, критерии успеха.
2. `/speckit.clarify` — закрыть неоднозначности до плана.
3. `/speckit.plan` — архитектура и контракты.
4. `/speckit.tasks` — упорядоченные задачи с трассировкой на `FR-*`/`SC-*`.
5. `/speckit.analyze` — проверка согласованности артефактов.

Перед стартом реализации задачи в `tasks.md` должны быть закрыты или явно отложены.

## 7. Orca-оркестрация

Гайд версии Orca загружается командой:

```bash
orca skills get orchestration
```

Запуск воркера (текущий workspace — папка, не git-репозиторий):

```bash
orca orchestration worker-start \
  --environment local \
  --spec-file orchestration/tasks/<task-id>.md \
  --worktree current \
  --agent dsh \
  --task-title "Implement <task-id>: <short title>" \
  --json
```

Правила:

- `--agent dsh` используется для воркеров, потому что выбрана модель DeepSeek.
- Handoff-файл создаётся по шаблону `orchestration/HANDOFF_TEMPLATE.md`.
- После запуска воркеров оркестратор завершает ход. Orca сам разбудит по сообщению.
- Чтение результата: `orca orchestration worker-read --dispatch <dispatch_id>`.
- Правки и ответы: `orca orchestration send --to dispatch:<dispatch_id> --subject '<title>' --body '<message>'`.
- Независимое ревью и тесты — всегда новые воркеры, не тот же implementer.
- При падении `worker-start` следовать recovery из гайда Orca, не повторять вслепую.
- В git-проекте с ветками можно перейти на `--worktree new-child --name <name>`.

## 8. Review → правки → регрессионные тесты

1. Reviewer получает diff и ссылки на `spec.md`, `contracts/api.md`, конституцию.
2. Findings: `P0` блокер, `P1` обязателен до merge, `P2` follow-up.
3. P0/P1 уходят implementer'у с точными файлами, строками и ожидаемым поведением.
4. Для бага тест пишется до фикса: тест должен упасть, затем фикс, затем зелёный прогон.
5. После существенных правок — повторное ревью свежим воркером.
6. На этапе `ADR` оркестратор проверяет ADR-заметки и ссылки в коде. Недостающие заметки
   добавляет implementer, а не оркестратор.
7. Definition of Done: все P0/P1 закрыты, ADR-заметки и ссылки есть, `./scripts/check.sh`
   зелёный, пользователь принял результат, задачи в `tasks.md` отмечены.

## 9. Playwright E2E в пайплайне

Playwright уже добавлен:

- `frontend/playwright.config.ts` поднимает backend на `127.0.0.1:8001` с
  `DEV_MODE=true`, `SEED_DEMO=true`, `DATABASE_URL=sqlite:///./data/e2e.db`.
- Backend раздаёт `frontend/dist`, поэтому тест проверяет собранный Mini App.
- Тесты лежат в `frontend/e2e/miniapp.spec.ts`: обзор, вакансии, апрув с правкой и
  одобрением, экран агента.
- Запуск: `cd frontend && npm run test:e2e` (сборка + Chromium, viewport 390×844).
- Артефакты падений: `frontend/test-results/` (screenshot, trace).

В пайплайне агента E2E-воркер получает роль `jobsearch-e2e-playwright`: добавляет тест
на каждый пользовательский сценарий и на каждый исправленный баг, если он воспроизводим
в браузере. Тесты обязательны до ревью-вердикта `APPROVE`.

Полный локальный гейт:

```bash
./scripts/check.sh
```

Он запускает `backend uv run pytest`, `frontend npm run typecheck` и
`frontend npm run test:e2e`.

## 9.1. Спеки по пробелам (002–007)

Порядок реализации: **002 → 003 → 004 → 005 → 006 → 007**.
Приоритеты и действия пользователя: [`ongoing/README.md`](ongoing/README.md).

| № | Пробел | Спека | Grill / решения |
|---|---|---|---|
| 002 | Alembic, rate limiting, логи, алерты | `ongoing/P0-002-db-observability/` | `grill.md`: миграции, in-memory лимиты, JSON-логи, dedupe алертов |
| 003 | SSE-тесты и изоляция E2E | `ongoing/P0-003-sse-e2e-isolation/` | `grill.md`: Last-Event-ID, test reset endpoint, CI shards |
| 004 | Реальный Telegram-бот, HTTPS-туннель, строгий auth | `ongoing/P0-004-telegram-real-auth-tunnel/` | `grill.md`: strict E2E, security headers, cloudflared, DEV_MODE |
| 005 | Интеграции hh.kz, Telethon, Hunter.io, Gmail, формы | `ongoing/P1-005-integrations-outreach/` | `grill.md`: режимы simulated/dry_run/live, апрув, лимиты, ошибки |
| 006 | Production-деплой, бэкапы, ruff/mypy/ESLint/coverage | `ongoing/P1-006-production-quality/` | `grill.md`: VPS + Docker + Caddy, backup/restore, 80% coverage |
| 007 | career-ops профиль и KZ-адаптеры | `ongoing/P1-007-career-ops-profile-kz/` | `grill.md`: шаблоны cv/profile/portals, local parsers KZ |

## 9.2. ADR заметки и ссылки в коде

ADR (Architecture Decision Record) фиксирует одно значимое решение задачи. Правила и
шаблон лежат в [`docs/adr/README.md`](docs/adr/README.md) и
[`docs/adr/TEMPLATE.md`](docs/adr/TEMPLATE.md).

- Имя файла: `docs/adr/NNNN-<task-id>-<slug>.md`.
- На каждую задачу implementer создаёт ADR для не-тривиальных решений. Если решений нет,
  в отчёте пишется `ADR: no new decisions`.
- Над классом, методом, функцией, компонентом или важной константой ставится короткая
  ссылка: `# ADR: docs/adr/NNNN-...md`, `// ADR: docs/adr/NNNN-...md` или SQL
  `-- ADR: ...`.
- Оркестратор на этапе `ADR` проверяет наличие файлов, соответствие решению и ссылки в
  коде. Недостающее добавляет implementer через follow-up.
- Reviewer проверяет ADR как часть ревью. Отсутствие ADR или неверная ссылка — finding P1.

## 10. Что упускается сейчас

Приоритет `P0` — без этого нельзя считать процесс и продукт готовыми к реальной работе.

1. **Git-репозиторий добавлен** (`main`, первый коммит). Остаётся настроить remote,
   стратегию веток/PR и подключить ветки к Orca worktree `new-child`.
2. **GitHub Actions добавлен** (`.github/workflows/ci.yml`): backend pytest, frontend
   typecheck/build/Playwright, артефакты падений. Остаётся push в GitHub и расширение
   гейтов из `ongoing/P1-006-production-quality/` (ruff/mypy/coverage/ESLint/audit).
3. **Реальные интеграции не подключены.** `EXECUTION_MODE=simulated`: нет Gmail/SMTP,
   Telegram Telethon, форм, Hunter.io, hh.kz API, Astana Hub, парсинга вакансий. Email
   и сообщения реально не отправляются.
4. **Нет проверки с настоящим Telegram.** Тесты используют синтетический `initData` и
   dev-режим. Нужны бот, `BOT_TOKEN`, `ALLOWED_TELEGRAM_IDS`, HTTPS-туннель и проверка
   на iOS/Android/Desktop.
5. **Alembic добавлен (P0-002).** Есть `0001_initial`, `0002_alerts`, `/readyz` и
   `scripts/db_migrate.sh`. Остаётся подключить миграции к production-entrypoint из
   P1-006.
6. **Rate limiting добавлен (P0-002).** In-memory token bucket работает в одном процессе;
   для нескольких процессов нужен Redis. Остаются P2 follow-ups: eviction и trusted proxy.
7. **Структурированные логи и алерты добавлены (P0-002).** Есть JSON access-log с
   `request_id`, таблица `alerts`, dedupe 15 минут и Telegram/webhook по флагам. Остаются
   отдельная audit-таблица и метрики.
8. **Нет production-деплоя.** Нет Dockerfile/systemd/туннеля, HTTPS-конфига, бэкапов
   SQLite и инструкции по секретам на сервере.

Приоритет `P1` — качество и полнота MVP.

9. **Нет lint/format/coverage-гейтов:** нет `ruff`, `mypy`, ESLint для frontend,
   порога покрытия.
10. **SSE не покрыт автоматическими тестами** на уровне backend и E2E (есть только
    проверка 401).
11. **Редактирование CV ограничено текстом.** Нет PDF-превью, визуального diff CV,
    настроек профиля в UI (settings endpoint есть, экрана нет).
12. **Нет очереди исполнения и follow-up.** `approve` создаёт `sent` синхронно; нет
    статусов `sending/failed`, ретраев, чтения ответов и напоминаний.
13. **E2E-тесты серийные и мутируют общую демо-БД.** Нужна изоляция по тестам или reset
    endpoint, иначе параллельный запуск будет нестабильным.
14. **Нет матрицы устройств/тем.** Не проверены dark/light, safe-area, BackButton,
    MainButton Telegram, accessibility.
15. **`career-ops` не настроен под профиль.** `cv.md`, `profile.yml`, `portals.yml`
    отсутствуют; KZ-адаптеры источников не подключены.
16. **Нет бюджета/лимитов на воркеров Orca** и учёта стоимости токенов по задачам.

## 11. Быстрый старт оркестрации

```bash
cd /Users/Dzmitry_Tamashevich/work/orca/tg
opencode
```

1. Выберите агента `jobsearch-orchestrator`.
2. Опишите задачу.
3. Пройдите `GRILL` → `SPEC` → `PLAN`.
4. Подтвердите план.
5. Оркестратор запустит Orca-воркеров и проведёт `REVIEW → FIX_AND_TESTS → ADR → VERIFY`.
