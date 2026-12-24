# Implementation Plan: 003 — SSE-тесты и изоляция E2E

**Branch**: `003-sse-e2e-isolation` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)
**Grill**: [grill.md](./grill.md)

> План оформлен по скиллу `writing-plans`. Поведенческие задачи идут в порядке
> TDD: падающий тест (test-writer/implementer) → RED → минимальная реализация →
> GREEN → полный прогон → рефакторинг.

## Goal

Довести SSE до тестируемого контракта (`Last-Event-ID`, настраиваемые poll/heartbeat,
чистое завершение, реальный лимит соединений), добавить test-only reset и сделать
Playwright E2E независимыми от порядка с шардингом в CI.

## Architecture

- Backend: настройки SSE/test-режима в `Settings`; `events.py` читает `Last-Event-ID`,
  клампит к максимуму, шлёт heartbeat по времени и завершается при disconnect/cancel;
  `test_support.py` подключается в `create_app` только при `E2E_TEST_MODE=true` и
  `APP_ENV != production`, сбрасывает таблицы в FK-безопасном порядке, `sqlite_sequence`,
  limiter и заново вызывает `seed_demo`.
- Frontend/E2E: `playwright.config.ts` параметризуется `E2E_PORT`, `E2E_DB`,
  `E2E_RESET_TOKEN`; общий `fixtures.ts` сбрасывает БД перед каждым тестом; `useEventStream`
  передаёт `Last-Event-ID` при реконнекте; добавляются live SSE и polling-fallback тесты.
- CI: отдельный job `test` и матрица `e2e` с двумя shard'ами, у каждого свой порт/БД.

## Tech Stack

Python 3.12+, FastAPI 0.115+, Pydantic 2.7+, pydantic-settings 2.3+, SQLAlchemy 2.0+,
Alembic 1.13+, httpx 0.27+, pytest 8+; React 19, TypeScript 7, Vite 8, Playwright 1.66+.
Актуальные API библиотек проверять через `docs-lookup` (Context7 или установленные
исходники/типы) перед реализацией.

## Global Constraints

- HITL: внешние действия только через approve; `EXECUTION_MODE=simulated` в тестах.
- Auth: `initData` HMAC, `auth_date`, allowlist не ослаблять; `DEV_MODE` только для
  локальных/E2E прогонов.
- Reset endpoint не существует при `E2E_TEST_MODE=false` или `APP_ENV=production`.
- Токен reset сравнивается через `hmac.compare_digest`; не логировать токен/initData.
- Logs не содержат PII/секретов; новые настройки — с дефолтами и в `.env.example`.
- Никаких изменений схемы БД и миграций в этой задаче; `backend/data/app.db` не трогать.
- Не менять `backend/tests/test_*.py` существующие проверки так, чтобы ослаблять
  контракт; новые тесты только добавлять/уточнять поведение.
- Не редактировать `.specify/`, `.opencode/**`, `career-ops/`, секреты.
- Коммит/push — только после отдельного подтверждения пользователя.

## Decisions from grill (подтверждаются Approve plan)

1. Локально `workers: 1` + reset перед каждым тестом; параллельность — через CI shards.
2. Лимит 5 SSE-соединений на пользователя из 002 сохраняется; покрывается реальным
   lifecycle-тестом (открыть → занять слот → 6-й/2-й при лимите 1 → 429 → закрыть →
   слот освободился).
3. Новые настройки `app_env` (default `development`), `sse_poll_seconds=1.0`,
   `sse_heartbeat_seconds=15.0`, `e2e_test_mode=false`, `e2e_reset_token=""`.
4. Reset: удаление всех таблиц в FK-безопасном порядке, сброс `sqlite_sequence`,
   очистка rate limiter (`RateLimiter.reset()`), `seed_demo` в одной сессии/транзакции;
   ответ `{"status": "reset"}`; неверный/пустой `X-E2E-Token` → 403; роут не подключён → 404.
