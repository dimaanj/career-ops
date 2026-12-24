# Implementation Plan: 004 — Telegram-бот, HTTPS-туннель, строгий auth

**Branch**: `004-telegram-real-auth-tunnel` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)
**Grill**: [grill.md](./grill.md) | **Contract delta**: [contracts/api.md](./contracts/api.md)
**Depends on**: `003-sse-e2e-isolation` (stacked/sequential after 003). Base = 003 branch/PR
until merged, then updated `main`; merge order `003 → 004`.

> План по `writing-plans` + `architecture-guidelines` + TDD. В каждой поведенческой задаче
> сначала RED-тест (test-writer/E2E writer), затем минимальная реализация, GREEN, полный
> прогон и рефакторинг. Код реализации в план не копируется.

## Goal

Сделать Mini App безопасным для реального Telegram: строгий `initData`-режим без
dev-заглушки, security headers, отдельный процесс бота с `web_app`-кнопкой и
PII-free `/status`/уведомлениями, локальный HTTPS-туннель и smoke, а также строгий
Playwright E2E — при сохранении текущих auth/rate-limit/observability/UI-ошибок.

## Architecture

- **Backend**: остаётся модульным монолитом FastAPI. Чистая логика (auth-валидация,
  security-headers builder, обработчики команд бота, polling-функции) не импортирует
  FastAPI/SQLAlchemy/httpx; HTTP/БД/Telegram-вызовы вынесены в тонкие адаптеры.
  Бот — отдельный процесс `python -m app.bot`, не запускается из `create_app`.
  Интеграция с Telegram Bot API скрыта за портом `TelegramBotApi` (fake в тестах,
  `HttpTelegramBotApi` на существующем `httpx`; aiogram не добавляется).
- **Модуль бота**: `backend/app/modules/telegram/` с публичным API только через
  `__init__.py`: `port.py` (Protocol + `TelegramBotApiError`), `handlers.py`
  (`IncomingMessage`, `OutgoingMessage`, `StatusSummary`, `StatusProvider`,
  `BotCommandHandler`), `client.py` (`HttpTelegramBotApi`), `status.py`
  (`SqlAlchemyStatusProvider`), `polling.py` (`poll_once`, `run_polling`),
  `notifications.py` (`ApprovalNotificationWatcher`). `backend/app/bot.py` — тонкий
  entrypoint (`run_bot`, `main`).
- **Security headers**: ASGI-middleware `backend/app/security_headers.py` самым внешним
  слоем, чтобы заголовки были и на 401/403/429/статие; Swagger-пути исключены из CSP.
- **Frontend/E2E**: production-код `frontend/src/**` не меняется (существующий
  error-banner/retry уже покрывает 401/403). Playwright 1.66 project-specific `webServer`:
  dev-проект из 003 и новый `strict-auth` проект на своём порту/БД; `frontend/e2e/initData.ts`
  генерирует подписанный `initData`; `frontend/e2e/strict-auth.spec.ts` использует
  `page.route` для заглушки `telegram-web-app.js` и `page.addInitScript` для
  `window.Telegram.WebApp.initData`. `frontend/e2e/fixtures.ts` из 003 переиспользуется
  (не редактируется).
- **Scripts/docs**: `scripts/dev-tunnel.sh` (cloudflared Quick Tunnel),
  `scripts/telegram_smoke.sh` (HTTPS/health/headers/strict 401), `docs/TELEGRAM_SETUP.md`.

## Tech Stack

- Python 3.12+, FastAPI 0.115+, Pydantic 2.7+, pydantic-settings 2.3+, SQLAlchemy 2.0+,
  Alembic 1.13+, `httpx` 0.29 (из `backend/uv.lock`, spec `>=0.27,<1.0`), pytest 8+.
- React 19, TypeScript strict, Vite 8, Playwright 1.66+ (project-specific `webServer`),
  Node.js 24 (CI).
- Внешние инструменты: `cloudflared` (Quick Tunnel), `curl`, `bash` (macOS/Linux/CI).
- Новых зависимостей нет: `backend/pyproject.toml`, `frontend/package.json`,
  `package-lock.json`, `uv.lock` не меняются. API библиотек проверять через `docs-lookup`
  (Context7/официальные доки/локальные исходники установленных версий) до кода.

## Global Constraints

- Конституция: HITL обязателен; внешние действия (email/форма/Telegram DM/LinkedIn)
  только после записанного approve; на MVP `EXECUTION_MODE=simulated`; бот не отправляет
  внешние письма/сообщения и не выполняет approval-действия.
- Auth/allowlist/approval/idempotency не ослаблять: `initData` HMAC, `auth_date`, TTL,
  future-tolerance 60 с, `ALLOWED_TELEGRAM_IDS`, private-chat-only для бота, пустой
  allowlist = fail closed. `initDataUnsafe` не авторизует.
- Никаких реальных токенов, реальных `initData`, Telegram-сессий или ПДн в репозитории,
  тестах, документации, фикстурах, логах. В тестах — `e2e-bot-token` и синтетические
  пользователи; `BOT_TOKEN`/`ADMIN_CHAT_ID`/`initData` не логируются.
- `TELEGRAM_BOT_ENABLED=false` по умолчанию; бот — отдельный процесс; API бота не стартует.
- `APP_ENV=production` + `DEV_MODE=true` и неизвестный `APP_ENV` → отказ старта API и бота.
- Security headers не ослабляют CSP (`unsafe-eval` запрещён), CORS не расширяется,
  `X-Frame-Options: DENY` не ставится, HSTS только для HTTPS/прокси; Swagger `/docs` не
  должен ломаться CSP.
- Существующие 002/003 инварианты сохраняются: rate limiting/auth-failure limit, SSE/reset,
  структурированные логи, `AlertNotifier` (его семантика `TELEGRAM_BOT_ENABLED` не
  меняется), `EXECUTION_MODE=simulated`, UI error banner/retry.
- Схема БД/миграции не меняются; `backend/app/schemas.py`, `frontend/src/types.ts` не
  меняются; API-эндпоинты не добавляются; webhook вне scope.
- Разрешённые файлы только из handoff; никаких коммитов/push/PR без отдельного approval
  пользователя; `specs/**` и `docs/adr/**` в planning не редактировались.
- Перед завершением — verification loop: `cd backend && uv run pytest`,
  `cd frontend && npm run typecheck`, `cd frontend && npm run build`,
  `cd frontend && npm run test:e2e`, `./scripts/check.sh`, `git diff --check`.

## Review Focus

| # | Риск | Тест(ы) / владелец |
|---|---|---|
| 1 | Auth bypass/500 на кривом `initData` (`user` не объект, `bool`/неположительный `id`) или утечка `initData`/токена в лог | `test_auth_rejects_user_payload_not_object`, `test_auth_rejects_boolean_user_id`, `test_auth_rejects_non_positive_user_id`, `test_auth_rejects_future_auth_date_over_60s`, `test_auth_failure_does_not_log_init_data`; T402/T404 |
| 2 | Утечка `BOT_TOKEN`/ПДн в ошибках адаптера, `/status`, уведомлениях или логах polling | `test_http_error_raises_typed_error_without_token`, `test_send_message_raises_on_api_ok_false_without_leaking_token`, `test_status_command_with_seeded_db_contains_counts_and_no_contact_fields`, `test_notifications_enabled_sends_pii_free_message_to_admin_chat`, `test_polling_survives_api_error_and_retries`; T402/T406/T407/T408 |
| 3 | Security headers отсутствуют на 401/429, ломают Telegram WebView/Swagger или HSTS не включается за HTTPS-прокси | `test_security_headers_present_on_api_response`, `test_security_headers_present_on_auth_error`, `test_hsts_only_over_https`, `test_security_headers_skip_swagger_docs`, `strict mode sends security headers allowing Telegram script`; T405/T413/T418 |
| 4 | Бот случайно запущен в API/при `false`, стартует с невалидным конфигом, обходит allowlist/отвечает в группе, polling падает/зацикливает update | `test_create_app_does_not_start_bot_process`, `test_run_bot_disabled_exits_without_polling`, `test_validate_bot_config_rejects_*`, `test_group_chat_message_is_ignored`, `test_empty_allowlist_refuses_all_users`, `test_polling_advances_offset_after_batch`, `test_polling_survives_api_error_and_retries`; T406/T407 |
| 5 | Strict E2E флачит/зависит от порядка или внешний `telegram-web-app.js` перезаписывает тестовый `initData`; туннель Quick Tunnel без SSE скрывает поломку обновлений UI | strict-проект на своём порту/БД + route-заглушка скрипта + reset fixture из 003; `test_dev_tunnel_script_prints_url_and_checks_health`, `test_smoke_script_passes_against_strict_stub`; polling fallback 003 остаётся зелёным; T403/T410/T411/T413/T417/T418 |

## Out of Scope

- Production-деплой, домен, Caddy, Docker, бэкапы/restore, entrypoint (P1-006).
- Webhook-endpoint бота / production webhook; MVP только polling.
- Серверные сессии/cookies/OAuth; third-party Ed25519-валидация `initData`.
- Интеграции hh.kz/Telethon/Hunter/Gmail/формы и любые внешние отправки (P1-005);
  approval-действия через бота; `EXECUTION_MODE` отличен от `simulated`.
- Deep links `startapp=approval_<id>`; уведомления о `action.failed` (кроме существующего
  `AlertNotifier`); настройка BotFather через API (`setChatMenuButton` не требуется —
  меню настраивает пользователь).
