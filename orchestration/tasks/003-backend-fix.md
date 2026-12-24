# Task 003-backend-fix: close P1 review findings for P0-003 backend

## Role
Read `.opencode/agents/jobsearch-implementer.md` and follow it.

## Required skills (read before work)
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/test-driven-development/SKILL.md`
- `.opencode/skills/systematic-debugging/SKILL.md`
- `.opencode/skills/stack-standards/SKILL.md`
- `.opencode/skills/docs-lookup/SKILL.md` (verify Starlette routing semantics in installed
  sources before changing the fallback)
- `.opencode/skills/code-simplifier/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Fix the independent review's two P1 findings and the directly related test/ADR gaps,
keeping the full backend suite green. Work in the current worktree.

## Spec references
- `ongoing/P0-003-sse-e2e-isolation/spec.md` (FR-301..FR-308, SC-301, SC-303)
- `ongoing/P0-003-sse-e2e-isolation/plan.md`
- `ongoing/P0-003-sse-e2e-isolation/tasks.md`
- `ongoing/P0-003-sse-e2e-isolation/grill.md`
- `.specify/memory/constitution.md`
- Review report delivered by `003-review` (summary below).

## Must fix — P1 (blocker for merge)

### P1 #1 — fallback route breaks 405 and trailing-slash redirects
File: `backend/app/main.py` (current `/api/v1/{rest:path}` catch-all, lines ~159-166).

Problem: blanket catch-all for all methods shadows Starlette's method/redirect handling for
existing routes. Verified regressions:
- `GET /api/v1/approvals/1/decision` → 404 (must stay **405** with `Allow`);
- `DELETE /api/v1/approvals/1` → 404 (must stay **405**);
- `POST /api/v1/approvals/1/decision/` → 404 (must stay **307** redirect);
- `GET /api/v1/vacancies/` → 404 (must stay **307** redirect).

Expected behavior after fix:
- existing API routes keep normal 405 (with `Allow` header) for wrong methods and 307
  redirects for trailing slash;
- unknown `/api/v1/*` paths still return 404 JSON (not static 405);
- disabled/production `POST /api/v1/test/reset` still returns 404 even with
  `frontend/dist` StaticFiles mounted;
- static mount at `/` and real API routes remain intact.

Suggested approach: make fallback narrow/method-and-path aware, or handle only genuinely
unmatched paths without preempting route matching; verify behavior with read-only probes or
tests. Add regression tests for 405 on wrong method (with `Allow`), trailing-slash 307,
unknown `/api/v1/*` 404, and disabled reset 404 while static mount exists.

### P1 #2 — huge numeric Last-Event-ID raises ValueError → 500/aborted stream
File: `backend/app/routers/events.py` (`parse_last_event_id`, lines ~20-26).

Problem: `isdigit()` passes for a 5000-digit string, then `int(value)` raises
`ValueError: Exceeds the limit (4300 digits)`; `resolve_start_event_id` propagates it before
the first yield of `event_generator`. Both header `Last-Event-ID` and query
`?last_event_id=` are affected.

Expected: huge numeric IDs are accepted as a very large positive number and clamped to the
current max (or treated as invalid and ignored to start at current max), never 500/aborted.
Suggested: bound length (for example reject/short-circuit > 18 digits) or catch `ValueError`;
add tests for >4300-digit header and query values, keeping existing clamp/invalid tests green.

## Should fix — directly related P2 quality/ADR gaps

- `docs/adr/0007-003-backend-core-test-reset-endpoint.md` lines ~22-26: wording says
  "404 при любом методе" and omits 405/redirect behavior. Update wording after P1 #1.
- `backend/app/config.py`: validate `sse_poll_seconds` and `sse_heartbeat_seconds` with
  Pydantic `Field(gt=0)` (or defensively guard generator) so zero/negative values cannot
  create a tight loop; add settings validation test if `Settings` accepts those values.
- Strengthen test quality:
  - heartbeat test must distinguish time-based heartbeat from old `ticks % 15` behavior
    (for example poll=0.2, heartbeat=0.05, deadline < old tick interval);
  - add direct evidence that `sse_poll_seconds` is actually used (short poll delivers
    observably faster than 1s default) or equivalent timing assertion;
  - reset test should assert `Alert`, `Run`, and `Contact` row counts are restored/cleared
    as expected (deleting any of them from reset order must fail a test);
  - add rollback test if feasible: failure during reset/reseed leaves DB consistent
    (or document as follow-up if not practical without invasive hooks).
- Optional architecture cleanup (review P2): move pure reset helpers out of the
  FastAPI-importing `routers/test_support.py` into a dedicated module such as
  `backend/app/test_reset.py`; router stays thin and re-checks gating. Only if it keeps diff
  clear and tests green.

Do NOT edit `specs/001-telegram-mini-app/contracts/api.md` or README/ORCHESTRATION docs
(owned by `003-docs` later). `frontend/src/types.ts` unchanged.

## Allowed files
- `backend/app/main.py`
- `backend/app/routers/events.py`
- `backend/app/config.py`
- `backend/app/routers/test_support.py`
- `backend/app/test_reset.py` (or `backend/app/services.py` only if moving pure reset helpers)
- `backend/tests/test_sse.py`
- `backend/tests/test_test_support.py`
- `backend/tests/conftest.py` (only if shared helper needed; no weakening)
- `docs/adr/0007-003-backend-core-test-reset-endpoint.md` (and 0006 if intervals wording
  needs sync)
- `backend/.env.example` (only if config docs change)

Do NOT edit other files; do not add dependencies; do not commit/push; do not weaken
auth/rate-limit/reset-token checks or existing RED test intent.

## TDD steps
- [ ] Add failing regression tests first for P1 #1 and P1 #2; record RED output.
- [ ] Implement minimal fixes; run focused tests green.
- [ ] Strengthen the P2 tests listed above; verify each catches its named regression
  (mutation check where practical).
- [ ] Full suite: `cd backend && UV_CACHE_DIR=../.uv-cache uv run --offline pytest -q`
  fully green.
- [ ] `git diff --check` clean.

## ADR notes
- Update ADR 0007 wording to match final fallback behavior; add `ADR:` link if new helper
  symbol is created. Update 0006 if config validation is a new decision worth noting.

## Quality passes
- `security-audit` and `test-quality-review` on changed files.
- `pr-diff-reviewer` scope/checklist; only allowed files, no new deps/secrets/commits.

## Evidence required
- Exact RED/GREEN commands and outputs.
- Findings-by-finding response: how each P1 was fixed, which test fails on regression.
- P2 items fixed or explicitly deferred with reason.
- Changed files with one-line reasons; full pytest result; ADR updates;
  `git diff --check`; security/test-quality/diff-review verdicts.
