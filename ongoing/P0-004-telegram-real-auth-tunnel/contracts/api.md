# API / Config Contract Delta: 004 — Telegram bot, HTTPS tunnel, strict auth

**Status**: Proposed at PLAN (for Approve plan). **Do not edit `specs/**` in planning**;
this file is the planning contract delta. Syncing `specs/001-telegram-mini-app/contracts/api.md`
and `backend/.env.example` is the implementation `CONTRACTS` task (T401).

## API body/schema changes

**`CONTRACTS: none` for request/response bodies and frontend types.**

- `backend/app/schemas.py`: no change (no new/changed endpoint, no new Pydantic response or
  request schema).
- `specs/001-telegram-mini-app/contracts/api.md`: document only the response-header and
  strict-auth/config deltas below; existing endpoints and status codes stay unchanged.
- `frontend/src/types.ts`: no change — no API response shape changes.
- No new HTTP endpoint (bot is a separate process; no webhook endpoint on MVP).
- No DB schema/migration changes.

## Response headers (all HTTP responses except FastAPI docs paths)

Applied by `SecurityHeadersMiddleware` as the outermost middleware, so `200`, `401`, `403`,
`429`, `404`, static frontend and SSE responses all carry them. `/docs`, `/redoc`,
`/openapi.json` are exempt from CSP so Swagger UI remains usable (dev tooling; P1-006 may
disable docs in production).

| Header | Value | Condition |
|---|---|---|
| `Content-Security-Policy` | `default-src 'self'; script-src 'self' https://telegram.org; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'self' https://web.telegram.org https://*.telegram.org; base-uri 'self'; form-action 'self'; object-src 'none'` | all except `/docs`, `/redoc`, `/openapi.json` |
| `X-Content-Type-Options` | `nosniff` | all |
| `Referrer-Policy` | `no-referrer` | all |
| `X-Robots-Tag` | `noindex, nofollow` | all |
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains` | only when request scheme is `https` or `X-Forwarded-Proto` is `https` |

`X-Frame-Options` is intentionally omitted (CSP `frame-ancestors` controls Telegram Web
embedding; `DENY` would break it). `unsafe-eval` is never added to CSP.

## Auth behavior (unchanged status codes, hardened validation)

- `401`: missing/empty/malformed/expired/future (>60 s) `initData`, invalid HMAC, missing or
  empty `hash`, missing/invalid `user` (including non-object JSON), missing/invalid
  `user.id` (must be a positive `int`, `bool` and `<= 0` rejected), empty `BOT_TOKEN` when
  strict mode needs a signature.
- `403`: valid signature but user id outside `ALLOWED_TELEGRAM_IDS`, or allowlist not
  configured while `DEV_MODE=false`.
- `INIT_DATA_TTL_SECONDS` default `3600`; future tolerance fixed at 60 seconds.
- No server-side sessions/cookies; every `/api/v1` request validates `X-Telegram-Init-Data`.
- Extra signed fields (e.g. `signature`, `chat_type`) remain part of the HMAC data-check
  string and are not stripped.
- Error details stay free of `initData`, `BOT_TOKEN` and PII; `initData`/token are never
  logged.

## Config / env contract

Backend `Settings` (pydantic-settings, case-insensitive, extra ignored). Fields marked
`003` arrive with P0-003 and are consumed here (004 is stacked after 003).

| Env | Settings field | Default | Owner | Notes |
|---|---|---|---|---|
| `APP_ENV` | `app_env: str` | `development` | 003 | Allowed: `development`, `staging`, `production`; anything else / production+`DEV_MODE=true` fails startup. |
| `APP_BASE_URL` | `app_base_url: str` | `""` | 004 | Public HTTPS Mini App URL used in `web_app` button; must start with `https://` when bot enabled. |
| `BOT_TOKEN` | `bot_token: str` | `""` | existing | Required for strict API signatures and when bot enabled; never logged/committed. |
| `ALLOWED_TELEGRAM_IDS` | `allowed_telegram_ids: str` | `""` | existing | Comma-separated IDs; enforced by API and bot; empty allowlist = fail closed for bot/API strict. |
| `ADMIN_CHAT_ID` | `admin_chat_id: str` | `""` | existing | Owner chat for existing alerts and optional approval notifications. |
| `TELEGRAM_BOT_ENABLED` | `telegram_bot_enabled: bool` | `false` | existing | Gates separate bot process (`python -m app.bot`) and existing `AlertNotifier` Telegram delivery; default off. |
| `TELEGRAM_NOTIFY_APPROVALS` | `telegram_notify_approvals: bool` | `false` | 004 | Enables PII-free `approval.created` notifications to `ADMIN_CHAT_ID`; default false pending user confirmation. |
| `BOT_POLLING_TIMEOUT_SECONDS` | `bot_polling_timeout_seconds: int` | `25` | 004 | `getUpdates` long-poll timeout; must be `1..60` when bot enabled; HTTP timeout = value + 5 s. |
| `INIT_DATA_TTL_SECONDS` | `init_data_ttl_seconds: int` | `3600` | existing | Recommended default 3600; future tolerance 60 s. |
| `BOT_NAME` | — (not a Settings field) | `""` | docs-only | BotFather metadata recorded in local `.env`/docs; not read by the app, never used for auth. |