- Изменения API-схем/эндпоинтов, `backend/app/schemas.py`, `frontend/src/types.ts`,
  миграции БД, редизайн/перенос `frontend/src/**`, `scripts/check.sh`,
  `.github/workflows/ci.yml`, `README.md`, `ORCHESTRATION.md`, `specs/**` (кроме
  sync-контракта в T401), `docs/adr/README.md` (если индекс не требует обновления).
- Реальные токены/сессии/ПДн, live-smoke в CI, ручной прогон на устройствах (T418 —
  действие пользователя после Approve/реализации).

## Decisions from grill (подтверждаются Approve plan)

- Strict: `DEV_MODE=false` для staging/production; dev-тесты/E2E остаются на `DEV_MODE=true`;
  `initData` TTL 3600 (⚠️ подтвердить), future tolerance 60 с, без серверных сессий.
- Security headers: CSP/HSTS/Referrer-Policy/nosniff/robots; Swagger exempt; no
  `X-Frame-Options: DENY`.
- Bot: отдельный процесс `python -m app.bot`; прямой Bot API через `httpx` за портом
  `TelegramBotApi` (без `aiogram`/новых зависимостей); `TELEGRAM_BOT_ENABLED=false` дефолт;
  `/start`/`/app`/`/status`; allowlist + private chats; PII-free статус/уведомления;
  `TELEGRAM_NOTIFY_APPROVALS=false` дефолт (⚠️ подтвердить).
- Tunnel: `cloudflared` Quick Tunnel для локального стенда (⚠️ подтвердить); учитываем
  отсутствие SSE в Quick Tunnel → polling fallback из 003; production-домен — P1-006.
- E2E: строгий Playwright-проект поверх 003; фиктивный токен `e2e-bot-token`,
  `ALLOWED_TELEGRAM_IDS=42`, `APP_ENV=staging`, свой порт/БД, route-заглушка
  `telegram-web-app.js`.
- ⚠️ Открытые вопросы: bot name/URL/domain, `TELEGRAM_NOTIFY_APPROVALS`, tunnel choice,
  `initData` TTL, direct httpx vs aiogram (см. grill.md и финальный отчёт).

## Contracts (Contract-First, см. `architecture-guidelines`)

Contract delta зафиксирован в [contracts/api.md](./contracts/api.md). При старте
реализации T401 (CONTRACTS) синхронизирует:

- `specs/001-telegram-mini-app/contracts/api.md` — documented response headers и
  strict-auth/config behavior (без новых эндпоинтов/полей тел).
- `backend/.env.example` — новые/уточнённые env-переменные и комментарии.
- `backend/app/schemas.py` — **без изменений**; `frontend/src/types.ts` — **без изменений**.

**`CONTRACTS: none` для request/response body и frontend types** — 004 меняет только
response headers, runtime config/startup validation и добавляет отдельный процесс бота
без HTTP API. Новые/изменённые эндпоинты отсутствуют; `response_model`/Pydantic-схемы не
добавляются. Синхронизация `specs/**` и `.env.example` — задача T401 (stacked after 003).

## Interfaces (cross-task contract)

### Config / startup / auth (`backend/app/config.py`, `main.py`, `auth.py`)

- `Settings` поля 004: `app_base_url: str = ""`, `bot_polling_timeout_seconds: int = 25`,
  `telegram_notify_approvals: bool = False`. Потребляет из 003: `app_env: str =
  "development"`; существующие: `bot_token`, `allowed_telegram_ids`, `telegram_bot_enabled`,
  `admin_chat_id`, `dev_mode`, `init_data_ttl_seconds`, `allowed_ids` property.
- `validate_runtime_settings(settings: Settings) -> None` — `RuntimeError` если
  `settings.app_env not in {"development", "staging", "production"}` или
  (`settings.app_env == "production"` и `settings.dev_mode`). Вызывается первым в
  `create_app` (до engine/seed/logging side effects) и в `run_bot`.
- `validate_bot_config(settings: Settings) -> None` — no-op если
  `not settings.telegram_bot_enabled`; иначе `RuntimeError`, если пуст `bot_token`, пуст
  `allowed_ids`, `app_base_url` не начинается с `https://` (и не имеет host),
  `bot_polling_timeout_seconds` вне `1..60`, либо `telegram_notify_approvals` и пуст
  `admin_chat_id`.
- `create_app(settings)` вызывает `validate_runtime_settings`; порядок существующих
  middleware сохраняется, `SecurityHeadersMiddleware` регистрируется последним (внешний).
- `auth.validate_init_data(init_data, bot_token, ttl_seconds=3600, now=None) ->
  TelegramUser`: сигнатура сохраняется; добавляется `FUTURE_TOLERANCE_SECONDS = 60`;
  `user` обязан быть `dict`; `user.id` — `int`, не `bool`, `> 0`; ошибки → `InitDataError`
  (401), без логирования `initData`.

### Security headers (`backend/app/security_headers.py`)

- `SECURITY_HEADERS`/`build_security_headers(*, is_https: bool) -> dict[str, str]` — pure
  function with exact values из [contracts/api.md](./contracts/api.md) (CSP, nosniff,
  Referrer-Policy, X-Robots-Tag, HSTS при `is_https`; без `unsafe-eval`, без
  `X-Frame-Options`).
- `SecurityHeadersMiddleware(app, *, exempt_csp_paths: frozenset[str] = frozenset({"/docs",
  "/redoc", "/openapi.json"}))` — ASGI; на `http.response.start` заменяет/добавляет
  заголовки без дублей; `is_https` = `scope["scheme"] == "https"` или первый токен
  `X-Forwarded-Proto` (case-insensitive) равен `https`; учитывать `CF-Visitor` только
  после docs-lookup проверки (при необходимости — отдельный TDD-фикс).
- Заголовки присутствуют на 200/401/403/429/404 и статике; `/docs`, `/redoc`,
  `/openapi.json` получают остальные заголовки кроме CSP.

### Bot module (`backend/app/modules/telegram/`, public via `__init__.py`)

- `port.py`: `TelegramBotApiError(Exception)` (хранит `status_code`/`error_code`, не содержит
  токен/URL); `TelegramBotApi(Protocol)`:
  `async def send_message(chat_id: int, text: str, *, reply_markup: dict[str, Any] | None = None) -> None`;
  `async def get_updates(*, offset: int | None, timeout: int) -> list[dict[str, Any]]`.
- `handlers.py` (pure, без FastAPI/SQLAlchemy/httpx):
  - `IncomingMessage(chat_id: int, chat_type: str, user_id: int, text: str)`.
  - `OutgoingMessage(chat_id: int, text: str, reply_markup: dict[str, Any] | None = None)`.
  - `StatusSummary(approvals_pending: int, sent_actions: int = 0, last_run_status: str | None = None)`.
  - `StatusProvider(Protocol): def get_status(self) -> StatusSummary`.
  - `BotCommandHandler(*, allowed_user_ids: Collection[int], app_base_url: str,
    status_provider: StatusProvider)`; `handle_update(update: Mapping[str, Any]) ->
    OutgoingMessage | None`.
  - Команды: `/start`, `/app` (в т.ч. `/start@bot`) → текст + `inline_keyboard` с
    `{"text": ..., "web_app": {"url": app_base_url}}`; `/status` → строки с
    `approvals_pending`, `sent_actions`, `last_run_status` без ПДн; неизвестная команда/
    не-команда/не-private-чат → `None`; не-allowlist → короткий отказ без кнопки/данных;
    пустой allowlist → отказ всем.
- `client.py`: `HttpTelegramBotApi(bot_token: str, *, base_url: str =
  "https://api.telegram.org", timeout: float = 30.0, transport:
  httpx.AsyncBaseTransport | None = None)` реализует `TelegramBotApi`; `sendMessage` JSON
  (`chat_id`, `text`, `reply_markup`), `getUpdates` JSON (`offset` только если не None,
  `timeout`, `allowed_updates=["message"]`); проверка `response.is_success` и `payload["ok"]`;
  ошибки → `TelegramBotApiError` без токена; логи только fixed `event`/`method`/
  `error_type`/`status_code`.
- `status.py`: `SqlAlchemyStatusProvider(session_factory)` реализует `StatusProvider`:
  `Approval.status == "pending"` count, `Action.status == "sent"` count, последний `Run.status`;
  без имён/текстов/контактов.
- `polling.py`: `async def poll_once(api, handler, *, offset: int | None, timeout: int) ->
  int | None` (вызывает `get_updates`, обрабатывает updates, обновляет offset до
  `update_id + 1` до/после обработки, шлёт `send_message`, ловит ошибки update/send с
  логом `bot.update_failed`/`bot.send_failed`); `async def run_polling(api, handler, *,
  timeout: int, retry_delay: float = 5.0, sleep: Callable[[float], Awaitable[None]] =
  asyncio.sleep, notification_poll: Callable[[], Awaitable[object]] | None = None) -> None`
  (retry on API error with `bot.polling_failed`, clean return on `asyncio.CancelledError`).
- `notifications.py`: `ApprovalNotificationWatcher(session_factory, api, *, enabled: bool,
  admin_chat_id: str, app_base_url: str)`; `initialize()` ставит cursor на текущий максимум
  `Event.id`; `async poll_once() -> int` при `enabled` и непустом `admin_chat_id` шлёт
  PII-free сообщение (только тип события/текст + `web_app` кнопка на `app_base_url`) в
  `admin_chat_id` для новых `Event.type == "approval.created"`, не дублирует/не шлёт старые;
  при `disabled` — no-op; логи `bot.notification_sent`/`bot.notification_skipped` без ПДн.
