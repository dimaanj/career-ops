# Task 002-tests: add P0-002 regression tests

## Role
Read `.opencode/agents/jobsearch-test-writer.md` and follow it.

## Goal
Add focused backend pytest coverage for FR-201…FR-215 and SC-201…SC-205 without changing
production code. Report any production bug with a failing test and expected behavior.

## Spec references
- `ongoing/P0-002-db-observability/spec.md`
- `ongoing/P0-002-db-observability/plan.md`
- `ongoing/P0-002-db-observability/grill.md`
- `ongoing/P0-002-db-observability/tasks.md`: T205, T209, T212, T217
- `.specify/memory/constitution.md`
- Implemented code under `backend/app/**` and `backend/alembic/**`

## Context
- W1 implemented Alembic, rate limiting, logging, alerts and `/readyz`.
- Existing fixtures use temporary SQLite databases. Do not use real network or external
  credentials. Delivery tests must use a fake notifier or disabled delivery.
- Existing 22 tests and API contracts must stay green.
- Read the ADR notes under `docs/adr/` for decisions this task tests. Do not edit ADR files
  in this task. Report `ADR: no new decisions` unless a test-only decision truly needs an
  ADR; in that case report it to the orchestrator instead of creating it.

## Allowed files
- `backend/tests/**` only.

## Forbidden
- Do not edit `backend/app/**`, `backend/alembic/**`, `frontend/**`, specs, agents, or
  secrets.
- Do not weaken auth, approval, idempotency, or audit checks.
- Do not send real emails, Telegram messages, or webhook requests.
- Do not commit, push, or open a PR.

## Required behavior
Add tests covering at least:

1. **Alembic (T205 / SC-201, SC-205)**
   - `alembic upgrade head` on an empty temp DB creates all tables and lets the app serve
     `/api/v1/summary` with a migrated fixture.
   - `upgrade → downgrade → upgrade` on a temp DB succeeds.
   - `/readyz` is 503 before migrations or with unavailable DB, and 200 after migrations.

2. **Rate limiting (T209 / FR-205…FR-207, SC-202)**
   - The 31st decision request in one minute returns `429` with `Retry-After` and
     `X-RateLimit-*`; no action is created.
   - Rate limit recovers after the injected clock advances.
   - `/healthz` stays 200 when other limits are exhausted.
   - Separate auth-failure limit returns `429` after 20 failures from one IP.
   - Exercise artifact-edit, settings, and SSE/concurrency behavior where practical.

3. **Logging (T212 / FR-208…FR-210, SC-203)**
   - Capture logs for a request with `X-Request-ID: test-123`; assert JSON fields
     (`request_id`, `method`, `path`, `status`, `duration_ms`) and response header.
   - Assert `X-Telegram-Init-Data`, tokens, and email are absent from log output.
   - Generated request id appears when the incoming header is absent.
   - Formatter does not crash on non-serializable values.

4. **Alerts (T217 / FR-211…FR-214, SC-204)**
   - Repeated rule trigger within 15 minutes creates/delivers one alert.
   - Fake/disabled notifier: persisted alert, no real send, delivery selection works.
   - `GET /api/v1/alerts?active=true` and `POST /api/v1/alerts/{id}/ack` behavior.
   - Summary preserves existing alert shape/message and merges active alerts without
     duplicates.
   - Rules for channel/source statuses, action failure series, auth burst, backup failure
     and migration failure.

Run `cd backend && uv run pytest` and report exact counts and any failing tests. If a test
reveals a production bug, leave the failing test in place and report the file, behavior,
and expected fix to the implementer.
