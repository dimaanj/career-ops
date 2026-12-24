# API Contract: Telegram Mini App

Base path: `/api/v1`. All `/api/v1/*` endpoints except the test-only `POST /test/reset`
require `X-Telegram-Init-Data`; `/healthz` and `/readyz` are unauthenticated.
In `DEV_MODE=true`, a missing header falls back to the dev user. Errors use `{"detail": "..."}`.

## Health

- `GET /healthz` → `{"status": "ok"}`

## Summary

- `GET /summary` →

```json
{
  "counts": {"found": 1, "draft_ready": 1, "sent": 1},
  "approvals_pending": 1,
  "last_run": {"id": 1, "status": "success", "started_at": "...", "finished_at": "...", "summary": "..."},
  "alerts": [{"type": "channel_limit", "channel": "telegram", "message": "..."}]
}
```

## Vacancies

- `GET /vacancies?status=&source=&q=&limit=20&offset=0` →
  `{"items": [VacancySummary], "total": 10, "limit": 20, "offset": 0}`
- `GET /vacancies/{id}` → `VacancyDetail` (adds `description`, `contacts`, `artifacts`,
  `approval`, `events`)
- `GET /vacancies/{id}/events` → `{"items": [Event]}` (newest first)

## Approvals

- `GET /approvals?status=pending` → `{"items": [ApprovalSummary]}`
- `GET /approvals/{id}` → `ApprovalDetail` (adds `contact`, `artifacts`, `risk_flags`, `vacancy`)
- `POST /approvals/{id}/artifacts/{artifact_id}/edit`

```json
{"content": "new text", "artifact_version": 1}
```

Returns updated `Artifact`. Version conflict → `409`.

- `POST /approvals/{id}/decision`

```json
{
  "decision": "approve",
  "artifact_version": 1,
  "comment": "",
  "idempotency_key": "uuid",
  "artifact_id": null,
  "content": null
}
```

`decision` is one of `approve`, `skip`, `regenerate`, `edit`. `edit` requires
`artifact_id` and `content`. Response:

```json
{
  "id": 1,
  "status": "approved",
  "action_id": 1,
  "channel": "email",
  "artifact_version": 1,
  "message": null
}
```

Errors: `404` not found, `409` version conflict or already decided, `422` validation.

## Agent

- `GET /runs` → `{"items": [Run]}`
- `GET /sources` → `{"items": [Source]}`
- `GET /channels` → `{"items": [Channel]}`

## Events stream

- `GET /events/stream` → `text/event-stream` (SSE). Requires normal auth (`401`/`403`).
- Request headers: `Accept: text/event-stream`; optional `Last-Event-ID: <int>`.
- Query fallback: optional `last_event_id=<int>`. When both are sent, the
  `Last-Event-ID` header takes precedence over the query parameter.
- ID handling: accepts a non-negative ASCII integer of up to 19 digits. Missing, empty,
  negative, non-numeric or overlong values are ignored and streaming starts from the
  current max `Event.id`. A valid ID greater than the current max is clamped to the
  current max. Only events with `Event.id > last_id` are delivered (up to 50 per poll),
  so reconnects do not duplicate older events.
- First frame: `id: <last_event_id>`, `event: stream.connected`,
  `data: {"last_event_id": <int>}` with the resolved start ID.
- Event frames: `id: <event id>`, `event: <type>`, `data: <EventOut JSON>`.
- Heartbeat: comment `: heartbeat` when no event is sent for `SSE_HEARTBEAT_SECONDS`
  (default `15.0`); DB poll interval is `SSE_POLL_SECONDS` (default `1.0`). Both must be
  `> 0`; invalid values are rejected when settings are loaded.
- Response headers: `Cache-Control: no-cache`, `X-Accel-Buffering: no`.
- Errors: `401` invalid/missing/expired `initData`; `403` user not in allowlist;
  `429` when the per-user concurrent SSE connection limit
  (`RATE_LIMIT_SSE_CONNECTIONS`, default `5`) is exceeded, with `Retry-After` and
  `X-RateLimit-*` headers. The connection slot is released on disconnect or cancellation.

## Settings

- `GET /settings` → profile, limits, suppressions
- `PUT /settings` → partial update, returns updated settings. Negative limits → `422`.

## Test support (test-only)

- `POST /test/reset` (full path `POST /api/v1/test/reset`) — test-only reset of the
  database and in-memory rate limiter. It is gated by environment mode and token, not
  by Telegram `initData`.
