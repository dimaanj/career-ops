# Task 003-frontend-e2e: isolated E2E and SSE live/polling tests

## Role
Read `.opencode/agents/jobsearch-e2e-playwright.md` and follow it.

## Required skills (read before work)
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/test-driven-development/SKILL.md`
- `.opencode/skills/stack-standards/SKILL.md`
- `.opencode/skills/docs-lookup/SKILL.md` (Playwright 1.66 / Vite / React 19 APIs)
- `.opencode/skills/systematic-debugging/SKILL.md`
- `.opencode/skills/code-simplifier/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Make Playwright E2E independent of order and add live SSE / polling fallback coverage
(FR-309..FR-311, SC-302, SC-304) on top of the already implemented backend reset/SSE work.

## Spec references
- `ongoing/P0-003-sse-e2e-isolation/spec.md`
- `ongoing/P0-003-sse-e2e-isolation/plan.md` (Task 003-frontend-e2e, Interfaces,
  Review Focus)
- `ongoing/P0-003-sse-e2e-isolation/tasks.md`
- `ongoing/P0-003-sse-e2e-isolation/grill.md`
- `.specify/memory/constitution.md`

## Context — backend already implemented in current worktree
- `Settings`: `app_env="development"`, `sse_poll_seconds=1.0`, `sse_heartbeat_seconds=15.0`,
  `e2e_test_mode=false`, `e2e_reset_token=""`.
- `POST /api/v1/test/reset` (header `X-E2E-Token`) returns 200 `{"status":"reset"}`; disabled/
  production → 404; wrong/empty token → 403. Reset clears all tables, limiter and re-seeds
  demo data (3 pending approvals, artifacts IDs 1-8, etc.).
- SSE stream supports `Last-Event-ID` header and `?last_event_id=` query, heartbeat,
  `stream.connected` with `last_event_id`.
- Reset clears persisted `alerts`, but `/api/v1/summary` derives the telegram daily-limit
  alert from seeded `Channel` rows, so existing `miniapp.spec.ts` alert assertion still
  works after reset. E2E should not rely on persisted alert ack/delivery state surviving.
- Existing `frontend/playwright.config.ts` hardcodes port 8001 and `data/e2e.db`;
  `frontend/e2e/miniapp.spec.ts` uses `test.describe.configure({ mode: 'serial' })` and
  imports `test` from `@playwright/test`; `frontend/src/hooks/useEventStream.ts` tracks
  `lastEventId` but does not send `Last-Event-ID` on reconnect.
- Existing API responses are unchanged, so `frontend/src/types.ts` should not need edits.

## Allowed files
- Modify: `frontend/playwright.config.ts`
- Create: `frontend/e2e/fixtures.ts`
- Modify: `frontend/e2e/miniapp.spec.ts`
- Create: `frontend/e2e/sse-live.spec.ts`
- Create: `frontend/e2e/polling-fallback.spec.ts`
- Modify: `frontend/src/hooks/useEventStream.ts`
- Allow: `docs/adr/**` for ADR notes/links if new non-trivial decisions are made; next free
  number is `0008` (0006/0007 used by backend task). Do not overwrite existing ADRs.

## Forbidden
- Do NOT edit `frontend/src/**` except `frontend/src/hooks/useEventStream.ts`.
- Do NOT edit backend code/tests, `specs/001-telegram-mini-app/contracts/api.md`,
  `README.md`, `ORCHESTRATION.md`, `.specify/**`, `.opencode/**`, `career-ops/`, CI
  workflow (owned by later tasks), secrets or `.env`.
- Do NOT add dependencies.
- Do NOT commit, push, or open a PR.

## Contract
- `frontend/playwright.config.ts` env:
  - `E2E_PORT` default `8001`;
  - `E2E_DB` default `./data/e2e.db` (resolve consistently relative to backend cwd);
  - `E2E_RESET_TOKEN` default `e2e-reset-token` (non-empty).
- webServer:
  - removes `data/e2e.db` (+ `-wal`/`-shm`) for selected DB before migrations;
  - env includes `DEV_MODE=true`, `APP_ENV=development`, `E2E_TEST_MODE=true`,
    `E2E_RESET_TOKEN=<token>`, `SEED_DEMO=true`, `DATABASE_URL=sqlite:///<db>`;
  - runs `uv run alembic upgrade head`, then uvicorn on `127.0.0.1:$E2E_PORT`;
  - `baseURL` uses `http://127.0.0.1:$E2E_PORT`;
  - keep `workers: 1`, `reuseExistingServer: false`.
- `frontend/e2e/fixtures.ts`: auto fixture / `test.beforeEach` calls
  `POST /api/v1/test/reset` with `X-E2E-Token` and asserts 200; exports `test`, `expect`.
- `miniapp.spec.ts`: import from `./fixtures`; remove `serial` and order dependence;
  existing scenarios pass from a clean reset state.
- `sse-live.spec.ts`: dashboard shows `Ждут апрува: 3`; approve via
  `request.post('/api/v1/approvals/1/decision', { data: { decision: 'approve',
  artifact_version: 1, idempotency_key: 'e2e-sse-1' } })`; expect `Ждут апрува: 2`
  within ≤5 s without reload.
- `polling-fallback.spec.ts`: abort SSE with `page.route('**/api/v1/events/stream', route =>
  route.abort())`; open dashboard; approve via API; expect `Ждут апрува: 2` within ≤15 s
  (polling). Stable on repeated runs.
- `useEventStream.ts`: on reconnect, when `lastEventId > 0`, send header
  `Last-Event-ID: String(lastEventId)`; preserve `stream.connected` handling and polling
  fallback.

## TDD / verification steps
- [ ] RED first: add new fixtures/tests (and reconnect-header case for `useEventStream` if
  practical) and run `cd frontend && npm run test:e2e`; record RED output/failure reason
  before implementing the missing behavior.
- [ ] Implement config/fixtures/tests/hook incrementally; run focused Playwright tests.
- [ ] `cd frontend && npm run typecheck && npm run build` exit 0.
- [ ] `cd frontend && npm run test:e2e` twice consecutively without flakes.
- [ ] Run a single test from the middle and/or reverse order to prove isolation.
- [ ] Verify existing alert assertion in dashboard still passes after reset.
- [ ] ADR note/links if new decisions (reset fixture, E2E env parameters, reconnect header).
- [ ] `git diff --check` clean; security-audit/test-quality-review/pr-diff-reviewer.

## Quality passes
- `test-quality-review`: real reset via HTTP (not mocked), edge cases for auth/rate-limit
  not weakened, no test-only production hacks, no over-mocking or flaky fixed waits.
- `security-audit`: test token only in E2E env/config, no secrets/PII, no auth weakening.
- `pr-diff-reviewer`: only allowed files, no new dependencies/secrets, clean diff.

## Evidence required
- Exact RED command/output and GREEN command/output.
- Changed files list with one-line reasons.
- Typecheck/build results; two consecutive E2E runs; isolated single-test run.
- ADR notes/links or `ADR: no new decisions`.
- Security/test-quality/diff-review verdicts and `git diff --check`.
- Remaining notes for `003-ci` (shard env contract).