5. SSE: заголовок `Last-Event-ID` приоритетнее query `last_event_id`; нечисловой ID
   игнорируется; без ID — старт с текущего максимума; ID больше максимума клампится к
   максимуму; `stream.connected` несёт `last_event_id`; heartbeat `: heartbeat\n\n`
   при простое дольше `SSE_HEARTBEAT_SECONDS`; чистый выход при disconnect/cancel;
   `useEventStream` отправляет `Last-Event-ID` при реконнекте.
6. CI: jobs `test` (backend pytest + frontend typecheck/build) и `e2e` (matrix shard 1/2,
   порты 8101/8102, БД `e2e-1.db`/`e2e-2.db`, `--shard=<n>/2`, артефакты по shard).

## Contracts (Contract-First, см. `architecture-guidelines`)

- Contract files for this task: `backend/app/schemas.py`, `backend/.env.example`
  (config), `specs/001-telegram-mini-app/contracts/api.md` (document SSE
  `Last-Event-ID`/heartbeat and `POST /api/v1/test/reset`), and `frontend/src/types.ts`
  only if a frontend API response type changes. `CONTRACTS` step: finalize these before
  implementation; internal `Settings` fields are documented in `.env.example`.
- New/changed endpoint `POST /api/v1/test/reset` uses explicit Pydantic schema
  `ResetResponse` (`status: Literal["reset"]`) and `response_model=ResetResponse` — no
  anonymous `dict`.
- Architecture boundaries for this task: backend router `test_support.py` is a thin HTTP
  adapter (token check + service call), reset logic lives in a service/helper (or module)
  with no FastAPI imports, rate-limiter reset via existing `RateLimiter.reset()`; SSE
  generator uses existing `Settings`/DB access through `request.app.state` and a small
  helper for parsing/clamping `Last-Event-ID` without leaking HTTP concerns into pure
  parsing logic. Frontend: `useEventStream` remains a hook (no fetch in components);
  E2E fixtures/tests stay in `frontend/e2e/`; no cross-component imports added.

## Interfaces (cross-task contract)

- `Settings`:
  - `app_env: str = "development"`
  - `sse_poll_seconds: float = 1.0`
  - `sse_heartbeat_seconds: float = 15.0`
  - `e2e_test_mode: bool = False`
  - `e2e_reset_token: str = ""`
- `GET /api/v1/events/stream`:
  - headers: `Accept: text/event-stream`, optional `Last-Event-ID: <int>`,
    `X-Telegram-Init-Data` when strict/dev auth requires it;
  - query: optional `last_event_id=<int>` fallback;
  - response: SSE frames `id: <Event.id>`, `event: <type>`, `data: <EventOut JSON>`;
    `event: stream.connected` with `data: {"last_event_id": <int>}`; heartbeat comment
    `: heartbeat`;
  - errors: 401/403 auth, 429 when SSE connection limit is exceeded.
- `POST /api/v1/test/reset` (only when enabled):
  - headers: `X-E2E-Token: <E2E_RESET_TOKEN>`;
  - 200 `{"status": "reset"}`; 403 missing/wrong token; 404 disabled/production.
- `RateLimiter.reset() -> None` already exists and clears buckets/connections.
- `frontend/playwright.config.ts` env: `E2E_PORT` (default `8001`), `E2E_DB`
  (default `./data/e2e.db`), `E2E_RESET_TOKEN` (default `e2e-reset-token`).
- `frontend/e2e/fixtures.ts`: exports `test` with auto `beforeEach` reset and `expect`.

## Review Focus

1. **Disconnect/leak:** закрытие SSE-клиента или `CancelledError` освобождает слот
   лимита (иначе после 5 реконнектов пользователь навсегда получает 429) — тест
   `test_sse_disconnect_releases_connection_slot` и реальный uvicorn-сервер.
2. **Reset safety:** reset не доступен в production/без токена; конкурентный доступ к
   БД/открытый SSE не роняет процесс — тесты `test_support` + E2E после reset.