- `backend/app/bot.py`: импортирует `validate_runtime_settings`/`validate_bot_config` из
  `app.config`; `run_bot(settings, *, api_factory: Callable[[Settings], TelegramBotApi] |
  None = None) -> int`, `main() -> int`; `if __name__ == "__main__": raise SystemExit(main())`.
  `run_bot`: `configure_logging(settings)`, затем `validate_runtime_settings`; при
  `telegram_bot_enabled=false` — лог `bot.disabled` и код 0 без фабрики/polling; иначе
  `validate_bot_config`; при `RuntimeError` — лог `bot.config_invalid` (без значений
  секретов) и код 1; успешный старт → polling и код 0. Логи fixed: `bot.disabled`,
  `bot.config_invalid`, `bot.polling_failed`, `bot.update_failed`, `bot.send_failed`,
  `bot.notification_sent`, `bot.notification_skipped`.

### Playwright / E2E (`frontend/playwright.config.ts`, `frontend/e2e/**`)

- Consumes 003: `E2E_PORT` (8001), `E2E_DB` (`./data/e2e.db`), `E2E_RESET_TOKEN`
  (`e2e-reset-token`), `frontend/e2e/fixtures.ts` (`test`, `expect`, auto reset).
- Produces: projects `dev` (`testIgnore: /strict-auth\.spec\.ts/`) и `strict-auth`
  (`testMatch: /strict-auth\.spec\.ts/`, свой `webServer`); strict env `E2E_STRICT_PORT`
  (8002), `E2E_STRICT_DB` (`./data/e2e-strict.db`), сервер: `DEV_MODE=false`,
  `APP_ENV=staging`, `BOT_TOKEN=e2e-bot-token`, `ALLOWED_TELEGRAM_IDS=42`,
  `E2E_TEST_MODE=true`, `E2E_RESET_TOKEN=e2e-reset-token`, `SEED_DEMO=true`,
  `EXECUTION_MODE=simulated`, `INIT_DATA_TTL_SECONDS=3600`; перед стартом — удаление
  `<db>`/`-wal`/`-shm`, `alembic upgrade head`, uvicorn, health URL по strict-порту.
- `frontend/e2e/initData.ts`: `buildInitData({ botToken, userId, authDate?, firstName?,
  username?, extra? }) -> string`; синтетические значения по умолчанию (`e2e-bot-token`,
  id 42/43, `e2e-query`, `E2E User`); HMAC по официальному алгоритму; `user` JSON compact,
  `URLSearchParams` кодирование; никаких реальных токенов/данных.
- Strict spec: `page.route('**/telegram-web-app.js', route =>
  route.fulfill({ status: 200, contentType: 'application/javascript', body: '' }))` до
  `page.goto`; `page.addInitScript` задаёт `window.Telegram = { WebApp: { initData,
  ready(){}, expand(){}, onEvent(){} } }`; assert response status + UI.

### Scripts

- `scripts/dev-tunnel.sh`: env `BACKEND_URL` (default `http://127.0.0.1:8000`),
  `CLOUDFLARED_BIN` (default `cloudflared`), `HEALTH_TIMEOUT_SECONDS` (default `30`);
  `command -v` проверка, старт `cloudflared tunnel --url "$BACKEND_URL"` с логом во
  временный файл, ожидание `https://<id>.trycloudflare.com`, polling `$URL/healthz` через
  `curl`, печать `HTTPS URL:` + BotFather hint (`/setmenubutton` → URL, `APP_BASE_URL=$URL`,
  Quick Tunnel URL меняется/без SSE → polling), держит процесс до Ctrl-C; trap cleanup;
  ошибки → ненулевой код + инструкция установки/запуска backend.
- `scripts/telegram_smoke.sh [BASE_URL]`/env `BASE_URL` (default
  `http://127.0.0.1:8000`), `EXPECT_STRICT_AUTH` (default `true`): проверяет `/healthz`
  JSON ok, `/` (`<title>Job Search Mini App</title>` + `telegram-web-app.js`), security
  headers (CSP с `https://telegram.org`, `nosniff`, `Referrer-Policy`; HSTS при `https://`),
  и 401 без `initData` на `/api/v1/summary`; на ошибке печатает конкретную проверку и
  выходит non-zero.

## Task Breakdown

### Task T401: CONTRACTS — env + response-header contract sync

**FR/SC:** FR-404, FR-412, FR-414, SC-403

**Files:**
- Modify: `specs/001-telegram-mini-app/contracts/api.md`
- Modify: `backend/.env.example`
- Already created by planning: `ongoing/P0-004-telegram-real-auth-tunnel/contracts/api.md`
- No change: `backend/app/schemas.py`, `frontend/src/types.ts` (`CONTRACTS: none — no API
  body/schema delta; headers/env only`)

**Interfaces:**
- Consumes: 003 env (`APP_ENV`, `E2E_*`, `SSE_*`) as already merged/stacked; planned keys
  из [contracts/api.md](./contracts/api.md).
- Produces: единый env/header contract для T404–T413; `specs/.../contracts/api.md` с
  описанием security headers, strict-auth edge behavior, bot process/notifications и E2E
  env.

**Steps (non-behavioral contract step):**
- [ ] Сверить `contracts/api.md` P0-004 с `specs/001-telegram-mini-app/contracts/api.md`;
  добавить в spec-контракт раздел про response headers/strict auth/config delta без
  изменения существующих эндпоинтов.
- [ ] Обновить `backend/.env.example`: `APP_BASE_URL=` (HTTPS placeholder/comment),
  `BOT_POLLING_TIMEOUT_SECONDS=25`, `TELEGRAM_NOTIFY_APPROVALS=false`, комментарии к
  `BOT_TOKEN`/`ALLOWED_TELEGRAM_IDS`/`TELEGRAM_BOT_ENABLED`/`ADMIN_CHAT_ID`, `BOT_NAME`
  как docs-only; не добавлять реальные значения.
- [ ] Проверить `git diff --check`; явно записать в отчёте `CONTRACTS: none` для
  `schemas.py`/`types.ts`.

### Task T402: Backend tests RED (test-writer)

**FR/SC:** FR-401–FR-405, FR-407, FR-408, FR-412–FR-418, SC-401, SC-403, SC-405, SC-406

**Files:**
- Create: `backend/tests/test_auth_edges.py`
- Create: `backend/tests/test_runtime_config.py`
- Create: `backend/tests/test_security_headers.py`
- Create: `backend/tests/test_bot_handlers.py`
- Create: `backend/tests/test_telegram_client.py`
- Create: `backend/tests/test_bot_polling.py`
- Create: `backend/tests/test_bot_config.py`
- Create: `backend/tests/test_bot_notifications.py`
- Create: `backend/tests/test_dev_scripts.py`
- Do not edit: `backend/tests/conftest.py`, existing tests, production code, scripts.

**Interfaces:**
- Consumes: интерфейсы из раздела Interfaces (`Settings` fields, `validate_runtime_settings`,
  `validate_bot_config`, `SecurityHeadersMiddleware`, `app.modules.telegram` public API,
  env/script contracts).
- Produces: падающие тесты, задающие контракт для T404–T412.

**Test names (какую поломку ловят):**
- `test_auth_edges.py`: `test_auth_rejects_user_payload_not_object` (500 вместо 401),
  `test_auth_rejects_boolean_user_id` (bool проходит как int),
  `test_auth_rejects_non_positive_user_id`, `test_auth_accepts_extra_signed_fields`,
  `test_auth_rejects_future_auth_date_over_60s`, `test_auth_rejects_missing_hash_and_user`,
  `test_auth_failure_does_not_log_init_data` (утечка initData/токена),
  `test_strict_mode_with_empty_bot_token_returns_401`.
- `test_runtime_config.py`: `test_create_app_refuses_production_with_dev_mode` (guard
  отсутствует), `test_create_app_refuses_unknown_app_env`,
  `test_create_app_allows_production_strict_mode`,
  `test_create_app_does_not_start_bot_process` (бот не должен стартовать в API).
- `test_security_headers.py`: `test_security_headers_present_on_api_response`,
  `test_security_headers_present_on_auth_error` (middleware порядок/401),
  `test_security_headers_present_on_healthz`, `test_hsts_only_over_https`,
  `test_security_headers_preserve_request_id`, `test_security_headers_skip_swagger_docs`,
  `test_csp_has_no_unsafe_eval_and_allows_telegram_script`.
- `test_bot_handlers.py`: `test_start_returns_web_app_button_to_app_base_url`,
  `test_app_command_same_as_start`, `test_command_with_bot_username_suffix_is_recognized`,
  `test_non_allowlisted_user_gets_refusal_without_data_or_button`,
  `test_empty_allowlist_refuses_all_users`, `test_group_chat_message_is_ignored`,
  `test_status_returns_summary_without_pii`, `test_status_command_with_seeded_db_contains_counts_and_no_contact_fields`,
  `test_unknown_command_is_ignored`, `test_non_command_text_ignored`,
  `test_pure_bot_logic_has_no_framework_imports` (AST: handlers/port/polling без
  fastapi/sqlalchemy/httpx).