- Registration: the route exists only when `E2E_TEST_MODE=true` and
  `APP_ENV != production`. Otherwise it is not registered and any request (with or
  without a token) returns `404` with `{"detail": "Not Found"}`, even when frontend
  static files are mounted at `/`.
- Header: `X-E2E-Token: <E2E_RESET_TOKEN>`, compared in constant time
  (`hmac.compare_digest`) and never logged. A missing, empty or wrong token, or an
  empty configured `E2E_RESET_TOKEN`, returns `403`
  `{"detail": "Invalid test reset token"}`.
- Success: `200` `ResetResponse`:

```json
{"status": "reset"}
```

- Semantics: deletes all rows from all tables in FK-safe order (`actions`, `approvals`,
  `artifacts`, `contacts`, `events`, `vacancies`, `runs`, `sources`, `channels`,
  `settings`, `alerts`), clears `sqlite_sequence` when present, re-runs `seed_demo`
  (restoring the initial demo data, including 3 pending approvals), commits in one
  session/transaction, then resets rate limiter buckets and SSE connection counters.
  If re-seeding fails before commit, the transaction rolls back and deletion is not
  persisted. Destructive: E2E tests only.

## Status codes

- `401` invalid/missing/expired/future (>60 s) `initData`, invalid HMAC, missing
  `hash`/`user`, invalid `user` (including non-object JSON), invalid `user.id`
  (must be a positive `int`; `bool` and `<= 0` rejected), or empty `BOT_TOKEN` in
  strict mode
- `403` user not in allowlist or allowlist not configured; wrong/missing `X-E2E-Token`
  on test reset
- `404` entity not found; test reset disabled or `APP_ENV=production`
- `409` conflict (version or already decided)
- `422` validation error
- `429` rate limit or SSE connection limit exceeded

## Security headers (P0-004)

`SecurityHeadersMiddleware` is the outermost middleware, so all HTTP responses
carry these headers: `200`, `401`, `403`, `429`, `404`, static frontend and SSE.
`/docs`, `/redoc`, `/openapi.json` are exempt from CSP only (they still receive the
other headers).

| Header | Value | Condition |
|---|---|---|
| `Content-Security-Policy` | `default-src 'self'; script-src 'self' https://telegram.org; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'self' https://web.telegram.org https://*.telegram.org; base-uri 'self'; form-action 'self'; object-src 'none'` | all except `/docs`, `/redoc`, `/openapi.json` |
| `X-Content-Type-Options` | `nosniff` | all |
| `Referrer-Policy` | `no-referrer` | all |
| `X-Robots-Tag` | `noindex, nofollow` | all |
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains` | only when request scheme is `https` or `X-Forwarded-Proto` is `https` |

`X-Frame-Options` is intentionally omitted (CSP `frame-ancestors` controls Telegram
Web embedding; `DENY` would break it). `unsafe-eval` is never added to CSP.

## Auth hardening (P0-004)

- Status codes are unchanged (see Status codes above); validation is hardened:
  `user` must be a JSON object, `user.id` must be a positive `int` (not `bool`,
  not `<= 0`), and `auth_date` older than `INIT_DATA_TTL_SECONDS` or more than
  `60` seconds in the future returns `401`.
- `INIT_DATA_TTL_SECONDS` default `3600`; future tolerance is fixed at `60` seconds.
- No server-side sessions/cookies; every `/api/v1` request validates
  `X-Telegram-Init-Data`.
- Extra signed fields (e.g. `signature`, `chat_type`) remain part of the HMAC
  data-check string and are not stripped.
- Error details stay free of `initData`, `BOT_TOKEN` and PII; `initData`/token are
  never logged.

## Config / env contract (P0-004)

Backend `Settings` (pydantic-settings, case-insensitive, extra ignored):

| Env | Settings field | Default | Notes |
|---|---|---|---|
| `APP_ENV` | `app_env: str` | `development` | Allowed: `development`, `staging`, `production`; anything else or production + `DEV_MODE=true` fails startup. |
| `APP_BASE_URL` | `app_base_url: str` | `""` | Public HTTPS Mini App URL used in `web_app` button; must start with `https://` and have a host when bot enabled. |
| `BOT_TOKEN` | `bot_token: str` | `""` | Required for strict API signatures and when bot enabled; never logged/committed. |
| `ALLOWED_TELEGRAM_IDS` | `allowed_telegram_ids: str` | `""` | Comma-separated IDs; enforced by API and bot; empty allowlist = fail closed for bot/API strict. |
| `ADMIN_CHAT_ID` | `admin_chat_id: str` | `""` | Owner chat for existing alerts and optional approval notifications. |
| `TELEGRAM_BOT_ENABLED` | `telegram_bot_enabled: bool` | `false` | Gates separate bot process (`python -m app.bot`) and existing `AlertNotifier` Telegram delivery; default off. |
| `TELEGRAM_NOTIFY_APPROVALS` | `telegram_notify_approvals: bool` | `false` | Enables PII-free `approval.created` notifications to `ADMIN_CHAT_ID`; default false. |
| `BOT_POLLING_TIMEOUT_SECONDS` | `bot_polling_timeout_seconds: int` | `25` | `getUpdates` long-poll timeout; must be `1..60` when bot enabled; HTTP timeout = value + 5 s. |
| `INIT_DATA_TTL_SECONDS` | `init_data_ttl_seconds: int` | `3600` | Recommended default 3600; future tolerance 60 s. |
| `BOT_NAME` | — (not a Settings field) | `""` | Docs-only BotFather metadata; not read by the app and never used for auth. |

