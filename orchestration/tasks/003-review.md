# Task 003-review: independent read-only review of P0-003 backend GREEN

## Role
Read `.opencode/agents/jobsearch-reviewer.md` and follow it. You are READ-ONLY:
do not edit files, do not fix code, do not commit or push.

## Required skills (read before review)
- `.opencode/skills/requesting-code-review/SKILL.md`
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/code-simplifier/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Independently review the P0-003 backend GREEN implementation (task `003-backend-core`)
against the approved spec and plan, focusing on correctness, security, test quality,
architecture boundaries, cleanliness and ADR coverage.

## Spec references
- `ongoing/P0-003-sse-e2e-isolation/spec.md` (FR-301..FR-308, SC-301, SC-303)
- `ongoing/P0-003-sse-e2e-isolation/plan.md`
- `ongoing/P0-003-sse-e2e-isolation/tasks.md`
- `ongoing/P0-003-sse-e2e-isolation/grill.md`
- `.specify/memory/constitution.md`
- `docs/adr/README.md`, `docs/adr/TEMPLATE.md`

## Context / current tree
Dirty files in current worktree (this task includes both RED tests and GREEN code):
- Modified: `backend/app/config.py`, `backend/app/main.py`,
  `backend/app/routers/events.py`, `backend/app/schemas.py`,
  `backend/.env.example`, `backend/tests/conftest.py`,
  `ongoing/P0-003-sse-e2e-isolation/grill.md`, `spec.md`.
- New: `backend/app/routers/test_support.py`, `backend/tests/test_sse.py`,
  `backend/tests/test_test_support.py`,
  `docs/adr/0006-003-backend-core-sse-last-event-id-heartbeat.md`,
  `docs/adr/0007-003-backend-core-test-reset-endpoint.md`.
- Handoffs under `orchestration/tasks/003-*` are orchestration artifacts; ignore for code
  findings.

Worker evidence to verify independently:
- RED: `cd backend && uv run --offline pytest tests/test_sse.py tests/test_test_support.py -q`
  → 10 failed / 5 passed.
- GREEN: same focused command → 15 passed; full backend pytest → 68 passed.
- Mutation checks reported broken clamp, header precedence and empty-token guard.
- `git diff --check` clean.

## Review focus
1. **SSE correctness and leaks** (`backend/app/routers/events.py`):
   - `Last-Event-ID` header precedence over query `last_event_id`; invalid/non-numeric/
     negative values ignored; future ids clamped to current max; no old events replayed;
     `stream.connected` carries correct `last_event_id`.
   - time-based heartbeat and configurable poll interval; no busy-loop/negative/zero
     settings issues.
   - clean exit on disconnect / `asyncio.CancelledError`; SSE connection slot release
     through `RateLimitMiddleware`; no hanging streams/tests.
2. **Reset endpoint safety** (`backend/app/routers/test_support.py`, `main.py`,
   `schemas.py`):
   - route unreachable (404) when `e2e_test_mode=False` or `app_env="production"`, even
     with StaticFiles mounted; verify the `/api/v1/*` fallback does not shadow real API
     routes or break static mounts/404 semantics for unknown paths;
   - token checked with `hmac.compare_digest`; empty configured token rejects all; missing/
     empty/wrong header → 403; token never logged; no timing/leak issues;
   - reset deletes all tables FK-safely, clears `sqlite_sequence` when present, clears
     limiter, re-seeds in one transaction; failures roll back; concurrent SSE/DB safety;
   - thin router vs pure helper boundaries (no FastAPI imports in pure reset logic);
   - `ResetResponse(status: Literal["reset"])` used as `response_model`, no anonymous dict.
3. **Config/docs**:
   - `Settings` defaults match approved contract; `.env.example` safe defaults;
     `E2E_RESET_TOKEN` empty by default; no secrets.
   - `config.py` caching / test overrides unaffected.
4. **Tests quality** (`backend/tests/test_sse.py`, `test_test_support.py`, `conftest.py`):
   - no over-mocking/mock-only/tautological tests; real HTTP/uvicorn where needed;
     edge cases covered; each test names a real break; no weakened auth/rate-limit checks;
     no flakiness (fixed sleeps too tight? port binding? thread cleanup?).
   - `conftest.py` additions are helpers only and do not weaken existing fixtures.
5. **Architecture/cleanliness**:
   - typed code, no new deps/`any`/`# type: ignore`/TODO stubs/dead code/obvious comments;
     no cross-router private imports; no unnecessary abstraction.
   - `code-simplifier` opportunities (report only; do not edit).
6. **ADR**:
   - `docs/adr/0006...` and `0007...` match code and spec, no secrets/PII;
     `ADR:` links sit above affected symbols/functions/classes; check coverage of all
     non-trivial decisions (SSE replay/clamp/heartbeat, configurable intervals, test-only
     reset safety/404/fallback).
7. **Regression risks**:
   - existing 002 rate-limit behavior/auth/health/static mount unchanged;
   - note follow-ups for `003-frontend-e2e`: reset clears `alerts` while existing
     `frontend/e2e/miniapp.spec.ts` expects the telegram daily-limit alert after reset;
     reset request consumes default rate-limit bucket (120/min). Judge whether backend
     should handle alert re-evaluation or whether E2E fixtures/docs must account for it.

## Commands you may run (read-only)
- `git status --short`, `git diff`, `git diff --check`
- `cd backend && uv run --offline pytest -q`
- Focused tests: `tests/test_sse.py`, `tests/test_test_support.py`
- Targeted mutation experiments only if they do not leave edits (revert immediately); or
  reason from code and report recommended mutation checks.

## Output
Return findings ranked `P0` / `P1` / `P2` with `file:line`, evidence, expected behavior.
Include:
- Verdict: `APPROVE_WITH_FOLLOWUPS` or `CHANGES_REQUESTED`;
- Architecture/contract report;
- Security audit summary;
- Test-quality review report (mutation/edge-case check);
- `pr-diff-reviewer` scope/checklist report;
- ADR check;
- `Declined to judge` for anything you did not verify;
- Checks actually run with results.

Do not edit files, do not fix code, do not commit or push.