- `test_telegram_client.py`: `test_send_message_posts_to_bot_api_with_token_path_and_payload`,
  `test_get_updates_passes_offset_timeout_and_allowed_updates`,
  `test_send_message_raises_on_api_ok_false_without_leaking_token`,
  `test_http_error_raises_typed_error_without_token` (httpx.MockTransport; никаких сетевых
  вызовов; токен не в ошибке/логе).
- `test_bot_polling.py`: `test_poll_once_dispatches_update_and_advances_offset`,
  `test_polling_advances_offset_after_batch`,
  `test_polling_skips_non_message_and_malformed_updates`,
  `test_polling_survives_api_error_and_retries`,
  `test_polling_survives_handler_and_send_errors`,
  `test_polling_stops_cleanly_on_cancel` (fake API + fake sleep, без реального ожидания).
- `test_bot_config.py`: `test_validate_bot_config_noop_when_disabled`,
  `test_validate_bot_config_rejects_missing_token`,
  `test_validate_bot_config_rejects_empty_allowlist`,
  `test_validate_bot_config_rejects_non_https_app_base_url`,
  `test_validate_bot_config_rejects_polling_timeout_out_of_range`,
  `test_validate_bot_config_rejects_notifications_without_admin_chat_id`,
  `test_run_bot_disabled_exits_without_polling` (fake factory не вызван, лог `bot.disabled`),
  `test_run_bot_config_error_logs_without_token` (`bot.config_invalid`, токена нет в логах).
- `test_bot_notifications.py`: `test_notifications_disabled_by_default_sends_nothing`,
  `test_notifications_enabled_sends_pii_free_message_to_admin_chat` (нет email/названий/
  текстов из seed, есть web_app button), `test_notifications_do_not_resend_and_skip_old_events`,
  `test_notifications_skip_without_admin_chat_id`.
- `test_dev_scripts.py`: `test_dev_tunnel_script_requires_cloudflared` (нет бинарника →
  ненулевой код + инструкция; fake env `CLOUDFLARED_BIN`),
  `test_dev_tunnel_script_prints_url_and_checks_health` (fake `cloudflared` + fake `curl`
  через `PATH`; URL и BotFather hint, вызов `$URL/healthz`),
  `test_smoke_script_passes_against_strict_stub` (локальный stub HTTP-сервер: healthz,
  title/telegram script, headers, 401),
  `test_smoke_script_fails_when_telegram_script_missing`,
  `test_smoke_script_fails_on_non_401_strict_api`.

**Steps (TDD RED):**
- [ ] Написать перечисленные тесты, используя существующие `conftest` helpers
  (`upgrade_database`, `make_test_app`, `strict_client`, `make_init_data`) без ослабления
  существующих фикстур; для новых тестовых app/settings — локальные helper-функции внутри
  новых файлов.
- [ ] Запустить `cd backend && uv run pytest tests/test_auth_edges.py
  tests/test_runtime_config.py tests/test_security_headers.py tests/test_bot_handlers.py
  tests/test_telegram_client.py tests/test_bot_polling.py tests/test_bot_config.py
  tests/test_bot_notifications.py tests/test_dev_scripts.py -q`.
- [ ] Зафиксировать RED: assertion failures по auth/prod guard/headers; ожидаемый
  `ModuleNotFoundError`/`FileNotFoundError` для ещё не созданных модулей/скриптов; не
  допускать падений из-за опечаток в тестах/фикстурах.
- [ ] Отчёт: список тестов, какую поломку ловит каждый, RED-вывод, какие файлы ожидает
  implementer. Production-код не менять.

### Task T403: Strict E2E infra + tests RED (E2E writer)

**FR/SC:** FR-411, FR-412, FR-417, SC-401, SC-405, SC-407

**Files:**
- Modify: `frontend/playwright.config.ts`
- Create: `frontend/e2e/initData.ts`
- Create: `frontend/e2e/strict-auth.spec.ts`
- Create: `docs/adr/0018-004-strict-e2e-signed-initdata.md` (ADR; can be finalized in T413)
- Do not edit: `frontend/src/**`, `frontend/e2e/fixtures.ts`, `frontend/e2e/miniapp.spec.ts`,
  `frontend/e2e/sse-live.spec.ts`, `frontend/e2e/polling-fallback.spec.ts` (003-owned;
  consume only).

**Interfaces:**
- Consumes: env `E2E_PORT`/`E2E_DB`/`E2E_RESET_TOKEN`, `fixtures.ts` (`test`,`expect`, auto
  reset) из 003; planned `initData.ts`/strict env из Interfaces.
- Produces: строгий Playwright-проект и подписанные фикстуры; RED-тест на CSP/headers
  (и контрактные 200/401/403).

**Strict spec tests:**
- `strict mode with valid signed initData shows dashboard` — 200, «Обзор» и
  «Ждут апрува: 3».
- `strict mode without initData shows auth error banner` — API `/api/v1/summary` 401,
  кнопка «Повторить» видима, «Обзор»/«Ждут апрува» отсутствуют.
- `strict mode with tampered signature shows auth error banner` — `buildInitData` с
  неверным токеном → 401 + баннер.
- `strict mode with valid signature for foreign user id is forbidden` — userId 43 → 403 +
  баннер, данных нет.
- `strict mode sends security headers allowing Telegram script` — response headers:
  CSP содержит `script-src 'self' https://telegram.org`, нет `unsafe-eval`;
  `X-Content-Type-Options: nosniff`; `Referrer-Policy`; `X-Frame-Options` не `DENY`;
  страница содержит `telegram-web-app.js`.

**Setup details / docs-lookup:**
- [ ] Проверить по `docs-lookup` (Playwright 1.66 / установленный `@playwright/test`)
  project-specific `webServer` и `projects.testMatch/testIgnore`: dev-проект с
  `testIgnore: /strict-auth\.spec\.ts/`, strict-проект с `testMatch:
  /strict-auth\.spec\.ts/` и своим `webServer`; перенести dev `webServer` из 003 в
  `dev`-проект без изменения его env/поведения (top-level можно оставить только если
  project-specific недоступен в установленной версии — зафиксировать в отчёте).
- [ ] Strict `webServer`: команда удаляет `E2E_STRICT_DB` (+wal/shm), экспортирует
  `DEV_MODE=false APP_ENV=staging BOT_TOKEN=e2e-bot-token ALLOWED_TELEGRAM_IDS=42
  E2E_TEST_MODE=true E2E_RESET_TOKEN=e2e-reset-token SEED_DEMO=true
  EXECUTION_MODE=simulated INIT_DATA_TTL_SECONDS=3600
  DATABASE_URL=sqlite:///<E2E_STRICT_DB>`, `alembic upgrade head`, `uvicorn` на
  `E2E_STRICT_PORT`; `url` — `http://127.0.0.1:<port>/healthz`; `reuseExistingServer:
  false`.
- [ ] `initData.ts`: реализовать `buildInitData` (HMAC-SHA256, key `WebAppData` → bot
  token; отсортированный data-check-string `key=value` без `hash`; URLSearchParams;
  синтетические значения, реальные токены запрещены).
- [ ] В strict spec: `page.route('**/telegram-web-app.js', ...)` пустая заглушка **до**
  `page.goto`, `page.addInitScript` с `window.Telegram.WebApp.initData`; для 401/403
  проверять статус ответа `/api/v1/summary` и UI error-state (кнопка «Повторить»,
  отсутствие заголовка «Обзор»); для 200 — «Обзор»/«Ждут апрува: 3»; не использовать
  `waitForTimeout`/CSS-классы как селекторы.
- [ ] RED: `cd frontend && npm run build && npx playwright test --project=strict-auth`.
  Ожидаемо: тесты 200/401/403 проходят на существующей auth, а
  `strict mode sends security headers allowing Telegram script` падает из-за отсутствия
  CSP/заголовков (или отсутствия strict-конфига до его добавления). Зафиксировать RED
  именно на новом поведении; не ослаблять assert, чтобы получить зелёный.
- [ ] Отчёт: RED-вывод, список тестов, конфиг ports/DB, дальнейший GREEN после T405.

### Task T404: Runtime config, startup guard, auth edge hardening (backend-core, GREEN)

**FR/SC:** FR-401, FR-402, FR-403, FR-405, FR-412, SC-403

**Files:**
- Modify: `backend/app/config.py`
- Modify: `backend/app/main.py`
- Modify: `backend/app/auth.py`
- Do not edit: `backend/tests/**`, `security_headers.py` (T405), bot module/`bot.py`
  (T406–T408), frontend, scripts, ADR files.

**Interfaces:**
- Consumes: RED-тесты `test_auth_edges.py`, `test_runtime_config.py`; `Settings` из 003
  (`app_env`), существующие `bot_token`, `allowed_telegram_ids`, `dev_mode`,
  `init_data_ttl_seconds`.
- Produces: поля `app_base_url`, `bot_polling_timeout_seconds`,
  `telegram_notify_approvals`; `validate_runtime_settings`; `validate_bot_config`;
  вызов guard в `create_app`; исправленная `validate_init_data`.

**Steps (TDD):**
- [ ] Запустить `cd backend && uv run pytest tests/test_auth_edges.py
  tests/test_runtime_config.py -q`; подтвердить RED (assertion failures, не import/typo).
- [ ] `config.py`: добавить поля 004; реализовать `validate_runtime_settings` и
  `validate_bot_config` (точные условия из Interfaces/contracts); не менять семантику
  существующих полей и `allowed_ids`.