3. **Last-Event-ID edge cases:** нечисловой, отрицательный, больше максимума — не 422/500
   и не дублирование старых событий — тесты `test_sse_invalid_last_event_ignored`,
   `test_sse_clamps_future_last_event_id`.
4. **Polling fallback:** при заблокированном SSE UI обновляется за ≤15 с — Playwright
   `polling-fallback.spec.ts`.
5. **CI shards:** каждый shard стартует со своим портом/БД и не зависит от порядка —
   `npx playwright test --shard=1/2` и `--shard=2/2` проходят на чистом окружении.

## Task 003-backend-tests (test-writer, RED)

**FR/SC:** FR-301..FR-308, SC-301, SC-303

**Files:**
- Create: `backend/tests/test_sse.py`
- Create: `backend/tests/test_test_support.py`
- Modify: `backend/tests/conftest.py` only if a shared helper is needed (no weakening of
  existing fixtures).

**Interfaces:**
- Consumes: существующие `make_test_app`, `upgrade_database`, `make_init_data` из
  `conftest.py`; `Settings` поля из раздела Interfaces.
- Produces: тесты, задающие контракт для `003-backend-core`.

**Steps (TDD):**
- [ ] В `test_sse.py` добавить fixture `live_server(app)` на реальном `uvicorn` с
  свободным портом (streaming/disconnect через TCP; `ASGITransport` не подходит для
  бесконечного потока) и настройками `sse_poll_seconds=0.02`,
  `sse_heartbeat_seconds=0.05` где нужно.
- [ ] Тесты SSE:
  - `test_sse_requires_auth_in_strict_mode` → 401 без `initData`;
  - `test_sse_delivers_new_event_after_connect` → после approve/decision через API поток
    отдаёт `event: action.sent` с `id` ≤ 2 с;
  - `test_sse_last_event_id_replays_only_newer` → header `Last-Event-ID=<A>` отдаёт
    только событие B (id > A), старые не дублируются;
  - `test_sse_query_last_event_id_fallback` → query `last_event_id=<A>` работает так же;
  - `test_sse_clamps_future_last_event_id` → `Last-Event-ID=999999` → `stream.connected`
    с текущим максимумом, старые события не приходят;
  - `test_sse_invalid_last_event_id_ignored` → `Last-Event-ID: abc` не 500/422, старт с
    текущего максимума;
  - `test_sse_heartbeat_emitted_when_idle` → при тишине приходит `: heartbeat` ≤ 1 с;
  - `test_sse_disconnect_releases_connection_slot` → при `rate_limit_sse_connections=1`
    второй поток → 429, после закрытия первого третий → 200/поток.
- [ ] Тесты reset:
  - `test_reset_returns_404_when_e2e_mode_disabled`;
  - `test_reset_returns_404_in_production_even_when_mode_enabled`
    (`app_env="production"`, `e2e_test_mode=True`);
  - `test_reset_returns_403_without_or_wrong_token` (нет заголовка и неверный токен);
  - `test_reset_restores_seeded_state_and_clears_rate_limits` → approve/decision меняет
    состояние, затем reset с верным токеном: 3 pending approval, 0 actions, снова
    доступны созданные seed-ID, limiter не блокирует (например, после исчерпания
    settings/decision лимита);
  - `test_reset_keeps_sse_reconnect_working` → после reset новый поток отдаёт
    `stream.connected` с актуальным максимумом (если тест стабилен; иначе перенести
    сценарий в E2E и явно отметить).
- [ ] Запустить `cd backend && uv run pytest tests/test_sse.py tests/test_test_support.py -q`
  и зафиксировать RED: падение из-за отсутствующих настроек/маршрута/`Last-Event-ID`,
  а не из-за ошибок тестов.
- [ ] Отчёт: список тестов, какая поломка ловится каждым, RED-вывод, что осталось
  implementer'у. Production-код не менять.

## Task 003-backend-core (implementer, GREEN)

