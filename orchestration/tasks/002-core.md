# Task 002-core: implement backend observability foundation

## Role
Read `.opencode/agents/jobsearch-implementer.md` and follow it.

## Goal
Implement the P0-002 backend scope: Alembic migrations, in-process rate limiting,
structured JSON access logs with `X-Request-ID`, alerts with dedupe/cooldown and
notification fallback, `/readyz`, and the alerts API. Keep the existing API contract and
approval behavior compatible.

## Spec references
- `ongoing/P0-002-db-observability/spec.md`: FR-201…FR-215, SC-201…SC-205
- `ongoing/P0-002-db-observability/plan.md`
- `ongoing/P0-002-db-observability/grill.md`
- `ongoing/P0-002-db-observability/tasks.md`: T201…T217, T219
- `.specify/memory/constitution.md`
- `backend/README.md` and existing `backend/app/**` for current contracts

## Context
- Current backend is FastAPI + SQLAlchemy + SQLite.
- `backend/app/main.py` currently calls `Base.metadata.create_all(engine)` and
  `seed_demo(db)` inside `create_app()`. Remove `create_all` from the production path.
- Existing tests: 22 pytest tests. Existing Playwright suite: 4 tests. Do not edit
  frontend production code.
- Confirmed decisions:
  - MVP runs one uvicorn process without `--workers > 1`; in-memory limiter state is
    process-local.
  - `ALERT_WEBHOOK_URL` is optional and disabled when empty. Telegram delivery uses
    `ADMIN_CHAT_ID` and is disabled by default. With delivery disabled, alerts stay in the
    DB and log.
  - `backend/data/app.db` contains demo seed data. Do not edit, delete, or migrate that
    local file in this worker; orchestration will handle the backup/rebuild separately.
- Preserve existing response shapes and messages used by frontend tests. In particular,
  `/api/v1/summary` must keep its `alerts` list shape and the existing seeded alert text
  `Канал telegram достиг дневного лимита`.

## Allowed files
- `backend/pyproject.toml`, `backend/uv.lock` — add `alembic` and resolve the lockfile.
- `backend/alembic.ini`, `backend/alembic/**` — Alembic config, env, and revisions.
- `backend/app/**` — production backend code.
- `scripts/db_migrate.sh` — local/E2E migration entrypoint.
- `backend/tests/conftest.py` and existing test files only for mechanical adaptation to
  Alembic fixtures. Do not add the new feature test suite here; W2 owns new tests.
- `backend/.env.example`, `backend/README.md` — document new env keys and startup flow.
- `docs/adr/**` — create/update ADR notes for decisions made in this task. Read
  `docs/adr/README.md` and `docs/adr/TEMPLATE.md` first.

## ADR notes
- For each non-trivial decision (Alembic revisions, rate-limit storage/policy, log fields,
  alert dedupe/delivery, summary merge), create an ADR under
  `docs/adr/NNNN-002-core-<slug>.md` with the next free numbers. One file per decision.
- Add direct links above the affected classes, methods, functions, constants, or endpoints:
  `# ADR: docs/adr/NNNN-...md`. For migrations/SQL use `-- ADR: ...` where applicable.
- If some part of the task makes no new decision, state that in the report. The task as a
  whole does make decisions, so at least one ADR is required.
- Keep ADR links repo-relative. Do not put long rationale in code.

## Forbidden
- Do not edit files outside the allowed list.
- Do not edit `frontend/**`, `ongoing/**`, `specs/**`, `.specify/**`, `.opencode/**`,
  `career-ops/`, or secrets/`.env`.
- Do not commit, push, or open a PR.
- Do not send real emails, Telegram messages, or webhook requests. Tests must use a fake
  notifier or disabled delivery.
- Do not weaken `initData` validation, allowlist checks, approval version checks,
  idempotency, or audit events.
- Do not log `X-Telegram-Init-Data`, `BOT_TOKEN`, `GMAIL_*`, emails, message bodies, or
  other PII.

## Required behavior

1. **Alembic / migrations (T201–T205)**
   - Add `alembic`; create `backend/alembic.ini` and `backend/alembic/env.py`.
   - `env.py` must read `DATABASE_URL` via `app.config.Settings`, import
     `Base.metadata`, and support SQLite.
   - Create `0001_initial` for the current schema before alerts, and `0002_alerts` for the
     `alerts` table and useful indexes (`dedupe_key`, `created_at`, `ack_at`).
   - Remove `Base.metadata.create_all` from `create_app()`.
   - Add `scripts/db_migrate.sh` that runs `alembic upgrade head` in `backend/`.
   - Ensure importing `app.main` or creating the app on a clean, unmigrated DB does not
     crash because of `seed_demo` or missing tables. The app must not auto-create schema.
   - Add `/readyz` (health endpoint, no auth): return 200 when `SELECT 1` succeeds and the
     Alembic revision matches head. Return 503 when DB is unavailable or migrations are not
     applied.
   - Tests fixture must create a temp SQLite DB via `alembic upgrade head`; do not use
     `Base.metadata.create_all` in tests.

