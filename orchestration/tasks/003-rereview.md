# Task 003-rereview: independent read-only re-review of P0-003 backend fixes

## Role
Read `.opencode/agents/jobsearch-reviewer.md` and follow it. You are READ-ONLY:
do not edit files, do not fix code, do not commit or push.

## Required skills
- `.opencode/skills/requesting-code-review/SKILL.md`
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/code-simplifier/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Verify that the previous review's P1 findings are fixed and check the new changes for
regressions/security/test-quality/architecture/ADR issues before the task moves on.

## Context
Previous review (`003-review`) returned CHANGES_REQUESTED with two P1 findings:
1. `/api/v1/{rest:path}` catch-all in `backend/app/main.py` broke 405 + `Allow` and
   trailing-slash 307 redirects for existing API routes.
2. `parse_last_event_id` in `backend/app/routers/events.py` raised `ValueError` for
   numeric ids longer than 4300 digits (500/aborted stream).

Fix worker (`003-backend-fix`) reports:
- replaced catch-all with `_FrontendStaticMount` returning `Match.NONE` for `/api/v1`
  and `/api/v1/*` (ADR 0007 updated);
- bounded `parse_last_event_id` to 19 digits (ADR 0006 updated);
- added `Field(gt=0)` validation for SSE intervals in `config.py`;
- moved pure reset helpers to `backend/app/test_reset.py` (new file);
- added regression/strength tests in `test_sse.py` and `test_test_support.py`;
- focused 25 passed; full backend suite 79 passed / 1 warning; mutation checks reported
  catching tick-based heartbeat, hardcoded poll=1.0, reset order omission, early commit;
- `git diff --check` clean; no commit/push.

Also present in the same working tree: tests from `003-fix-tests` (strengthened heartbeat,
poll latency, oversized Last-Event-ID, settings validation, reset rollback/count tests).
All are part of the current review scope.

## Spec references
- `ongoing/P0-003-sse-e2e-isolation/spec.md`
- `ongoing/P0-003-sse-e2e-isolation/plan.md`
- `ongoing/P0-003-sse-e2e-isolation/tasks.md`
- `ongoing/P0-003-sse-e2e-isolation/grill.md`
- `.specify/memory/constitution.md`

## Files in current dirty tree (review these)
- Modified: `backend/.env.example`, `backend/app/config.py`, `backend/app/main.py`,
  `backend/app/routers/events.py`, `backend/app/schemas.py`,
  `backend/tests/conftest.py`, `ongoing/P0-003-*/spec.md`, `grill.md`.
- New: `backend/app/routers/test_support.py`, `backend/app/test_reset.py`,
  `backend/tests/test_sse.py`, `backend/tests/test_test_support.py`,
  `docs/adr/0006-003-backend-core-sse-last-event-id-heartbeat.md`,
  `docs/adr/0007-003-backend-core-test-reset-endpoint.md`.
- `orchestration/tasks/003-*.md` are orchestration artifacts; ignore for code findings.

## Required checks
1. **P1 #1 closure**: verify with read-only TestClient probe / tests (with static mount):
   - wrong-method existing API route → 405 with `Allow`;
   - trailing-slash existing route → 307 (or appropriate redirect);
   - genuinely unknown `/api/v1/*` → 404 JSON, not static 405;
   - disabled/production `POST /api/v1/test/reset` → 404 with static mount;
   - real API routes and `/` static HTML still work;
   - inspect `_FrontendStaticMount` implementation for Starlette compatibility, routing
     order, security, and whether any real route/static asset is shadowed.
2. **P1 #2 closure**: huge numeric `Last-Event-ID` header and query (e.g. 5000 digits)
   produce no 500/aborted stream; behavior matches spec (clamp or ignore to current max);
   check `_MAX_EVENT_ID_DIGITS` boundary and ASCII/whitespace/negative/zero handling.
3. **Config validation**: `sse_poll_seconds`/`sse_heartbeat_seconds` reject <=0; defaults
   unchanged; env override behavior; no startup surprise for existing `.env`.
4. **Reset module extraction**: `backend/app/test_reset.py` has no FastAPI imports, router
   thin, gating re-check intentional; FK-safe order covers all tables; rollback behavior
   via tests; token compare/log safety unchanged.
5. **Tests quality**: strengthened heartbeat/poll timing tests are discriminating but not
   flaky; oversized ID header+query tests; reset count/rollback tests; no weakened existing
   auth/rate-limit tests; mutation check rationale.
6. **ADR**: 0006/0007 wording matches final code (19-digit bound, `_FrontendStaticMount`
   behavior, 405/307/404 semantics, module path links resolve); `ADR:` links correct.
7. **Scope/cleanliness**: no new dependencies, secrets/PII, no unrelated files; no TODO
   stubs/dead code; `git diff --check` clean.

## Commands (read-only)
- `git status --short`, `git diff`, `git diff --check`
- `cd backend && UV_CACHE_DIR=../.uv-cache uv run --offline pytest -q`
- Focused: `tests/test_sse.py tests/test_test_support.py -q`
- Read-only probes are allowed; leave no edits.

## Output
- Verdict: `APPROVE_WITH_FOLLOWUPS` or `CHANGES_REQUESTED`.
- P0/P1/P2 findings with `file:line`, evidence, expected behavior.
- Explicit closure status for previous P1 #1 and P1 #2.
- Architecture/contract, security, test-quality, pr-diff-reviewer, ADR sections.
- `Declined to judge` + checks actually run with results.

Do not edit files, do not commit or push.
