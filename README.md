# Job Search Pipeline + Telegram Mini App

Локальный проект для поиска удалённой работы (Казахстан / международный remote) с
обязательным апрувом каждого внешнего действия. Реализация ведётся по Spec Kit.

## Структура

```text
.
├── specs/001-telegram-mini-app/   # Spec Kit артефакты MVP (spec, plan, tasks, contracts)
├── ongoing/                       # Спеки 002–007 с приоритетами P0/P1/P2 + user-actions
│   ├── README.md                  # Доска приоритетов: что делает агент, что делать вам
│   ├── P0-002-db-observability/   # Alembic, rate limiting, логи, алерты
│   ├── P0-003-sse-e2e-isolation/  # SSE-тесты, reset, CI shards
│   ├── P0-004-telegram-real-auth-tunnel/
│   ├── P1-005-integrations-outreach/
│   ├── P1-006-production-quality/
│   ├── P1-007-career-ops-profile-kz/
│   └── user-actions/              # P0/P1/P2-действия пользователя
├── .github/workflows/ci.yml       # GitHub Actions: test (pytest + typecheck + build) + E2E shards 1/2
├── .specify/                      # Spec Kit шаблоны, скрипты, конституция
├── .opencode/commands/            # /speckit.* команды для OpenCode
├── .opencode/skills/              # grill-me, grilling, brainstorming, writing-plans, TDD, debugging, review, verification, stack-standards, architecture-guidelines, docs-lookup, code-simplifier, security-audit, test-quality-review, pr-diff-reviewer
├── .opencode/agents/              # Оркестратор, implementer, reviewer, test-writer, Playwright E2E
├── opencode.json                  # Проектный MCP: Context7 для актуальной документации
├── orchestration/                 # Шаблон handoff для Orca-воркеров
├── docs/adr/                      # ADR-заметки по решениям и шаблон
├── scripts/check.sh               # Единый quality gate: pytest + typecheck + E2E
├── ORCHESTRATION.md               # Флоу оркестрации и список пробелов
├── TODO.md                        # Открытые решения и действия пользователя
├── backend/                       # FastAPI + SQLite API
├── frontend/                      # React + TypeScript + Vite Mini App + Playwright E2E
├── career-ops/                    # Установленный career-ops v2.0.0 (отдельный workspace)
├── remote-job-search-spec.md      # План поиска работы
├── outreach-pipeline-spec.md      # Пайплайн поиска контактов, CV, апрува, отправки
├── telegram-mini-app-spec.md      # Исходная спека Mini App
├── agents-selection-kazakhstan.md # Подбор агентов и KZ-источников
└── backend/data/app.db            # Локальная SQLite БД (создаётся при запуске)
```

## Быстрый старт

### 1. Backend

```bash
cd backend
uv sync --extra dev
cp .env.example .env        # DEV_MODE=true уже стоит в примере
uv run uvicorn app.main:app --reload --port 8000
```

- Health: `http://127.0.0.1:8000/healthz`
- Swagger: `http://127.0.0.1:8000/docs`
- Тесты: `cd backend && uv run pytest`

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Открыть `http://127.0.0.1:5173`. Vite проксирует `/api` на `http://127.0.0.1:8000`.

### 3. Production build (один порт)

```bash
cd frontend && npm run build
cd ../backend && uv run uvicorn app.main:app --port 8000
```

Если существует `frontend/dist`, backend раздаёт Mini App с `http://127.0.0.1:8000/`.

## Демо-режим

При `DEV_MODE=true` запросы без `X-Telegram-Init-Data` работают от dev-пользователя.
`SEED_DEMO=true` создаёт 9 вакансий, 3 пакета на апрув, каналы, источники и запуски.
Одобрение (`Approve`) создаёт действие в симулированном режиме: реальные письма и
сообщения не отправляются.

## Telegram

1. Создать бота в `@BotFather`, получить токен.
2. В `backend/.env`: `BOT_TOKEN=...`, `ALLOWED_TELEGRAM_IDS=<ваш id>`, `DEV_MODE=false`.
3. Поднять HTTPS-туннель на `http://127.0.0.1:8000`.
4. Установить кнопку меню Mini App в `@BotFather` на HTTPS URL.
5. Открыть Mini App: frontend передаёт `initData` в `X-Telegram-Init-Data`.

## Spec Kit

```bash
cd /Users/Dzmitry_Tamashevich/work/orca/tg
opencode
```