- [ ] `main.py`: вызвать `validate_runtime_settings(app_settings)` до `configure_logging`/
  engine/seed/alerts; не запускать бота из API.
- [ ] `auth.py`: `FUTURE_TOLERANCE_SECONDS = 60`; отклонять не-объектный `user` и
  `bool`/неположительный `user.id` как `InitDataError` (401); сохранить HMAC/TTL/future
  проверки и отсутствие логирования `initData`; добавить `# ADR:`-ссылку на 0014.
- [ ] Узкий GREEN: `cd backend && uv run pytest tests/test_auth_edges.py
  tests/test_runtime_config.py -q`; затем полный `cd backend && uv run pytest`.
- [ ] Рефакторинг без изменения поведения; тесты остаются зелёными. Отчёт: RED→GREEN,
  файлы, полный прогон.

### Task T405: Security headers middleware (backend-core, GREEN)

**FR/SC:** FR-404, FR-417, SC-405, SC-403

**Files:**
- Create: `backend/app/security_headers.py`
- Modify: `backend/app/main.py` (регистрация middleware последним/внешним после
  существующих middleware; не ломать порядок 003)
- Create: `docs/adr/0015-004-security-headers.md` (в T409 или сразу; один владелец
  `backend-core`)

**Interfaces:**
- Consumes: RED-тесты `test_security_headers.py`; `Settings`/ASGI scope.
- Produces: `build_security_headers(is_https)`, `SecurityHeadersMiddleware`; заголовки
  из [contracts/api.md](./contracts/api.md); CSP-exempt для `/docs`, `/redoc`,
  `/openapi.json`.

**Steps (TDD):**
- [ ] `cd backend && uv run pytest tests/test_security_headers.py -q` → RED (нет
  заголовков).
- [ ] `docs-lookup`: проверить по установленным FastAPI/Starlette исходникам/докам порядок
  middleware и корректную замену заголовков в ASGI `http.response.start`; проверить
  Cloudflare Tunnel origin headers (`X-Forwarded-Proto`/`CF-Visitor`) по докам; если
  `CF-Visitor` нужен — оформить как отдельный TDD-шаг/тест (не выдумывать).
- [ ] Реализовать pure `build_security_headers` и ASGI middleware; регистрировать
  последним (`app.add_middleware(SecurityHeadersMiddleware, ...)` после RequestId) так,
  чтобы заголовки были на 401/403/429/404/SSE/статике и сохранялся `X-Request-ID`.
- [ ] `# ADR: docs/adr/0015-004-security-headers.md` над middleware/константами.
- [ ] Узкий GREEN `pytest tests/test_security_headers.py -q`; полный `cd backend && uv run pytest`.
- [ ] Отчёт: exact headers, порядок middleware, docs-lookup источник/вывод, GREEN.

### Task T406: Telegram bot core module — port, handlers, status, HTTP adapter (backend-core, GREEN)

**FR/SC:** FR-406, FR-407, FR-412, FR-416, SC-406

**Files:**
- Create: `backend/app/modules/__init__.py`
- Create: `backend/app/modules/telegram/__init__.py`
- Create: `backend/app/modules/telegram/port.py`
- Create: `backend/app/modules/telegram/handlers.py`
- Create: `backend/app/modules/telegram/client.py`
- Create: `backend/app/modules/telegram/status.py`
- Create ADR `docs/adr/0016-004-telegram-bot-process-port.md` (finalize T409)
- Do not edit: `backend/tests/**`, frontend, scripts.

**Interfaces:**
- Consumes: RED-тесты `test_bot_handlers.py`, `test_telegram_client.py`; `Settings`
  (`bot_token`, `allowed_ids`, `app_base_url`), существующие `models`/`database`.
- Produces: публичный API модуля (re-export через `__init__.py`) из раздела Interfaces;
  `HttpTelegramBotApi`; `SqlAlchemyStatusProvider`; fake-адаптер не требуется в production
  (используется в тестах).

**Steps (TDD):**
- [ ] `cd backend && uv run pytest tests/test_bot_handlers.py tests/test_telegram_client.py -q`
  → RED (ModuleNotFoundError/assertions).
- [ ] `docs-lookup`: сверить `sendMessage`/`getUpdates`/`WebAppInfo` с официальной Bot API
  (уже проверено в grill; повторить точные JSON-поля), проверить `httpx` 0.29
  `AsyncClient`/`MockTransport`/timeout по установленному пакету.
- [ ] Реализовать `port.py` (`Protocol` + `TelegramBotApiError`), `handlers.py` (чистая
  логика: parse update, allowlist, private-only, команды, web_app button, PII-free
  status), `status.py` (SQLAlchemy adapter counts/status only), `client.py` (httpx JSON
  adapter, `ok`/HTTP error handling, без токена в ошибках/логах).
- [ ] `handlers.py`/`port.py` не импортируют FastAPI/SQLAlchemy/httpx; `status.py` —
  адаптер; `client.py` — адаптер; публичный `__init__.py` реэкспортирует нужное.
- [ ] `# ADR:`-ссылки на 0016 над `TelegramBotApi`, `BotCommandHandler`,
  `HttpTelegramBotApi`.
- [ ] Узкий GREEN по двум файлам тестов; полный `cd backend && uv run pytest`.
- [ ] Отчёт: RED→GREEN, список файлов, тесты, docs-lookup вывод.

### Task T407: Bot polling loop + entrypoint + config fail-fast (backend-core, GREEN)

**FR/SC:** FR-408, FR-415, FR-416, SC-406

**Files:**
- Create: `backend/app/modules/telegram/polling.py`
- Create: `backend/app/bot.py`
- Modify: `backend/app/modules/telegram/__init__.py` (публичный экспорт polling)
- Create ADR `docs/adr/0016-004-telegram-bot-process-port.md` (link in `bot.py`)

**Interfaces:**
- Consumes: RED-тесты `test_bot_polling.py`, `test_bot_config.py`,
  `test_create_app_does_not_start_bot_process`; `TelegramBotApi`, `BotCommandHandler`,
  `SqlAlchemyStatusProvider`, `settings`.
- Produces: `poll_once`, `run_polling`, `run_bot(settings, api_factory=None) -> int`,
  `main() -> int`, `python -m app.bot`; fixed log events; fail-fast config validation.

**Steps (TDD):**
- [ ] `cd backend && uv run pytest tests/test_bot_polling.py tests/test_bot_config.py
  tests/test_runtime_config.py -q` → RED.
- [ ] Реализовать `poll_once`/`run_polling`: long polling с `timeout` и
  `allowed_updates=["message"]`; offset = `update_id + 1`; обработка ошибок API/handler/
  send с логами без токена; clean return по `asyncio.CancelledError`; retry с
  `retry_delay`/инжектируемым `sleep`; вызов `notification_poll` если передан.
- [ ] `bot.py`: `run_bot` — `configure_logging(settings)`, `validate_runtime_settings`;
  при `telegram_bot_enabled=false` → лог `bot.disabled`, код 0, фабрика API не вызывается;
  иначе `validate_bot_config`, при `RuntimeError` → лог `bot.config_invalid` (без значений
  секретов) и код 1; успешный старт → engine/session_factory, handler/status provider,
  `HttpTelegramBotApi` (timeout = polling timeout + 5), watcher если уведомления включены,
  `asyncio.run(run_polling(...))`, `engine.dispose()`, код 0. `main()` загружает
  `get_settings()` и возвращает `run_bot(settings)`; `__main__` entrypoint.
- [ ] `backend/app/bot.py` импортирует только публичный API `app.modules.telegram`;
  API-процесс (`main.py`) не импортирует/не запускает `bot.py`.
- [ ] `# ADR:`-ссылки на 0016 над `run_polling`/`run_bot`; при необходимости 0014 над
  `validate_bot_config`.
- [ ] Узкий GREEN; полный `cd backend && uv run pytest`.
- [ ] Отчёт: RED→GREEN, тесты, лог-события, поведение disabled/fail-fast.

### Task T408: Bot approval notifications (backend-core, GREEN)

**FR/SC:** FR-413, FR-414, SC-406, SC-403

**Files:**
- Create: `backend/app/modules/telegram/notifications.py`
- Modify: `backend/app/modules/telegram/__init__.py` (реэкспорт watcher)
- Modify: `backend/app/bot.py` (создать/инициализировать watcher и передать
  `notification_poll` только при `telegram_notify_approvals=true`)
- Create ADR `docs/adr/0017-004-bot-approval-notifications.md`

**Interfaces:**
- Consumes: RED-тесты `test_bot_notifications.py`; `Event` (`type == "approval.created"`),
  `session_factory`, `TelegramBotApi`, `settings.telegram_notify_approvals`,
  `settings.admin_chat_id`, `settings.app_base_url`.
- Produces: `ApprovalNotificationWatcher` (`initialize`, `poll_once`); PII-free
  уведомления владельцу; дефолт false.

**Steps (TDD):**
- [ ] `cd backend && uv run pytest tests/test_bot_notifications.py -q` → RED.
- [ ] Реализовать watcher: `initialize()` ставит cursor на текущий max `Event.id`;
  `poll_once()` при `enabled` и `admin_chat_id` выбирает новые `Event` с
  `type=="approval.created"` и `id > cursor`, отправляет сообщение только с типом
  события/текстом и `web_app`-кнопкой на `app_base_url` в `admin_chat_id`, двигает cursor
  (в т.ч. при отсутствии `approval_id`/ошибке отправки — без бесконечного цикла);
  `enabled=false`/пустой `admin_chat_id` → no-op + `bot.notification_skipped` (без ПДн).
