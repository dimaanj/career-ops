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

- `401` invalid/missing/expired `initData`
- `403` user not in allowlist or allowlist not configured; wrong/missing `X-E2E-Token`
  on test reset
- `404` entity not found; test reset disabled or `APP_ENV=production`
- `409` conflict (version or already decided)
- `422` validation error
- `429` rate limit or SSE connection limit exceeded