**FR/SC:** FR-301..FR-308, SC-301, SC-303

**Files:**
- Modify: `backend/app/config.py`
- Modify: `backend/app/routers/events.py`
- Modify: `backend/app/schemas.py` (add `ResetResponse`)
- Create: `backend/app/routers/test_support.py`
- Modify: `backend/app/main.py`
- Modify: `backend/.env.example`
- Allow: `docs/adr/**`
- Do not edit: `backend/tests/**`

**Interfaces:**
- Consumes: RED-тесты `003-backend-tests`; `RateLimiter.reset()`;
  `seed_demo(db)`; `app.state.session_factory`, `app.state.settings`,
  `app.state.rate_limiter`.
- Produces: реализация контракта из раздела Interfaces; ADR для решений
  (test-only reset, SSE `Last-Event-ID`/heartbeat, конфигурируемые интервалы).

**Steps (TDD):**
- [ ] Запустить новые тесты и подтвердить RED (skipped не считать RED).
- [ ] `Settings`: добавить поля `app_env`, `sse_poll_seconds`, `sse_heartbeat_seconds`,
  `e2e_test_mode`, `e2e_reset_token`; обновить `backend/.env.example`.
- [ ] `events.py`: реализовать разбор `Last-Event-ID` (header → query fallback → max),
  кламп к максимуму, игнор нечислового, time-based heartbeat с
  `settings.sse_poll_seconds`/`settings.sse_heartbeat_seconds`, чистый выход по
  disconnect/`asyncio.CancelledError`; сохранить middleware rate limiting.
- [ ] `test_support.py`: `APIRouter` с `POST /test/reset`, `response_model=ResetResponse`;
  проверка `X-E2E-Token` через `hmac.compare_digest` (неверный/пустой → 403); логику
  сброса вынести в сервис/helper без FastAPI-зависимостей: удалить строки всех таблиц в
  FK-безопасном порядке (`actions`, `approvals`, `artifacts`, `contacts`, `events`,
  `vacancies`, `runs`, `sources`, `channels`, `settings`, `alerts`), сбросить
  `sqlite_sequence` при наличии, вызвать `rate_limiter.reset()`, `seed_demo(db)`,
  commit; вернуть `ResetResponse(status="reset")`. Оформить `# ADR:`-ссылку.
- [ ] `main.py`: подключать `test_support.router` под `/api/v1` только при
  `settings.e2e_test_mode and settings.app_env != "production"`; передать settings/app
  state как нужно.
- [ ] Создать ADR-заметки по шаблону и проставить `ADR:`-ссылки над символами.
- [ ] Прогнать `cd backend && uv run pytest` до полного зелёного (все старые + новые);
  при необходимости попросить test-writer уточнить тест только если тест противоречит
  спеке — не ослаблять контракт.
- [ ] Отчёт: RED→GREEN, изменённые файлы, ADR, полный прогон.

## Task 003-frontend-e2e (E2E worker)

**FR/SC:** FR-309..FR-311, SC-302, SC-304

**Files:**
- Modify: `frontend/playwright.config.ts`
- Create: `frontend/e2e/fixtures.ts`
- Modify: `frontend/e2e/miniapp.spec.ts`
- Create: `frontend/e2e/sse-live.spec.ts`
- Create: `frontend/e2e/polling-fallback.spec.ts`
- Modify: `frontend/src/hooks/useEventStream.ts`
- Allow: `docs/adr/**`
- Do not edit: `frontend/src/**` кроме `useEventStream.ts`.

**Interfaces:**
- Consumes: `POST /api/v1/test/reset` и env-контракт из раздела Interfaces.
- Produces: изолированные E2E-тесты; `useEventStream` отправляет `Last-Event-ID` при
  реконнекте.

**Steps (TDD):**
- [ ] Сначала зафиксировать RED для новой функции: запустить `npm run test:e2e` после
  добавления `sse-live`/`polling-fallback` и `fixtures` (тесты падают из-за отсутствия
  reset/env или SSE-обновления), либо для `useEventStream` проверить, что заголовок
  `Last-Event-ID` не отправляется при реконнекте (можно повторить сценарий с обрывом
  потока), и записать RED-вывод.