- [ ] В `bot.py` включать watcher только при `settings.telegram_notify_approvals`;
  `initialize()` до polling; при `false` watcher/notification_poll не создаются.
- [ ] `# ADR:`-ссылка на 0017 над `ApprovalNotificationWatcher`.
- [ ] Узкий GREEN; полный `cd backend && uv run pytest`.
- [ ] Отчёт: RED→GREEN, доказательство отсутствия ПДн в тексте/логах.

### Task T409: ADR notes 0014–0017 and code links (backend-core)

**FR/SC:** FR-404, FR-405, FR-412–FR-417, SC-403, SC-405, SC-406 (ADR gate)

**Files:**
- Create: `docs/adr/0014-004-strict-runtime-auth-guard.md`
- Create: `docs/adr/0015-004-security-headers.md`
- Create: `docs/adr/0016-004-telegram-bot-process-port.md`
- Create: `docs/adr/0017-004-bot-approval-notifications.md`
- Modify: `# ADR:`-ссылки в разрешённых backend-файлах (config/auth/security_headers/
  modules/bot)
- Do not edit: `docs/adr/README.md` unless index needs it (не обязательно).

**Steps:**
- [ ] Оформить каждый ADR по `docs/adr/TEMPLATE.md` (Статус/Дата/Задача `004-telegram`/
  Спека/Контекст/Решение/Альтернативы/Последствия/Ссылки в коде/Связанные ADR); без
  токенов/ПДн/длинных транскриптов кода.
- [ ] Проверить, что каждая `# ADR:`-ссылка ведёт на существующий файл и стоит над
  символом/декоратором без пустой строки; перечислить ссылки в отчёте.
- [ ] Зафиксировать: если 003 использует иное число ADR — перенумеровать 0014–0019 перед
  merge по правилу из раздела ADR.

### Task T410: `scripts/dev-tunnel.sh` (scripts-docs, GREEN)

**FR/SC:** FR-409, SC-404

**Files:**
- Create: `scripts/dev-tunnel.sh` (executable, `chmod +x`)
- Create ADR `docs/adr/0019-004-local-tunnel-cloudflared.md` (совместно с T412)

**Interfaces:**
- Consumes: RED-тесты `test_dev_scripts.py` (`requires_cloudflared`,
  `prints_url_and_checks_health`); env `BACKEND_URL`, `CLOUDFLARED_BIN`,
  `HEALTH_TIMEOUT_SECONDS`.
- Produces: скрипт, печатающий HTTPS URL и BotFather hint после 200 `/healthz`; ошибки —
  non-zero с понятной инструкцией; держит туннель до Ctrl-C, cleanup trap.

**Steps (TDD):**
- [ ] `cd backend && uv run pytest tests/test_dev_scripts.py -q` → RED (скрипт
  отсутствует).
- [ ] `docs-lookup`: сверить `cloudflared tunnel --url` и install URL с официальной
  документацией (уже проверено в grill); не использовать непроверенные флаги; учесть
  вывод URL в stdout/stderr (`> log 2>&1`).
- [ ] Реализовать скрипт: `set -euo pipefail`; проверка `command -v "$CLOUDFLARED_BIN"`
  (и `curl`), иначе install hint (`https://developers.cloudflare.com/tunnel/downloads/`)
  и exit 1; временный лог + trap cleanup; запуск cloudflared в фоне; ожидание regex
  `https://[a-z0-9-]+\.trycloudflare\.com`; polling `$URL/healthz` до 200 или timeout
  (ошибка с подсказкой запустить backend); печать URL, подсказки `/setmenubutton`/
  `APP_BASE_URL=$URL`, предупреждения про смену URL и отсутствие SSE в Quick Tunnel
  (polling fallback); `wait` за cloudflared.
- [ ] `bash -n scripts/dev-tunnel.sh`; `chmod +x`; узкий GREEN; отчёт.
- [ ] ADR 0019: cloudflared local stand, альтернативы, последствия (нет SSE/URL меняется),
  ссылка на скрипт.

### Task T411: `scripts/telegram_smoke.sh` (scripts-docs, GREEN)

**FR/SC:** FR-418, SC-404, SC-402 (automatable part), SC-405

**Files:**
- Create: `scripts/telegram_smoke.sh` (executable, `chmod +x`)

**Interfaces:**
- Consumes: RED-тесты `test_dev_scripts.py` (`smoke_script_passes_against_strict_stub`,
  `fails_when_telegram_script_missing`, `fails_on_non_401_strict_api`); `BASE_URL`,
  `EXPECT_STRICT_AUTH`.
- Produces: smoke-скрипт с проверками healthz/title/telegram script/headers/strict 401.

**Steps (TDD):**
- [ ] `pytest tests/test_dev_scripts.py -k smoke -q` → RED.
- [ ] Реализовать проверки (curl/sed/grep, без jq-зависимости; понятные сообщения об
  ошибках, non-zero при любой поломке): healthz 200 + JSON ok; `/` 200 + title +
  `telegram-web-app.js`; заголовки CSP/nosniff/Referrer-Policy, HSTS при `https://`;
  при `EXPECT_STRICT_AUTH=true` — `/api/v1/summary` без initData ровно 401; успешный вывод
  с напоминанием ручного чек-листа устройств.
- [ ] `bash -n`; `chmod +x`; узкий GREEN; отчёт.

### Task T412: `docs/TELEGRAM_SETUP.md` + ADR 0019 (scripts-docs)

**FR/SC:** FR-410, SC-402, SC-404

**Files:**
- Create: `docs/TELEGRAM_SETUP.md`
- Create: `docs/adr/0019-004-local-tunnel-cloudflared.md` (если не создан в T410)

**Steps:**
- [ ] Описать: BotFather (`/newbot`, токен → локальный `backend/.env`, `/setmenubutton`
  на `APP_BASE_URL`, при желании Main Mini App); таблицу env без секретов (`APP_ENV`,
  `DEV_MODE=false`, `BOT_TOKEN`, `ALLOWED_TELEGRAM_IDS`, `APP_BASE_URL`, `ADMIN_CHAT_ID`,
  `TELEGRAM_BOT_ENABLED=false` by default, `TELEGRAM_NOTIFY_APPROVALS=false`,
  `INIT_DATA_TTL_SECONDS=3600`); сборку frontend/миграции/запуск API; запуск
  `./scripts/dev-tunnel.sh` и обновление `APP_BASE_URL`; запуск бота
  `cd backend && uv run python -m app.bot` (только при `TELEGRAM_BOT_ENABLED=true`,
  отдельный процесс); `./scripts/telegram_smoke.sh <https-url>`; security/приваси
  заметки; ограничения Quick Tunnel (нет SSE → polling fallback ≤15 с, URL меняется, нет
  uptime-гарантии); production-домен/Caddy — P1-006.
- [ ] Добавить ручной чек-лист iOS/Android/Desktop (checkbox): HTTPS health,
  `telegram-web-app.js`, открытие из кнопки меню, тема light/dark, чужой аккаунт →
  отказ/баннер, approve в симулированном режиме, бот `/start`/`/status`, обновление UI
  (SSE/полинг с учётом Quick Tunnel); поля для даты/устройства/результата без ПДн/секретов.
- [ ] Сверить команды и env с `contracts/api.md`, `scripts/*.sh` и `.env.example`;
  проверить, что в документе нет реальных токенов/URL с секретами.
- [ ] Отчёт: ссылки/команды, статус ручного чек-листа (pending до T418).

### Task T413: Strict E2E GREEN + regression checks (E2E writer)

**FR/SC:** FR-411, FR-417, SC-401, SC-405, SC-407

**Files:** те же, что T403 (`frontend/playwright.config.ts`, `frontend/e2e/initData.ts`,
`frontend/e2e/strict-auth.spec.ts`, `docs/adr/0018-004-strict-e2e-signed-initdata.md`).

**Steps:**
- [ ] После GREEN T405 (и T404 при необходимости) запустить
  `cd frontend && npm run typecheck && npm run build && npx playwright test --project=strict-auth`;
  зафиксировать GREEN (все strict-тесты passed).
- [ ] Заполнить/проверить ADR 0018 (signed initData fixture + route stub + strict project
  isolation; альтернативы: реальный бот/ручной ввод, тест-сервер с DEV_MODE; последствия:
  фиктивный токен только в тестах); `// ADR:`-ссылка в `initData.ts`/конфиге.
- [ ] Mutation check (временно, затем откатить): сломать `buildInitData` (неверный ключ/
  token) → valid-тест падает; убрать route-заглушку? (осторожно, зависит от сети —
  описать); проверить, что strict header-тест ловит отсутствие CSP (если T405 откатить
  локально — можно мысленно/на время).
- [ ] Полный `cd frontend && npm run test:e2e` — dev-проект 003 + strict-проект зелёные;
  повторить прогон (стабильность) и запустить один тест из середины/обратном порядке.
- [ ] Проверить, что `--shard=1/2`/`--shard=2/2` (или CI-конфиг 003) не конфликтуют по
  портам/БД strict-проекта; если нужна правка CI — вынести в отдельный вопрос
  координатору (CI вне allowed files 004).
