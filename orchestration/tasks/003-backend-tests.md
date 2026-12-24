# Task 003-backend-tests: SSE and test-support contracts (RED)

## Role
Read `.opencode/agents/jobsearch-test-writer.md` and follow it.

## Required skills (read before work)
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/test-driven-development/SKILL.md`
- `.opencode/skills/stack-standards/SKILL.md`
- `.opencode/skills/docs-lookup/SKILL.md` (before using any library/API not already in this codebase)
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Write failing backend tests that define the contract for task P0-003: SSE
`Last-Event-ID`/heartbeat/disconnect behavior and test-only `POST /api/v1/test/reset`.
Production code must not be changed in this task. Tests must fail for the right reasons
(missing settings/route/behavior), not due to test bugs.

## Spec references
- `ongoing/P0-003-sse-e2e-isolation/spec.md` (FR-301..FR-308, SC-301, SC-303)
- `ongoing/P0-003-sse-e2e-isolation/plan.md` (sections Interfaces, Review Focus,
  Task 003-backend-tests)
- `ongoing/P0-003-sse-e2e-isolation/tasks.md`
- `ongoing/P0-003-sse-e2e-isolation/grill.md`
- `.specify/memory/constitution.md`

## Context
Current state:
- `backend/app/routers/events.py` hardcodes `asyncio.sleep(1)` and heartbeat every 15 ticks;
  it ignores `Last-Event-ID`, has no configurable intervals and no explicit cancel handling.
- `backend/app/config.py` has no `app_env`, `sse_poll_seconds`, `sse_heartbeat_seconds`,
  `e2e_test_mode`, `e2e_reset_token`.
- `backend/app/routers/test_support.py` does not exist; `main.py` does not register it.
- Existing fixtures in `backend/tests/conftest.py`: `make_test_app`, `upgrade_database`,
  `make_init_data`, `dev_app`, `client`, `strict_app`, `strict_client`, `auth_headers`.
- `RateLimiter.reset()` exists from P0-002.

Contract (approved):
- `Settings`: `app_env="development"`, `sse_poll_seconds=1.0`,
  `sse_heartbeat_seconds=15.0`, `e2e_test_mode=False`, `e2e_reset_token=""`.
- `POST /api/v1/test/reset`: header `X-E2E-Token`, 200 `{"status":"reset"}`, 403
  missing/wrong token, 404 when disabled or `app_env="production"`.
- SSE `Last-Event-ID` header (query `last_event_id` fallback), clamp to max, ignore
  non-numeric, `stream.connected` carries `last_event_id`, `: heartbeat` when idle,
  disconnect/cancel releases the SSE connection slot.
- Reset deletes all table rows FK-safely, resets `sqlite_sequence`, clears limiter and
  calls `seed_demo` in one transaction; seeded state has 3 pending approvals.

## Allowed files
- `backend/tests/test_sse.py` — new SSE contract tests.
- `backend/tests/test_test_support.py` — new reset endpoint contract tests.
- `backend/tests/conftest.py` — only if a shared helper is strictly needed; do not weaken
  existing fixtures/auth.

## Architecture and contracts (per architecture-guidelines)
- Tests must use explicit public API/HTTP behavior; no direct ORM state assertions where an
  API/DTO response proves the contract, except where the reset contract explicitly requires
  checking DB/limiter state.
- Keep tests deterministic and isolated on `tmp_path` SQLite databases.
- No production code edits; do not add dependencies.

## Required tests (from plan)
In `test_sse.py` add a `live_server(app)` fixture on real `uvicorn` with a free port
(streaming/disconnect through TCP; `ASGITransport` is not suitable for infinite streams) and
settings `sse_poll_seconds=0.02`, `sse_heartbeat_seconds=0.05` where needed:
- `test_sse_requires_auth_in_strict_mode` → 401 without `initData` in strict mode.
- `test_sse_delivers_new_event_after_connect` → approve/decision via API, stream emits
  `event: action.sent` with `id` within 2 s.
- `test_sse_last_event_id_replays_only_newer` → header `Last-Event-ID=<A>` emits only B.
- `test_sse_query_last_event_id_fallback` → query `last_event_id=<A>` behaves the same.
- `test_sse_clamps_future_last_event_id` → `Last-Event-ID=999999` emits `stream.connected`
  with current max and no old events.
- `test_sse_invalid_last_event_id_ignored` → `Last-Event-ID: abc` is not 500/422, starts at
  current max.
- `test_sse_heartbeat_emitted_when_idle` → `: heartbeat` within ~1 s when idle.
- `test_sse_disconnect_releases_connection_slot` → with `rate_limit_sse_connections=1`,
  second stream gets 429; after closing the first, a new stream is accepted and streams.

In `test_test_support.py`:
- `test_reset_returns_404_when_e2e_mode_disabled`.
- `test_reset_returns_404_in_production_even_when_mode_enabled` (`app_env="production"`,
  `e2e_test_mode=True`).
- `test_reset_returns_403_without_or_wrong_token` (missing header and wrong token).
- `test_reset_restores_seeded_state_and_clears_rate_limits` → mutate via approve/decision,
  reset with valid token, assert 3 pending approvals, 0 actions, seed IDs usable again, and
  limiter no longer blocks (e.g. after exhausting settings/decision limit).
- `test_reset_keeps_sse_reconnect_working` → after reset a new stream returns
  `stream.connected` with current max (if stable; otherwise move scenario to E2E and say so).

## TDD steps (mandatory)
- [ ] Add tests first; run
  `cd backend && uv run pytest tests/test_sse.py tests/test_test_support.py -q`.
- [ ] Record RED output and explain which production gap each test catches.
- [ ] Verify RED is due to missing settings/routes/behavior, not test bugs.
- [ ] Do not implement production changes; report what remains for `003-backend-core`.

## Docs / API checks
- Check current FastAPI/Starlette streaming/Testing APIs via installed sources/types or
  Context7 (`docs-lookup`); report library/version/source used.

## Quality passes
- `test-quality-review`: each test must name the break it catches; include a mutation/edge
  check rationale; avoid mock-only/tautological tests and over-mocking; test real behavior.
- `security-audit`: tests must not leak secrets/tokens/initData in logs and must not weaken
  auth/allowlist/rate limits; reset token not logged.
- `pr-diff-reviewer`: only allowed files changed, no production code, no new deps, no
  commit/push.

## ADR notes
- Test-only task: report `ADR: no new decisions` unless a test adds a new non-trivial
  decision; do not edit `docs/adr/`.

## Forbidden
- Do not edit production code (`backend/app/**`), migrations, frontend, `.specify/`,
  `.opencode/**`, `career-ops/`, secrets, or `.env`.
- Do not commit, push, or open a PR.

## Evidence required
- Exact command run and RED output summary with failure reasons per test.
- List of changed files with one-line reasons.
- Test-quality review verdict and edge-case/mutation rationale.
- Security review summary.
- `pr-diff-reviewer` verdict/checklist.
- ADR line (`ADR: no new decisions` or new note).
- Remaining risks/blockers for implementer.
