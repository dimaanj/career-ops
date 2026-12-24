# Task 003-frontend-review: independent read-only review of P0-003 frontend/E2E

## Role
Read `.opencode/agents/jobsearch-reviewer.md` and follow it. Read-only: no edits, no
commits, no push.

## Required skills
- `.opencode/skills/requesting-code-review/SKILL.md`
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/code-simplifier/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Independently review `003-frontend-e2e` (FR-309..FR-311, SC-302, SC-304) and check it
integrates cleanly with the already-approved backend work.

## Spec references
- `ongoing/P0-003-sse-e2e-isolation/spec.md`
- `ongoing/P0-003-sse-e2e-isolation/plan.md` (Task 003-frontend-e2e, Interfaces, Review
  Focus)
- `ongoing/P0-003-sse-e2e-isolation/tasks.md`
- `ongoing/P0-003-sse-e2e-isolation/grill.md`
- `.specify/memory/constitution.md`

## Context — worker report (`003-frontend-e2e`)
Implemented:
- `frontend/playwright.config.ts`: reads `E2E_PORT` (default 8001), `E2E_DB`
  (default `./data/e2e.db`), `E2E_RESET_TOKEN` (default `e2e-reset-token`), webServer cwd
  `../backend` with `DEV_MODE=true`, `APP_ENV=development`, `E2E_TEST_MODE=true`,
  `E2E_RESET_TOKEN`, `SEED_DEMO=true`, `DATABASE_URL=sqlite:///<db>`, DB cleanup +
  alembic upgrade + uvicorn on port.
- `frontend/e2e/fixtures.ts`: auto fixture calls `POST /api/v1/test/reset` with
  `X-E2E-Token`, asserts 200.
- `frontend/e2e/miniapp.spec.ts`: imports fixtures, serial removed.
- `frontend/e2e/sse-live.spec.ts`: live SSE dashboard update + reconnect sends
  `Last-Event-ID`.
- `frontend/e2e/polling-fallback.spec.ts`: abort SSE and verify polling update.
- `frontend/src/hooks/useEventStream.ts`: sends `Last-Event-ID` on reconnect.
- ADRs `docs/adr/0008-003-frontend-e2e-isolated-e2e-env-and-reset-fixture.md` and
  `0009-003-frontend-e2e-sse-reconnect-last-event-id.md`.

Worker evidence:
- RED: 7 failed on reset 404 before config; then 1 failed reconnect header
  (`Expected 7, Received undefined`).
- GREEN: focused SSE 2 passed; full E2E 7 passed twice (24.7s / 22.9s); typecheck/build
  exit 0; single middle test passed; shuffled custom-env run 7 passed; shards 4 + 3
  passed; `./scripts/check.sh` 79 backend passed + All checks passed; `git diff --check`
  clean; security/test-quality/diff review PASS.

## Review focus
1. **E2E config correctness** (`frontend/playwright.config.ts`):
   - `E2E_PORT`/`E2E_DB`/`E2E_RESET_TOKEN` defaults and override behavior; relative DB path
     resolution with webServer cwd `../backend` vs Playwright cwd `frontend`;
   - shell quoting/injection safety of `db` in `rm -f` command (untrusted env?);
   - webServer env doesn't accidentally weaken auth for non-E2E runs; `reuseExistingServer`
     false; DB cleaned before migrations; port/shard contract matches `003-ci` plan;
   - `npm run test:e2e` builds frontend before Playwright; CI will use `npx playwright test
     --shard` separately (note any issue for CI).
2. **Fixture isolation** (`frontend/e2e/fixtures.ts`, `miniapp.spec.ts`):
   - reset really runs before each test (auto fixture), HTTP 200 asserted, token from env;
   - no order dependence/serial; existing scenarios preserved and pass from clean state;
   - no hidden shared state between tests (idempotency keys, DB, SSE connections);
   - verify the alert assertion still works after reset (derived summary alert).
3. **New tests** (`sse-live.spec.ts`, `polling-fallback.spec.ts`):
   - real behavior not mocks of tested logic; live SSE test waits for stream ready then
     observes UI update ≤5s without reload; polling test truly aborts SSE and updates ≤15s;
   - reconnect test proves `Last-Event-ID` header on second request (not just first), no
     flaky race/timeout, route handlers clean;
   - timeouts/margins acceptable; no test-only production hacks; edge cases/reset failure
     surfaced clearly.
4. **Hook change** (`frontend/src/hooks/useEventStream.ts`):
   - sends `Last-Event-ID` only on reconnect when `lastEventId > 0`; preserves
     `stream.connected` parsing, event dedupe, polling fallback, cleanup/abort behavior;
   - TypeScript strictness; no cross-feature imports; hook remains only changed frontend
     src file.
5. **Architecture/cleanliness**: allowed files only (`frontend/playwright.config.ts`,
   `frontend/e2e/**`, `frontend/src/hooks/useEventStream.ts`, `docs/adr/**`); no new deps,
   no edits to contracts/README/ORCHESTRATION/backend/CI; no dead code/obvious comments.
6. **ADR**: 0008/0009 accurate, no secrets/PII, `ADR:`/`// ADR:` links above symbols;
   decisions covered (E2E env/reset fixture, reconnect header).
7. **Regression**: backend suite and existing frontend tests still pass; check shard env
   notes for `003-ci`.

## Commands (read-only; may run tests)
- `git status --short`, `git diff`, `git diff --check`
- `cd backend && UV_CACHE_DIR=../.uv-cache uv run --offline pytest -q`
- `cd frontend && npm run typecheck && npm run build`
- `cd frontend && npm run test:e2e` (or targeted Playwright tests via `npx playwright test ...`)
- `./scripts/check.sh` if feasible (uses port 8001; ensure no other E2E run is active)

## Output
- Verdict: `APPROVE` / `APPROVE_WITH_FOLLOWUPS` / `CHANGES_REQUESTED`.
- P0/P1/P2 findings with `file:line`, evidence, expected behavior.
- Test-quality / security / pr-diff-reviewer / ADR / architecture summaries.
- `Declined to judge` + exact commands/results.

Do not edit files, do not commit or push.