Команды: `/speckit.constitution`, `/speckit.specify`, `/speckit.plan`, `/speckit.tasks`,
`/speckit.implement`, `/speckit.converge`. Текущая фича: `specs/001-telegram-mini-app/`.

## Проверка всего проекта

```bash
./scripts/check.sh
```

## E2E-тесты (Playwright)

Playwright поднимает отдельный backend и изолированную БД (`frontend/playwright.config.ts`):

| Переменная | Назначение | По умолчанию |
|---|---|---|
| `E2E_PORT` | Порт backend для E2E-прогона | `8001` |
| `E2E_DB` | Файл SQLite для E2E (относительно `backend/`) | `./data/e2e.db` |
| `E2E_RESET_TOKEN` | Токен заголовка `X-E2E-Token` для reset (только E2E) | `e2e-reset-token` |

- `webServer` удаляет выбранную БД (+`-wal`/`-shm`), применяет `alembic upgrade head` и
  запускает uvicorn с `DEV_MODE=true`, `APP_ENV=development`, `E2E_TEST_MODE=true`,
  `E2E_RESET_TOKEN`, `SEED_DEMO=true`, `DATABASE_URL=sqlite:///<E2E_DB>`.
- Auto-фикстура `resetDb` в `frontend/e2e/fixtures.ts` вызывает
  `POST /api/v1/test/reset` перед каждым тестом и ожидает `200`, поэтому тесты не
  зависят от порядка (`workers: 1`); допустим запуск одного теста из середины или
  набора в обратном порядке.
- Тесты: `miniapp.spec.ts` (обзор, вакансии, апрув с правкой, агент),
  `sse-live.spec.ts` (live-обновление счётчика по SSE ≤5 с без reload и заголовок
  `Last-Event-ID` при реконнекте), `polling-fallback.spec.ts` (обновление ≤15 с по
  polling при заблокированном SSE).
- Запуск: `cd frontend && npm run test:e2e` (сборка + Chromium, viewport 390×844).
  Свои порт/БД: `E2E_PORT=8101 E2E_DB=./data/e2e-1.db npm run test:e2e`.
- CI (`.github/workflows/ci.yml`): job `test` (backend pytest, frontend typecheck/build)
  и job `e2e` с matrix `shard` 1/2 — `E2E_PORT` `8101`/`8102`, `E2E_DB`
  `./data/e2e-1.db`/`./data/e2e-2.db`, `npx playwright test --shard=<n>/2`, артефакты
  по shard.

Backend-настройки SSE и test-only reset (`APP_ENV=development`, `SSE_POLL_SECONDS=1.0`,
`SSE_HEARTBEAT_SECONDS=15.0`, `E2E_TEST_MODE=false`, `E2E_RESET_TOKEN=`) и контракт
эндпоинтов описаны в [`backend/README.md`](backend/README.md),
[`backend/.env.example`](backend/.env.example) и
[`specs/001-telegram-mini-app/contracts/api.md`](specs/001-telegram-mini-app/contracts/api.md).

## Оркестрация

Флоу описан в `ORCHESTRATION.md`. Агенты лежат в `.opencode/agents/`. Кратко:

`intake → grill-me → Spec Kit → approve plan → Orca implementer → independent review → fixes/regression + Playwright → scripts/check.sh → accept`.

## Что уже реализовано

- Проверка Telegram `initData` (HMAC-SHA256, `auth_date`, allowlist).
- API: summary, vacancies, vacancy detail, events, approvals, decisions, artifact edit,
  runs, sources, channels, settings, SSE.
- Идемпотентные решения, аудит событий, конфликт версий `409`.
- Frontend: 4 вкладки, экран апрува с редактированием, SSE с `Last-Event-ID` при
  реконнекте + polling fallback.
- Тесты backend: auth, API, переходы статусов, идемпотентность, SSE (`Last-Event-ID`,
  heartbeat, лимит соединений), test-only reset.
- E2E (Playwright): изолированная БД на прогон, reset перед каждым тестом, live SSE,
  polling fallback и reconnect-заголовок.

## Следующие шаги

- Подключить реальные адаптеры доставки (Gmail/SMTP, формы, Telegram).
- Добавить KZ-адаптеры источников (hh.kz API, Astana Hub, Workbench, Telegram).
- Интеграция с career-ops и локальным дашбордом апрувов.