- [ ] Отчёт: GREEN-вывод, mutation check, время/стабильность, ADR.

### Task T414: SIMPLIFY pass (implementers, disjoint)

**Files:** только allowed files `004-backend-core` и `004-e2e-strict`; без изменения
поведения, без тестовых правок и новых зависимостей.

**Steps:**
- [ ] После зелёных наборов выполнить `code-simplifier`: удалить мёртвый код/импорты,
  очевидные комментарии/TODO, тестовые алиасы в production; early returns; не плодить
  абстракции; сохранить ADR-ссылки и границы портов/адаптеров.
- [ ] После каждого шага: backend — `pytest` узкий + полный; E2E —
  `npm run typecheck && npx playwright test --project=strict-auth` + полный
  `npm run test:e2e`.
- [ ] Если упрощение меняет поведение/находит баг — остановиться и оформить отдельный
  TDD-фикс (RED→GREEN), не прятать в рефакторинг.
- [ ] Отчёт: что упрощено, зелёное доказательство.

### Task T415: Independent review (fresh read-only reviewer)

**Files:** read-only, no edits.

**Steps:**
- [ ] Свежий воркер по `.opencode/agents/jobsearch-reviewer.md`,
  `requesting-code-review`, `architecture-guidelines`, `security-audit`,
  `test-quality-review`, `stack-standards`, `code-simplifier`. Передать spec/plan/tasks/
  contracts, конституцию, ADR 0014–0019, список изменённых файлов и base (003/main),
  выполненные проверки; не передавать историю сессии.
- [ ] Проверить FR/SC, конституцию/секреты/PII, auth/HMAC/TTL/allowlist/approval/
  idempotency, security headers/CSP/HSTS, bot allowlist/private-only/disabled/fail-fast,
  notifications PII-free, test quality (mutation, no mock-only/tautology, no sleeps,
  edge cases), architecture (ports/adapters, no FastAPI/SQLAlchemy/httpx в pure logic,
  public `__init__.py`, thin entrypoint, contracts sync), ADR/ссылки, docs-lookup
  evidence, E2E selectors/stability.
- [ ] Вернуть findings P0/P1/P2 с `file:line` и доказательством, test-quality verdict
  (PASS/WEAK_TESTS/BROKEN_COVERAGE), security summary, `Declined to judge`. P0/P1
  закрываются до VERIFY; P2 — follow-up.

### Task T416: Diff review (fresh read-only diff-reviewer)

**Files:** read-only, no edits.

**Steps:**
- [ ] Свежий воркер `pr-diff-reviewer` + `jobsearch-reviewer`: проверить
  `git status --short`, `git diff --stat`, `git diff`, `git diff --check`; scope только
  allowed files (нет случайных `backend/**`/`frontend/src/**`/`docs/**`/`specs/**`/
  `scripts/check.sh`/CI/deps изменений), нет новых зависимостей/lock-файлов, нет
  `any`/`@ts-ignore`/`@ts-expect-error`/небезопасных `as`, нет секретов/реальных токенов/
  ПДн/sqlite/test-results/dist, ADR-ссылки ведут на существующие файлы, скрипты
  executable, тесты/RED-GREEN доказательства на месте.
- [ ] PASS или P0/P1 findings → владельцу на исправление, затем повторный diff gate и
  затронутые проверки. P2 — список follow-ups.

### Task T417: Coordinator verification loop + ADR/contracts gate

**Files:** none (verification); при необходимости — только правки владельцев в их
allowed files.

**Steps:**
- [ ] Свежий полный прогон в координаторе:
  - `cd backend && uv run pytest`
  - `cd frontend && npm run typecheck`
  - `cd frontend && npm run build`
  - `cd frontend && npm run test:e2e`
  - `./scripts/check.sh`
  - `git diff --check`
  Зафиксировать точные команды и passed/failed; все P0/P1 закрыты.
- [ ] Проверить `CONTRACTS`: `specs/001-telegram-mini-app/contracts/api.md` и
  `backend/.env.example` синхронны с `contracts/api.md`; `schemas.py` и `types.ts` не
  изменены (или есть документированное `CONTRACTS: none`); env-поля совпадают в
  `.env.example`, config/plan/tasks/scripts.
- [ ] ADR gate: 0014–0019 существуют, соответствуют TEMPLATE, ссылки в коде указывают на
  существующие файлы, нет секретов; при необходимости перенумеровать по правилу после
  003. `git status` чистый от артефактов/мусора.
- [ ] Проверить SC-402: ручной smoke T418 остаётся pending до реального бота/устройств;
  не заявлять его выполненным без доказательств. Отчёт координатору: checks, changed
  files, ADR, residual risks, manual pending.

### Task T418: Manual device smoke (user-owned, external gate)

**Files:** запись результата в `docs/TELEGRAM_SETUP.md` (чек-лист; выполняет
пользователь/по согласованию — не автоматический воркер).

**Steps:**
- [ ] Пользователь создаёт тестового бота в `@BotFather`, задаёт локальные env (не
  коммитить), поднимает backend/frontend + `scripts/dev-tunnel.sh`, настраивает меню,
  при желании запускает `python -m app.bot`.
- [ ] Пройти чек-лист на iOS/Android/Desktop: открытие Mini App из кнопки, HTTPS health,
  загрузка `telegram-web-app.js`, темы, отказ чужому аккаунту, `Approve` в simulated
  режиме, обновление UI (учесть отсутствие SSE в Quick Tunnel — polling ≤15 с), команды
  бота, отсутствие секретов/ПДн в логах/UI.
- [ ] Зафиксировать дату/устройство/результат без ПДн и секретов. До выполнения SC-402
  считается pending; реализация не блокируется автоматическими проверками.

## Overlap & Dependency Matrix

| Файл / область | Кто меняет | 004 отношение | Правило / примечание |
|---|---|---|---|
| `backend/app/config.py` | 003, 004 | 004 consumes `app_env`, adds `app_base_url`, `bot_polling_timeout_seconds`, `telegram_notify_approvals`, validation helpers | **Stacked after 003**; 004 не дублирует `app_env`/`sse_*`/`e2e_*`; править после rebase на 003 |
| `backend/app/main.py` | 003, 004 | 003 test_support router; 004 `validate_runtime_settings` + `SecurityHeadersMiddleware` | Stacked after 003; сохранить порядок middleware/роутер 003 |
| `backend/app/schemas.py` | 003 adds `ResetResponse`; 004 — нет | `CONTRACTS: none` | 004 не менять |
| `backend/.env.example` | 003, 004 | 004 добавляет bot/tunnel env и комментарии | Stacked after 003; не удалять переменные 003 |
| `backend/app/auth.py` | 004 (003 не трогает) | edge hardening | Изолировано |
| `backend/app/modules/**`, `backend/app/bot.py` | 004; P1-005 добавляет `modules/integrations`/worker | 004 владеет `modules/telegram`, `modules/__init__.py`, `bot.py` | P1-005 в другой волне; не смешивать `bot.py` с `app/worker` |
| `frontend/playwright.config.ts` | 003, 004 | 003 env/fixtures; 004 projects + strict webServer | Stacked after 003; сохранить env defaults 003 и dev-тесты |
| `frontend/e2e/**` | 003 (fixtures, sse, polling), 004 (initData.ts, strict-auth.spec.ts) | 004 новые файлы; `fixtures.ts` consume-only | Не редактировать файлы 003; strict-порт/БД отдельные |
| `frontend/src/types.ts` | нет изменений в 004 | `CONTRACTS: none` | не менять |
| `frontend/src/**` | 004 — нет | UI error-banner уже есть | Не менять; если понадобится — отдельный вопрос/ADR |
| `docs/adr/**` | 003 (0006–0009), 004 (0014–0019) | reserved range; renumber before merge | Не редактировать ADR 003; файлы 004 создают владельцы T409/T413/T412 |
| `scripts/dev-tunnel.sh`, `scripts/telegram_smoke.sh` | 004 | новые скрипты | P1-006 добавляет `backup.sh`/`restore.sh`/`deploy.sh` — не пересекаются |
| `docs/TELEGRAM_SETUP.md` | 004 | новый документ | P1-006 `DEPLOYMENT.md`/`RUNBOOK.md` — отдельно |
| `scripts/check.sh`, `.github/workflows/ci.yml` | 003, P1-006 | 004 не меняет | strict-проект подхватывается `npm run test:e2e`; CI-шарды 003 не трогать |
| `backend/pyproject.toml`, `uv.lock`, `frontend/package.json`, `package-lock.json` | 004 — нет | новых зависимостей нет | Не менять |
| `specs/001-telegram-mini-app/contracts/api.md` | 003, 004 | 004 T401 docs sync (только headers/config) | Stacked after 003; не менять существующие SSE/reset части |
| `career-ops/**`, `.opencode/**`, `.specify/**`, `README.md`, `ORCHESTRATION.md` | запрещено | не трогать | — |

**Доставка**: branch `004-telegram-real-auth-tunnel`, worktree отдельный; base =
`003-sse-e2e-isolation` (или `main` после merge 003). Порядок merge: `003 → 004`. После
merge 003 — rebase 004, конфликты только в allowed files, повторить `./scripts/check.sh`
и `git diff --check`, обновить PR evidence. P1-005/P1-006/P1-007 — после 004 (волны
`PARALLEL_SPECS.md`).

## ADR Expectations and Reserved Number Range