003 keys consumed unchanged: `SSE_POLL_SECONDS`, `SSE_HEARTBEAT_SECONDS`, `E2E_TEST_MODE`,
`E2E_RESET_TOKEN` (used by the 004 strict Playwright server for reset isolation).

## Startup / process contract

- `create_app(settings)` calls `validate_runtime_settings(settings)` before any side effects
  (engine/seed/alert evaluation). Failure raises `RuntimeError`; API never starts the bot.
- `python -m app.bot`:
  - `telegram_bot_enabled=false` → log `bot.disabled`, exit code `0`, no HTTP calls.
  - enabled + invalid config (`BOT_TOKEN` empty, allowlist empty, non-HTTPS `APP_BASE_URL`,
    `bot_polling_timeout_seconds` outside `1..60`, notifications enabled without
    `ADMIN_CHAT_ID`) → log `bot.config_invalid` (no secret values), exit code `1`.
- Internal bot behavior (not HTTP API): commands `/start`, `/app` (message with inline
  keyboard `web_app` button to `APP_BASE_URL`), `/status` (`StatusSummary` counts only);
  allowlist + private chats only; unknown/non-command/group messages ignored; polling with
  `allowed_updates=["message"]`; offsets advance by `update_id + 1`; failures logged as
  fixed `event` names without token/`initData`/message text/contact data.
- Optional notifications: watcher polls DB `Event.type == "approval.created"` after startup
  cursor; sends only event type + `web_app` button to `ADMIN_CHAT_ID` when
  `TELEGRAM_NOTIFY_APPROVALS=true`; no PII, no resend of old events, no duplicates.

## E2E / Playwright env contract (stacked after 003)

- Existing dev project/env from 003: `E2E_PORT` (default `8001`), `E2E_DB`
  (`./data/e2e.db`), `E2E_RESET_TOKEN` (`e2e-reset-token`), `E2E_TEST_MODE=true`,
  `DEV_MODE=true`, `APP_ENV=development`, `frontend/e2e/fixtures.ts` (`test`, `expect` with
  auto reset).
- New strict project/env: `E2E_STRICT_PORT` (default `8002`), `E2E_STRICT_DB` (default
  `./data/e2e-strict.db`), server env `DEV_MODE=false`, `APP_ENV=staging`,
  `BOT_TOKEN=e2e-bot-token`, `ALLOWED_TELEGRAM_IDS=42`, `E2E_TEST_MODE=true`,
  `E2E_RESET_TOKEN=e2e-reset-token`, `SEED_DEMO=true`, `EXECUTION_MODE=simulated`,
  `INIT_DATA_TTL_SECONDS=3600`, `DATABASE_URL=sqlite:///<E2E_STRICT_DB>`.
- `frontend/e2e/initData.ts` exports `buildInitData({ botToken, userId, authDate?,
  firstName?, username?, extra? }) -> string`; synthetic values only.
- Strict spec routes `**/telegram-web-app.js` to an empty stub before `addInitScript`
  injects `window.Telegram.WebApp.initData`, so the external script cannot overwrite the
  test signature.

## Script contracts

- `scripts/dev-tunnel.sh`: env `BACKEND_URL` (default `http://127.0.0.1:8000`),
  `CLOUDFLARED_BIN` (default `cloudflared`), `HEALTH_TIMEOUT_SECONDS` (default `30`);
  checks binary, starts `cloudflared tunnel --url "$BACKEND_URL"`, waits for
  `https://<id>.trycloudflare.com`, polls `/healthz`, prints URL + BotFather hint; missing
  binary/health timeout → non-zero exit and install/start instructions.
- `scripts/telegram_smoke.sh [BASE_URL]` (or env `BASE_URL`, default
  `http://127.0.0.1:8000`; `EXPECT_STRICT_AUTH` default `true`): checks `/healthz`,
  `/` title + `telegram-web-app.js`, security headers (CSP/nosniff/Referrer-Policy, HSTS
  for `https://`), and 401 on `/api/v1/summary` without `initData`; any failure → non-zero.
