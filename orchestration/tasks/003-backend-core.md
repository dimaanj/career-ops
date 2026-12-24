# Task 003-backend-core: SSE contract and test reset endpoint (GREEN)

## Role
Read `.opencode/agents/jobsearch-implementer.md` and follow it.

## Required skills (read before work)
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/test-driven-development/SKILL.md`
- `.opencode/skills/stack-standards/SKILL.md`
- `.opencode/skills/docs-lookup/SKILL.md` (before using any library/API not already in this codebase)
- `.opencode/skills/systematic-debugging/SKILL.md` (if tests fail unexpectedly)
- `.opencode/skills/code-simplifier/SKILL.md` (refactor pass after tests are green)
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Implement the approved backend contract for P0-003 in GREEN phase:
- configurable `Settings` fields for app env, SSE intervals and test reset mode;
- SSE `Last-Event-ID` replay, clamp/invalid handling, time-based heartbeat, clean disconnect;
- test-only `POST /api/v1/test/reset` with token gate, 404 when disabled/production,
  FK-safe full reset + `sqlite_sequence` + limiter reset + `seed_demo`;
- ADR notes and `ADR:` links.

The RED tests already exist and must not be edited by this task.

## Spec references
- `ongoing/P0-003-sse-e2e-isolation/spec.md` (FR-301..FR-308, SC-301, SC-303)
- `ongoing/P0-003-sse-e2e-isolation/plan.md` (sections Interfaces, Review Focus,
  Task 003-backend-core)
- `ongoing/P0-003-sse-e2e-isolation/tasks.md`
- `ongoing/P0-003-sse-e2e-isolation/grill.md`
- `.specify/memory/constitution.md`

## Context
RED from `003-backend-tests` (do not modify tests):
- `backend/tests/test_sse.py` (9 tests) and `backend/tests/test_test_support.py` (6 tests).
- Last run of
  `cd backend && uv run --offline pytest tests/test_sse.py tests/test_test_support.py -q`
  gave 10 failed / 5 passed.
- Failures are expected missing behavior:
  - `Last-Event-ID` header/query/precedence not implemented (`stream.connected` reports
    current max instead of requested older id);
  - heartbeat is tick-based (15 ticks), not time-based;
  - reset route is absent; because `frontend/dist` is mounted at `/`, POST to a missing
    `/api/v1/test/reset` currently returns **405** from StaticFiles instead of required **404**.
  - The worker must ensure the reset tests get 404 when disabled or `app_env == "production"`,
    including while StaticFiles is mounted. Do not delete or weaken the static mount.
- `RateLimiter.reset()` already exists and clears both buckets and SSE connection counters.
- `RateLimitMiddleware` already acquires/releases SSE connections around the ASGI call for
  `GET /api/v1/events/stream` (policy `sse`, `settings.rate_limit_sse_connections`).
- `seed_demo(db)` in `backend/app/seed.py` returns early if any `Vacancy` exists; reset must
  delete rows before calling it. Seed expects seeded IDs 1..3 for pending approvals.
- Existing app wiring: `create_app` sets `app.state.session_factory`, `app.state.settings`,
  `app.state.rate_limiter`; routers included under `/api/v1`.
- Existing ADRs: `docs/adr/0001`..`0005`; next free number is `0006`.
- Test `test_reset_restores_seeded_state_and_clears_rate_limits` checks:
  - 200 `{"status":"reset"}`;
  - 3 pending approvals with IDs `{1,2,3}`;
  - actions return to baseline (seed has existing action rows, so not literal 0);
  - `Event` max/count return to baseline (event IDs are re-seeded identically);
  - `sqlite_sequence` reset so seed IDs start from 1;
  - rate limiter cleared (`settings`/`decision` buckets freed);
  - reset token never appears in logs.
- Reset tests use `TestClient(app)` with `app_env="production"` / `e2e_test_mode` combos and
  `X-E2E-Token` header cases. Token compare MUST use `hmac.compare_digest`; empty configured
  token must not authorize anything.

## Allowed files
- `backend/app/config.py` — add Settings fields and defaults.
- `backend/app/routers/events.py` — SSE contract implementation.
- `backend/app/schemas.py` — add `ResetResponse`.
- `backend/app/routers/test_support.py` — new thin HTTP adapter (or equivalent).
- `backend/app/main.py` — conditional wiring and 404 behavior for disabled reset.
- `backend/.env.example` — document new settings with safe defaults.
- `docs/adr/**` — create ADR notes and update ADR index if the repo convention requires it.

## Forbidden
- Do NOT edit `backend/tests/**` (tests belong to `003-backend-tests`; report a conflict
  instead of weakening tests). If a RED test contradicts the approved spec, stop and report
  the contradiction first; never adapt or weaken the test to pass.
- Do NOT edit frontend/**, `.specify/**`, `.opencode/**`, migrations, `backend/data/app.db`,
  `career-ops/`, secrets or `.env`.
- Do NOT add new dependencies.
- Do NOT commit, push, or open a PR.

## Contract (approved)
- `Settings`:
  - `app_env: str = "development"`
  - `sse_poll_seconds: float = 1.0`
  - `sse_heartbeat_seconds: float = 15.0`
  - `e2e_test_mode: bool = False`
  - `e2e_reset_token: str = ""`
- `POST /api/v1/test/reset`:
  - enabled only when `e2e_test_mode=True` and `app_env != "production"`;
  - otherwise 404 even with StaticFiles mounted (currently 405);
  - header `X-E2E-Token`; missing/empty/wrong token → 403; response 200
    `{"status": "reset"}` with `response_model=ResetResponse`;
  - token check uses `hmac.compare_digest`; never log token;
  - logic in a service/helper without FastAPI imports; router stays thin.
- Reset transaction/order:
  - delete child rows before parents, FK-safe: `actions`, `approvals`, `artifacts`,
    `contacts`, `events`, `vacancies`, `runs`, `sources`, `channels`, `settings`, `alerts`
    (verify actual FK graph in `backend/app/models.py`; `alerts` has no FK but clear it);
  - reset `sqlite_sequence` when the table exists (SQLite);
  - `rate_limiter.reset()`;
  - `seed_demo(db)` then commit in one session/transaction.
- SSE `GET /api/v1/events/stream`:
  - header `Last-Event-ID` takes precedence over query `last_event_id`;
  - invalid/non-numeric/negative id ignored → start at current max;
  - id greater than current max clamped to current max (no old events replayed);
  - no id → start at current max;
  - `event: stream.connected` data `{"last_event_id": <int>}` reflects starting point;
  - emit only events with `id > last_id` (keep limit 50 per poll);
  - heartbeat comment `: heartbeat` after `sse_heartbeat_seconds` idle (time-based, not ticks);
  - poll interval uses `sse_poll_seconds`;
  - clean generator exit on client disconnect and `asyncio.CancelledError`; ensure SSE
    connection slot is released (middleware releases on ASGI return).
  - Keep 401/403 auth behavior and SSE connection rate-limit headers.

## Architecture and contracts (per architecture-guidelines)
- Contract files to sync: `backend/app/schemas.py` (`ResetResponse`), `backend/.env.example`
  (new settings). `frontend/src/types.ts` only if a frontend API type changes (it does not
  in this task); `specs/001-telegram-mini-app/contracts/api.md` update belongs to task
  `003-docs` (do not edit it here unless required by current handoff; report it as pending).
- No ORM models returned from route; `response_model=ResetResponse`.
- Pure parsing/clamping helpers for `Last-Event-ID` and pure reset service should not import
  FastAPI. Keep router thin.
- Typed errors / no swallowed exceptions. No new `any`/`# type: ignore`/TODO stubs,
  no obvious comments, no dead code.

## TDD steps (mandatory)
- [ ] First run the RED tests and record exact output:
  `cd backend && uv run --offline pytest tests/test_sse.py tests/test_test_support.py -q`
  (expected: 10 failed / 5 passed, failures due to missing settings/route/behavior).
- [ ] Implement settings + SSE + reset incrementally; run focused tests after each step.
- [ ] GREEN: all `tests/test_sse.py` and `tests/test_test_support.py` pass.
- [ ] Full suite: `cd backend && uv run --offline pytest`
  must be fully green (old + new).
- [ ] Refactor pass (`code-simplifier`): dead code/aliases, early returns, duplication;
  tests stay green.
- [ ] Do not weaken tests or auth/rate-limit/reset-token checks to make them pass.

## ADR notes
- Create ADR note(s) under `docs/adr/` for non-trivial decisions (at least: test-only reset
  safety/404 semantics with StaticFiles; SSE `Last-Event-ID` replay/clamp/heartbeat and
  configurable intervals). Use free numbers starting at `0006`; do not overwrite existing
  ADRs. Add `ADR: docs/adr/<file>.md` comments above new symbols/functions/classes.
- Update `docs/adr/README.md` index only if the repo convention expects it.

## Docs / API checks
- Document new env vars in `backend/.env.example`:
  `APP_ENV=development`, `SSE_POLL_SECONDS=1.0`, `SSE_HEARTBEAT_SECONDS=15.0`,
  `E2E_TEST_MODE=false`, `E2E_RESET_TOKEN=`.
- Use installed library sources/types or Context7 via `docs-lookup` before relying on
  Starlette streaming/ASGI cancellation or SQLAlchemy/SQLite `sqlite_sequence` behavior.

## Quality passes
- `security-audit`: token compare timing-safe, no token/initData logging, reset unreachable
  in production/disabled, no auth/limit weakening, no injection.
- `test-quality-review`: do not edit RED tests; confirm they still fail if behavior breaks.
- `pr-diff-reviewer`: only allowed files changed, no new deps, no test/production scope leak,
  no commit/push, `git diff --check` clean.

## Evidence required
- Exact RED command/output summary and GREEN command/output summary.
- Changed files list with one-line reasons.
- ADR notes created and `ADR:` links.
- Full backend pytest result.
- Security audit summary, test-quality review note, `pr-diff-reviewer` verdict/checklist,
  `git diff --check` result.
- Remaining issues/risks for `003-frontend-e2e`/`003-ci`.