- Существующие ADR: `0001`–`0005` (002). 003 занимает `0006`–`0007` (резерв `0006`–`0009`);
  007 занимает `0010`–`0013`. 004 резервирует **`0014`–`0019`** (6 номеров). Если
  фактическое число ADR в 003/007 изменится до merge, **перенумеровать 004-ADRs перед
  merge** подряд после последнего занятого номера, обновить `ADR:`-ссылки в коде и этот
  план/tasks; номера не переиспользовать.
- Ожидаемые ADR 004:
  - `0014-004-strict-runtime-auth-guard.md` — strict/config guard + edge hardening auth
    (T404/T409, backend-core).
  - `0015-004-security-headers.md` — CSP/HSTS/headers policy, Swagger exempt (T405/T409,
    backend-core).
  - `0016-004-telegram-bot-process-port.md` — отдельный процесс, `TelegramBotApi` port +
    httpx adapter, polling/allowlist/private-only, без новой зависимости (T406/T407/T409,
    backend-core).
  - `0017-004-bot-approval-notifications.md` — notifications flag default false, PII-free
    watcher (T408/T409, backend-core).
  - `0018-004-strict-e2e-signed-initdata.md` — synthetic signed initData + route stub +
    strict Playwright project (T403/T413, e2e writer).
  - `0019-004-local-tunnel-cloudflared.md` — cloudflared Quick Tunnel, no SSE → polling
    fallback, URL rotation (T410/T412, scripts-docs).
- В коде над затронутыми классами/функциями/константами обязательны `# ADR:
  docs/adr/NNNN-....md` / `// ADR: ...`; ADR обновляет только владелец; отсутствие
  решения — `ADR: no new decisions` в отчёте задачи.

## Worker Split (disjoint files)

| Worker | Роль | Allowed files (disjoint) | Задачи / ADR |
|---|---|---|---|
| `004-backend-tests` | test-writer (RED) | `backend/tests/test_auth_edges.py`, `test_runtime_config.py`, `test_security_headers.py`, `test_bot_handlers.py`, `test_telegram_client.py`, `test_bot_polling.py`, `test_bot_config.py`, `test_bot_notifications.py`, `test_dev_scripts.py` (только новые файлы) | T402; не трогает production/scripts/frontend/ADR/conftest |
| `004-backend-core` | implementer (GREEN) | `backend/app/config.py`, `backend/app/main.py`, `backend/app/auth.py`, `backend/app/security_headers.py`, `backend/app/bot.py`, `backend/app/modules/__init__.py`, `backend/app/modules/telegram/**`, `backend/.env.example`, `specs/001-telegram-mini-app/contracts/api.md`, `docs/adr/0014-*.md`–`0017-*.md` | T401, T404–T409, T414 (backend); не трогает `backend/tests/**`, frontend, scripts, docs/TELEGRAM_SETUP, ADR 0018/0019 |
| `004-e2e-strict` | test/E2E writer | `frontend/playwright.config.ts`, `frontend/e2e/initData.ts`, `frontend/e2e/strict-auth.spec.ts`, `docs/adr/0018-*.md` | T403, T413, T414 (frontend config/tests); не трогает `frontend/src/**`, `frontend/e2e/fixtures.ts` и 003-спеки |
| `004-scripts-docs` | implementer (docs/scripts) | `scripts/dev-tunnel.sh`, `scripts/telegram_smoke.sh`, `docs/TELEGRAM_SETUP.md`, `docs/adr/0019-*.md` | T410–T412; не трогает backend/frontend/docs/adr 0014–0018 |
| `004-reviewer` | independent reviewer (read-only) | none (no edits) | T415; fresh worker, не self-review |
| `004-diff-reviewer` | fresh read-only diff gate | none (no edits) | T416 |

Порядок запуска:
1. `004-backend-tests` (T402) и `004-e2e-strict` (T403) — можно параллельно (disjoint
   файлы); E2E writer пишет RED, backend test-writer пишет RED. `004-scripts-docs` ждёт
   RED-тесты скриптов из T402 (может стартовать после T402).
2. `004-backend-core` (T401 → T404–T409) — после RED T402; T405 нужен для GREEN strict
   E2E. `004-scripts-docs` (T410–T412) — параллельно после T402 (disjoint files).
3. `004-e2e-strict` (T413) — после GREEN T405/T404; затем `004-backend-core`/`004-e2e-strict`
   проходят T414 (simplify) в своих файлах.
4. `004-reviewer` (T415) → fixes владельцами → `004-diff-reviewer` (T416) → координатор
   T417; ручной T418 — пользователь.
Никакие два воркера не редактируют один и тот же файл; `docs/adr/**` разделён по точным
именам файлов между владельцами.

## Verification Loop

Перед любым завершением/успехом — свежий вывод (`verification-before-completion`):

```bash
cd backend && uv run pytest
cd frontend && npm run typecheck
cd frontend && npm run build
cd frontend && npm run test:e2e
./scripts/check.sh
git diff --check
```

- Backend-тесты включают все новые файлы T402 и существующие 002/003 тесты.
- `npm run test:e2e` запускает dev-проект 003 и strict-проект 004 на изолированных
  портах/БД; повторить прогон для стабильности и отдельный тест из середины.
- `./scripts/check.sh` — полный гейт; если он не включает strict-проект, значит
  `npm run test:e2e` не запускает его — исправить конфиг до VERIFY.
- `git diff --check` чистый; в `git status` нет `.db`, `test-results`, `dist`, секретов,
  временных файлов.
- `security-audit`/`test-quality-review` без P0/P1; `pr-diff-reviewer` PASS; ADR/ссылки
  проверены; `CONTRACTS` синхронны.

## Self-review (перед Approve plan)

**Покрытие требований:**

| FR/SC | Задачи / тесты | Out-of-scope? |
|---|---|---|
| FR-401 | T404 (`test_create_app_allows_production_strict_mode`), T403/T413 strict E2E | нет |
| FR-402 | T404 (`test_auth_rejects_*`, существующие auth-тесты), T403/T413 | нет |
| FR-403 | T404 (`test_auth_rejects_future_auth_date_over_60s`, `test_auth_accepts_extra_signed_fields`) | нет |
| FR-404 | T401, T405 (`test_security_headers_*`), T413, T411/T412 | `/docs` CSP exempt — задокументировано |
| FR-405 | T404 (`test_create_app_refuses_*`) | нет |
| FR-406 | T406 (`test_start_*`, `test_app_*`), T407 | нет |
| FR-407 | T406/T408 (`test_non_allowlisted_*`, `test_empty_allowlist_*`, `test_group_chat_*`, `test_status_*`) | нет |
| FR-408 | T407 (`test_run_bot_disabled_*`, `test_create_app_does_not_start_bot_process`) | webhook out of scope (MVP polling) |
| FR-409 | T410 (`test_dev_tunnel_script_*`), T412 | нет |
| FR-410 | T412 docs + T418 manual | ручной прогон T418 — user-owned |
| FR-411 | T403/T413 strict E2E (200/401/403/UI/headers) | нет |
| FR-412 | T402/T403/T406/T408/T410/T412 (fake token/synthetic), T415/T416 audits | нет |
| FR-413 | T408 (`test_notifications_disabled_by_default_sends_nothing`, `test_notifications_enabled_sends_pii_free_message_to_admin_chat`) | live enable решает пользователь |
| FR-414 | T408 (`test_notifications_enabled_sends_pii_free_*`), логи без ПДн | нет |
| FR-415 | T407 (`test_validate_bot_config_*`, `test_run_bot_config_error_*`) | нет |
| FR-416 | T406/T407 (`test_group_chat_*`, `test_unknown_command_*`, `test_polling_*`) | нет |
| FR-417 | T405 (`test_csp_*`, `test_security_headers_skip_swagger_docs`), T413, T418 | WebView manual T418 |
| FR-418 | T411 (`test_smoke_script_*`), T412 | нет |
| SC-401 | T403/T413, T417 | нет |
| SC-402 | T412 чек-лист, T418 manual | in CI — нет; manual user-owned |
| SC-403 | T402/T403/T404/T406/T408/T410/T412/T415/T416 | нет |
| SC-404 | T410/T411 (`test_dev_tunnel_script_*`) | нет |
| SC-405 | T405/T413/T411/T417 | нет |
| SC-406 | T402/T406/T407/T408 | нет |
| SC-407 | T403/T413/T417 | нет |

**Согласованность интерфейсов/env/contract:** `app_env` — из 003 (не дублируется);
`app_base_url`, `bot_polling_timeout_seconds`, `telegram_notify_approvals` — в
config/interface/contracts/.env.example/tasks; `BOT_NAME` — docs-only (не Settings);
`e2e-bot-token`/`42`/`APP_ENV=staging`/`E2E_STRICT_PORT`/`E2E_STRICT_DB` — едины в
strict config/spec/contracts; `dev-tunnel.sh` env и `telegram_smoke.sh` env — совпадают
в contracts/plan/tasks/тестах; `TelegramBotApi`/`BotCommandHandler`/`StatusSummary`/
`OutgoingMessage`/`ApprovalNotificationWatcher` сигнатуры — едины в Interfaces/T402/
T406–T408.

**Review Focus → owning tests:** все 5 рисков из таблицы Review Focus имеют конкретные
тесты и задачи; `TBD`/«добавить валидацию» отсутствуют; каждый поведенческий TDD-шаг
имеет exact command и test name; docs-lookup items перечислены в Grill/задачах.