- [ ] `playwright.config.ts`: читать `E2E_PORT`, `E2E_DB`, `E2E_RESET_TOKEN`; удалять
  `data/e2e.db` (+wal/shm) для выбранной БД перед миграциями; webServer env:
  `DEV_MODE=true APP_ENV=development E2E_TEST_MODE=true E2E_RESET_TOKEN=... SEED_DEMO=true
  DATABASE_URL=sqlite:///<db>`; `alembic upgrade head`; uvicorn на `E2E_PORT`; `baseURL` по
  порту.
- [ ] `fixtures.ts`: auto fixture/`test.beforeEach` вызывает `POST /api/v1/test/reset` с
  `X-E2E-Token` и проверяет 200. Экспортировать `test`, `expect`.
- [ ] `miniapp.spec.ts`: импорт из `./fixtures`; убрать `mode: 'serial'` и зависимость
  от порядка; существующие сценарии работают на чистом состоянии.
- [ ] `sse-live.spec.ts`: dashboard показывает `Ждут апрува: 3`; через
  `request.post('/api/v1/approvals/1/decision', { data: { decision: 'approve',
  artifact_version: 1, idempotency_key: 'e2e-sse-1' } })` отправить approve; ожидать
  `Ждут апрува: 2` ≤ 5 с без reload.
- [ ] `polling-fallback.spec.ts`: `page.route('**/api/v1/events/stream', route =>
  route.abort())`; открыть dashboard; approve через API; ожидать `Ждут апрува: 2` ≤ 15 с
  (polling). Проверить, что тест не флакает (повторный прогон).
- [ ] `useEventStream.ts`: при реконнекте, если `lastEventId > 0`, добавить header
  `Last-Event-ID: String(lastEventId)`; не ломать текущую обработку `stream.connected`.
- [ ] Создать/обновить ADR при нетривиальных решениях (reset-fixture, параметры E2E,
  reconnect header) и `// ADR:`-ссылки.
- [ ] Прогнать `cd frontend && npm run typecheck && npm run test:e2e`; затем повторно
  `npm run test:e2e` (стабильность) и отдельный запуск одного теста из середины.

## Task 003-ci (implementer)

**FR/SC:** FR-312, SC-302

**Files:**
- Modify: `.github/workflows/ci.yml`

**Interfaces:**
- Consumes: env-контракт `E2E_PORT`/`E2E_DB`/`E2E_RESET_TOKEN`, `--shard` Playwright.
- Produces: CI с jobs `test` и `e2e` (matrix `shard: [1, 2]`).

**Steps:**
- [ ] Разделить job `test` (backend pytest, frontend typecheck, frontend build) и job
  `e2e` (зависит от `test`, matrix shard 1/2, свой `E2E_PORT` 8101/8102, своя БД
  `./data/e2e-1.db`/`./data/e2e-2.db`, `npx playwright test --shard=${{ matrix.shard }}/2`,
  артефакты с именем по shard).
- [ ] Убедиться, что `npm run test:e2e` не используется в CI вместо `npx playwright test
  --shard` (сборка выполняется отдельным шагом до shard-запуска).
- [ ] Отчёт: diff workflow, локальная эмуляция shard-запуска.

## Task 003-adr (implementer follow-up, if needed)

**Files:** `docs/adr/**` (только недостающие ADR и ссылки в разрешённых файлах).

**Steps:**
- [ ] Проверить, что решения по reset endpoint, SSE Last-Event-ID/heartbeat, E2E
  параметрам и реконнекту имеют ADR или `ADR: no new decisions`.
- [ ] Добавить недостающие ADR и `ADR:`-ссылки над символами по шаблону.

## Task 003-simplify (implementer, after green)