2. **Rate limiting (T206–T209)**
   - Implement a token bucket in `backend/app/rate_limit.py` with injectable clock.
   - State must be scoped to the FastAPI app/process and reset between test apps.
   - Env keys with defaults:
     - `RATE_LIMIT_DEFAULT=120` requests/min
     - `RATE_LIMIT_DECISIONS=30` requests/min
     - `RATE_LIMIT_ARTIFACT_EDIT=60` requests/min
     - `RATE_LIMIT_SETTINGS=10` requests/min
     - `RATE_LIMIT_AUTH_FAIL=20` requests/min
     - `RATE_LIMIT_SSE_CONNECTIONS=5` concurrent connections per user
   - Key by authenticated Telegram user id, otherwise by client IP.
   - Apply policies to the matching endpoints:
     - decisions: `POST /api/v1/approvals/{id}/decision`
     - artifact edit: `POST /api/v1/approvals/{id}/artifacts/{artifact_id}/edit`
     - settings: `/api/v1/settings`
     - auth failures: 401/403 per IP
     - SSE: concurrent connections to `/api/v1/events/stream`
     - default: other `/api/v1/*` requests
   - Exclude `/healthz` from rate limiting. Keep `/readyz` usable for probes as well.
   - Reject with `429`, JSON detail, `Retry-After` rounded up to seconds, and
     `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` headers. Include
     limit headers on allowed responses too.
   - A rejected decision must not create an action or mutate approval state.

3. **Structured logs (T210–T212)**
   - Implement `RequestIdMiddleware`: accept incoming `X-Request-ID` or generate UUID4,
     store in contextvar, and always return it in the response header. Guard against
     oversized/unsafe values.
   - Implement JSON access-log formatter with `LOG_FORMAT=json|text`, `LOG_LEVEL`.
   - Required fields: `timestamp`, `level`, `logger`, `event`, `request_id`, `method`,
     `path`, `status`, `duration_ms`, `user_id` (Telegram ID only or null), `error_type`
     when applicable.
   - Never log `X-Telegram-Init-Data`, tokens, request bodies, emails, or message text.
     Formatter must not crash on non-serializable values.

4. **Alerts (T213–T217)**
   - Add `Alert` model with `id`, `type`, `severity`, `dedupe_key`, `message`, `payload`,
     `created_at`, `delivered_at`, `ack_at`.
   - Implement `AlertService.raise_alert(type, severity, message, dedupe_key, payload)`.
     Persist first. Within 15 minutes for the same `dedupe_key`, do not create or deliver
     another alert.
   - Implement rules for: channel `limit_reached`/`error`/`paused`, source
     `rate_limited`/`error`, `action.failed >= 3` in 15 minutes, auth failure burst
     (`>=20` in 5 minutes), `backup.failed`, and `migration.failed`. Rules can be called
     from services/startup helpers; add a public helper for backup/migration failures.
   - Implement `AlertNotifier`:
     - Telegram Bot API via `httpx` only when Telegram delivery is enabled, `BOT_TOKEN`
       and `ADMIN_CHAT_ID` are present; add a disabled-by-default setting
       (`TELEGRAM_BOT_ENABLED=false`) and `ALERT_WEBHOOK_URL=""`.
     - Optional webhook only when `ALERT_WEBHOOK_URL` is non-empty; disabled by default.
     - Delivery failures must not break the request. Log without secrets and leave
       `delivered_at` null. With disabled channels, persist and log only.
   - Keep `/api/v1/alerts` authenticated. Provide:
     - `GET /api/v1/alerts?active=true` returning `{"items": [...]}`; active means
       `ack_at IS NULL`.
     - `POST /api/v1/alerts/{id}/ack` setting `ack_at`; return updated alert, 404 if
       missing.
   - Preserve `/api/v1/summary` `alerts` shape (`type`, `channel`, `message`) and merge
     active persisted alerts with derived channel/source alerts without duplicates.
     Existing tests and Playwright expect the seeded channel/source alerts.

5. **Config and docs (T219)**
   - Add new env settings to `backend/app/config.py` and `backend/.env.example`.
   - Update `backend/README.md` with migration startup, `/readyz`, alerts API, rate limits,
     log flags, and single-process limitation.
   - Do not create new feature tests here; run existing tests to prove compatibility.

6. **ADR notes and code links**
   - Create ADR files for the decisions in this task and list implementation symbol links
     in each ADR.
   - Put `# ADR: docs/adr/NNNN-...md` above the relevant code symbols.
   - Include the ADR files and code link locations in your report.

## Evidence required
- Exact commands run and their results:
  - `cd backend && uv sync --extra dev` (if dependency resolution changes)
  - `cd backend && uv run pytest`
  - temporary DB migration check: `alembic upgrade head`, `downgrade`, `upgrade`
  - `cd backend && uv run python -c "from app.main import create_app"` on clean/no-schema
    environment if practical
- List of changed files with one-line reasons.
- ADR files created or updated, or `ADR: no new decisions`.
- Code decision links added with file and symbol locations.
- Remaining risks/blockers and anything delegated to W2/W3.