003 keys consumed unchanged: `SSE_POLL_SECONDS`, `SSE_HEARTBEAT_SECONDS`,
`E2E_TEST_MODE`, `E2E_RESET_TOKEN`.

## Startup / process contract (P0-004)

- `create_app(settings)` calls `validate_runtime_settings(settings)` before side
  effects (logging/engine/seed/alerts). Failure raises `RuntimeError`; API never
  imports or starts the bot.
- `python -m app.bot`:
  - `telegram_bot_enabled=false` → log `bot.disabled`, exit code `0`, no HTTP calls.
  - invalid runtime or enabled config (`BOT_TOKEN` empty, allowlist empty, non-HTTPS
    `APP_BASE_URL` or missing host, `bot_polling_timeout_seconds` outside `1..60`,
    notifications enabled without `ADMIN_CHAT_ID`) → log `bot.config_invalid` without
    secret values, exit code `1`.
- Bot commands: `/start`, `/app` (inline keyboard `web_app` button to `APP_BASE_URL`),
  `/status` (`StatusSummary` counts only); allowlist + private chats only; unknown/
  non-command/group messages ignored; polling uses `allowed_updates=["message"]`,
  offsets advance by `update_id + 1`; failures are logged as fixed `event` names
  without token/`initData`/message text/contact data.
- Optional notifications: watcher polls DB `Event.type == "approval.created"` after
  the startup cursor; sends only event type + `web_app` button to `ADMIN_CHAT_ID` when
  `TELEGRAM_NOTIFY_APPROVALS=true`; no PII, no old events, no duplicates.

## Strict E2E env contract (P0-004)

- Strict project/env: `E2E_STRICT_PORT` (default `8002`), `E2E_STRICT_DB` (default
  `./data/e2e-strict.db`), server env `DEV_MODE=false`, `APP_ENV=staging`,
  `BOT_TOKEN=e2e-bot-token`, `ALLOWED_TELEGRAM_IDS=42`, `E2E_TEST_MODE=true`,
  `E2E_RESET_TOKEN=e2e-reset-token`, `SEED_DEMO=true`, `EXECUTION_MODE=simulated`,
  `INIT_DATA_TTL_SECONDS=3600`, `DATABASE_URL=sqlite:///<E2E_STRICT_DB>`.
- `frontend/e2e/initData.ts` exports `buildInitData({ botToken, userId, authDate?,
  firstName?, username?, extra? }) -> string`; synthetic values only.

## Script contracts (P0-004)

- `scripts/dev-tunnel.sh`: env `BACKEND_URL` (default `http://127.0.0.1:8000`),
  `CLOUDFLARED_BIN` (default `cloudflared`), `HEALTH_TIMEOUT_SECONDS` (default `30`);
  checks binary, starts `cloudflared tunnel --url "$BACKEND_URL"`, waits for
  `https://<id>.trycloudflare.com`, polls `/healthz`, prints URL + BotFather hint;
  missing binary/health timeout → non-zero exit and install/start instructions.
- `scripts/telegram_smoke.sh [BASE_URL]` (or env `BASE_URL`, default
  `http://127.0.0.1:8000`; `EXPECT_STRICT_AUTH` default `true`): checks `/healthz`,
  `/` title + `telegram-web-app.js`, security headers (CSP/nosniff/Referrer-Policy,
  HSTS for `https://`), and 401 on `/api/v1/summary` without `initData`; any failure
  → non-zero.
