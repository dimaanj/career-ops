# Task 003-docs: document P0-003 SSE, E2E env, reset API and CI shards

## Role
Read `.opencode/agents/jobsearch-implementer.md` and follow it (docs-focused task).

## Required skills
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/stack-standards/SKILL.md`
- `.opencode/skills/docs-lookup/SKILL.md` (verify APIs from code/ADRs before documenting)
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Synchronize project documentation/contracts with the implemented P0-003 backend, frontend
E2E and CI changes.

## Spec references
- `ongoing/P0-003-sse-e2e-isolation/spec.md`
- `ongoing/P0-003-sse-e2e-isolation/plan.md` (Task 003-docs, Interfaces)
- `ongoing/P0-003-sse-e2e-isolation/tasks.md` (T317)
- `ongoing/P0-003-sse-e2e-isolation/grill.md`
- `docs/adr/0006-...`, `0007-...`, `0008-...`, `0009-...`
- Current code: `backend/app/config.py`, `backend/app/routers/events.py`,
  `backend/app/routers/test_support.py`, `backend/app/test_reset.py`,
  `backend/app/schemas.py`, `frontend/playwright.config.ts`, `.github/workflows/ci.yml`

## Required updates
1. `specs/001-telegram-mini-app/contracts/api.md`:
   - Events stream: `Last-Event-ID` header + `?last_event_id=` query fallback, header
     precedence, clamp/invalid/huge ID behavior, `stream.connected` event with
     `data: {"last_event_id": <int>}`, configurable heartbeat/poll env, error/auth/429.
   - Test-only `POST /api/v1/test/reset`: only when `E2E_TEST_MODE=true` and
     `APP_ENV != production`; header `X-E2E-Token`; 200 `{"status": "reset"}` /
     `ResetResponse`; 403 missing/empty/wrong token; 404 disabled/production; test-only
     semantics (deletes all data, resets sequence/limiter, re-seeds demo).
   - Keep existing endpoints intact; no invented behavior.
2. `README.md` (and/or `backend/README.md` if already the env reference — check existing
   docs first to avoid duplication):
   - document new env vars: `APP_ENV=development`, `SSE_POLL_SECONDS=1.0`,
     `SSE_HEARTBEAT_SECONDS=15.0`, `E2E_TEST_MODE=false`, `E2E_RESET_TOKEN=`;
   - document Playwright E2E env `E2E_PORT=8001`, `E2E_DB=./data/e2e.db`,
     `E2E_RESET_TOKEN` (E2E-only default), reset-per-test isolation, new live SSE /
     polling fallback / reconnect tests, and CI shards 1/2 (ports 8101/8102,
     `e2e-1.db`/`e2e-2.db`).
3. `ORCHESTRATION.md`:
   - update E2E/verification section with the new env contract, reset fixture, SSE live /
     polling tests, CI test+e2e shards; mention TDD/verification commands as appropriate.
   - Keep existing structure concise; no duplication of full API contract.
4. Check `backend/.env.example` already documents new settings (should already be done by
   backend-core); only edit if documentation is missing/inaccurate.
5. Do not change behavior code/tests/configs except docs/comments if truly required.

## Allowed files
- `specs/001-telegram-mini-app/contracts/api.md`
- `README.md`
- `ORCHESTRATION.md`
- `backend/README.md` (if it is the existing env/API reference)
- `backend/.env.example` (only if docs mismatch)
- `docs/HOW_TO_RUN_SPECS.md` (only if needed for changed commands/env)

## Forbidden
- Do NOT edit backend/frontend source or tests (except docs-only comments not needed),
  `.github/workflows/ci.yml`, ADRs (already created), `.specify/**`, `.opencode/**`,
  `career-ops/`, secrets or `.env`.
- Do NOT add dependencies or code changes.
- Do NOT commit, push, open a PR, or dispatch workers.

## Verification
- Verify every documented endpoint/env/status matches code and ADR text.
- `git diff --check` clean; only allowed docs files changed by this task.
- Security/privacy: no real tokens/secrets/PII; examples use safe/default/test values.
- `pr-diff-reviewer` self-check and list changed files with one-line reasons.

## Evidence required
- Diff summary per file; contract/code consistency notes; `git diff --check`; confirm no
  code/test/CI changes; no commit/push.
