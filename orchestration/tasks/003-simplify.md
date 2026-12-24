# Task 003-simplify: code-simplifier pass and small P2 hardening for P0-003

## Role
Read `.opencode/agents/jobsearch-implementer.md` and follow it.

## Required skills
- `.opencode/skills/code-simplifier/SKILL.md`
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/stack-standards/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`

## Goal
Run a `code-simplifier` pass over P0-003 changes without changing behavior (tests stay
green after every step), and close selected P2 hardening/cleanup notes from the reviews.
Do not expand scope into new features.

## Context / current state
P0-003 backend, frontend E2E, CI and docs are implemented and reviewed; full
`./scripts/check.sh` / backend pytest / Playwright currently green. DB schema/migrations
unchanged. Review P2 notes relevant here:
- `frontend/playwright.config.ts`: `E2E_PORT` is interpolated unquoted into shell/URLs;
  validate it (e.g. `/^\d+$/` and fail fast) and/or quote safely; cleanup removes
  `-wal`/`-shm` but not leftover `-journal`; default `e2e-reset-token` duplicated between
  config and `frontend/e2e/fixtures.ts` (optional cleanup; do not create unnecessary
  abstraction).
- `backend/app/test_reset.py`: `db.commit()` after `seed_demo(db)` may be redundant because
  `seed_demo` commits internally; inspect and either remove redundant commit if rollback
  semantics remain correct, or make transaction ownership explicit (test rollback must
  stay green).
- `backend/app/main.py`: `_FrontendStaticMount.matches` duplicates Starlette
  `get_route_path` logic; can import `get_route_path` from `starlette.routing` if installed
  version supports and tests/probes stay green.
- `docs/adr/0006-003-backend-core-sse-last-event-id-heartbeat.md`: wording about 19-digit
  bound being "SQLite INTEGER max" is imprecise; clarify that bound safely rejects/handles
  oversized values and clamping to current max happens before DB use. Update ADR 0007
  wording only if transaction ownership / helper module description is now stale.
- `backend/app/routers/events.py`: optional remove redundant `float(settings...)` casts if
  no behavior change.
- Optional test hygiene from reviews: `fixtures.ts` may assert reset response body
  `{"status":"reset"}`; do not weaken existing tests.

## Allowed files
- `backend/app/main.py`
- `backend/app/routers/events.py`
- `backend/app/config.py`
- `backend/app/routers/test_support.py`
- `backend/app/test_reset.py`
- `backend/app/schemas.py`
- `backend/tests/test_sse.py`, `backend/tests/test_test_support.py`,
  `backend/tests/conftest.py` (only cleanup/strengthening; no weakening)
- `frontend/playwright.config.ts`
- `frontend/e2e/fixtures.ts`, `frontend/e2e/miniapp.spec.ts`,
  `frontend/e2e/sse-live.spec.ts`, `frontend/e2e/polling-fallback.spec.ts`
- `frontend/src/hooks/useEventStream.ts`
- `docs/adr/0006-...`, `docs/adr/0007-...`, `docs/adr/0008-...`, `docs/adr/0009-...`
  (wording/link sync only)

## Forbidden
- No behavior changes beyond explicit validation/cleanup above; no new features.
- No new dependencies; no edits to `.github/workflows/ci.yml`, README/ORCHESTRATION,
  contracts/api.md (already synced), other specs, `.specify/**`, `.opencode/**`,
  `career-ops/`, secrets or `.env`.
- Do not weaken auth/rate-limit/reset-token/approval checks or delete tests.
- Do not commit, push, open a PR, or dispatch workers.

## Process
- [ ] Read `code-simplifier` skill; review diff of all P0-003 changed files.
- [ ] Simplify one small thing at a time; after each change run the narrow relevant tests
  (`backend pytest` focused/full, `frontend npm run typecheck && npm run test:e2e` as
  appropriate). If behavior changes unexpectedly, stop and revert that simplification.
- [ ] Implement the explicit P2 hardenings above (E2E_PORT validation, -journal cleanup,
  ADR wording, transaction/commit clarity, optional route helper/import cleanup).
- [ ] Verify frontend E2E still passes twice / single middle test if config changed;
  backend full suite green; `git diff --check` clean.
- [ ] Report what changed/deleted and proof tests stayed green.

## Evidence required
- Changed files with one-line reasons; explicit list of simplifications/P2 fixes.
- Test commands + results (backend focused/full; frontend typecheck, E2E; check.sh if run).
- `git diff --check`, scope check, security/test-quality/diff-review verdicts.
- Any P2 deferred with reason; no commit/push.
