# API Contract: Telegram Mini App

Base path: `/api/v1`. All endpoints except `/healthz` require `X-Telegram-Init-Data`.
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

- `GET /events/stream` → `text/event-stream`. Each event has `event: <type>`, `data: <json>`,
  `id: <event id>`. Heartbeat comment every 15 seconds.

## Settings

- `GET /settings` → profile, limits, suppressions
- `PUT /settings` → partial update, returns updated settings. Negative limits → `422`.

## Status codes

- `401` invalid/missing/expired `initData`
- `403` user not in allowlist or allowlist not configured
- `404` entity not found
- `409` conflict (version or already decided)
- `422` validation error