**Files:** те же allowed files, что у `003-backend-core` и `003-frontend-e2e`; без
изменения поведения и без новых зависимостей.

**Steps:**
- [ ] После зелёного полного набора пройти `code-simplifier`: удалить мёртвый код/
  неиспользуемые импорты/тестовые алиасы, заменить вложенные `if/else` на early return,
  убрать дублирование и преждевременные абстракции.
- [ ] После каждого шага запускать узкий и полный релевантный набор; при малейшем
  изменении поведения остановиться и оформить отдельный TDD-фикс.
- [ ] Отчёт: что упрощено и доказательство, что тесты остались зелёными.

## Task 003-review (independent reviewer)

**Files:** read-only.

**Steps:**
- [ ] Свежий ревьюер по `requesting-code-review`, `architecture-guidelines`,
  `security-audit`, `test-quality-review`, `code-simplifier` и
  `.opencode/agents/jobsearch-reviewer.md`: спека, конституция, контракты
  (`schemas.py`/`contracts/api.md`/`types.ts`), типизация/реестры/ошибки/границы,
  безопасность reset/токена/SSE/OWASP, тесты (mutation/tautology, edge cases,
  no over-mocking), чистота, ADR; вернуть P0/P1/P2, architecture/security/test-quality
  отчёты и `Declined to judge`.

## Task 003-diff-review (fresh read-only worker)

**Files:** read-only, no edits.

**Steps:**
- [ ] `pr-diff-reviewer`: проверить `git status --short`, `git diff --stat`,
  `git diff`, `git diff --check`; scope только allowed files, чужие модули не затронуты,
  нет новых зависимостей без разрешения, стиль/нейминг, тесты и RED/GREEN-доказательства,
  ADR/доки, секреты/PII, git-гигиена; вернуть PASS или P0/P1 findings.

## Task 003-docs

**Files:** `README.md`, `ORCHESTRATION.md` (раздел E2E env), `backend/.env.example`
(если не сделан в 003-backend-core), `specs/001-telegram-mini-app/contracts/api.md`.

**Steps:**
- [ ] Описать `E2E_PORT`, `E2E_DB`, `E2E_RESET_TOKEN`, `E2E_TEST_MODE`, `APP_ENV`,
  `SSE_POLL_SECONDS`, `SSE_HEARTBEAT_SECONDS` и новые E2E-тесты.
- [ ] Обновить `contracts/api.md`: SSE `Last-Event-ID`/heartbeat/`stream.connected`,
  `POST /api/v1/test/reset` (200/403/404, `ResetResponse`), если ещё не сделано в
  CONTRACTS-шаге.

## Verification

- [ ] `CONTRACTS` синхронны: `backend/app/schemas.py`, `contracts/api.md`,
  `frontend/src/types.ts` (или `types.ts` не меняется с причиной).
- [ ] `cd backend && uv run pytest` — все passed.
- [ ] `cd frontend && npm run typecheck && npm run build` — exit 0.
- [ ] `cd frontend && npm run test:e2e` — все passed, два прогона подряд без флаков.
- [ ] Отдельные прогоны одного E2E-теста из середины/в обратном порядке.
- [ ] `npx playwright test --shard=1/2` и `--shard=2/2` с разными `E2E_PORT`/`E2E_DB`
  (или подтверждение в CI после push).
- [ ] `./scripts/check.sh` — зелёный.
- [ ] ADR-заметки и `ADR:`-ссылки проверены; `git diff --check` чистый.
- [ ] `SIMPLIFY` выполнен без изменения поведения; тесты зелёные после каждого шага.
- [ ] `security-audit` и `test-quality-review` без P0/P1; mutation check приложен.
- [ ] `pr-diff-reviewer` PASS; scope соответствует allowed files.
- [ ] `architecture-guidelines` соблюдены (контракты синхронны, тонкие роутеры,
  типизированные схемы/ошибки, нет `any`/`@ts-ignore`/небезопасных `as`, границы
  модулей/срезов и verification loop выполнены).
