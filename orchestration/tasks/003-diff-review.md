# Task 003-diff-review: final read-only diff gate for P0-003

## Role
Read `.opencode/agents/jobsearch-reviewer.md` and follow it. You are a fresh read-only
reviewer. Do not edit files, commit, push, or dispatch workers.

## Required skills
- `.opencode/skills/requesting-code-review/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/code-simplifier/SKILL.md`

## Goal
Run the final DIFF_REVIEW gate for P0-003 after `003-simplify` and the P2 hardenings.
Verify scope, ADR links, tests, evidence, security, architecture, and git hygiene. Give a
`PASS` or `CHANGES_REQUIRED` verdict.

## Context
- Spec: `ongoing/P0-003-sse-e2e-isolation/spec.md`
- Plan/tasks: `ongoing/P0-003-sse-e2e-isolation/plan.md`, `tasks.md`, `grill.md`
- Contracts: `specs/001-telegram-mini-app/contracts/api.md`
- ADRs: `docs/adr/0006-003-backend-core-sse-last-event-id-heartbeat.md`,
  `docs/adr/0007-003-backend-core-test-reset-endpoint.md`,
  `docs/adr/0008-003-frontend-e2e-isolated-e2e-env-and-reset-fixture.md`,
  `docs/adr/0009-003-frontend-e2e-sse-reconnect-last-event-id.md`
- Prior reviews: backend `APPROVE`/`APPROVE_WITH_FOLLOWUPS` with P0/P1 closed; frontend
  review `APPROVE_WITH_FOLLOWUPS` with P0/P1 none; `003-simplify` completed and reported
  full checks green.
- `003-simplify` changed `_FrontendStaticMount` to use `starlette.routing.get_route_path`,
  simplified reset transaction ownership in `backend/app/test_reset.py`, removed
  redundant `float()` casts, added `E2E_PORT` numeric validation, `-journal` cleanup,
  reset response body assertion in the E2E fixture, and synced ADR 0006/0007/0008
  wording. Default token deduplication was deferred and documented in ADR 0008.
- Other modified/untracked files in the shared worktree belong to the workflow/docs update
  from the user: `.opencode/**`, `ORCHESTRATION.md`, `docs/HOW_TO_RUN_SPECS.md`,
  `orchestration/HANDOFF_TEMPLATE.md`, `orchestration/PARALLEL_SPECS.md`,
  `orchestration/PR_TEMPLATE.md`, `orchestration/ISSUE_TEMPLATE.md`,
  `orchestration/STATUS.md`, `orchestration/tasks/003-diff-review.md`, and
  `scripts/orchestrator-status.sh`. Do not include them in the P0-003 verdict. List them
  under `Declined to judge` as separate worktree work.

## Expected P0-003 files
- `.github/workflows/ci.yml`
- `README.md`
- `backend/.env.example`, `backend/README.md`
- `backend/app/config.py`, `backend/app/main.py`, `backend/app/routers/events.py`,
  `backend/app/schemas.py`
- `backend/app/routers/test_support.py`, `backend/app/test_reset.py` (new)
- `backend/tests/conftest.py`, `backend/tests/test_sse.py`,
  `backend/tests/test_test_support.py`
- `docs/adr/0006-003-*.md`..`docs/adr/0009-003-*.md`
- `frontend/playwright.config.ts`
- `frontend/src/hooks/useEventStream.ts`
- `frontend/e2e/fixtures.ts`, `frontend/e2e/miniapp.spec.ts`,
  `frontend/e2e/sse-live.spec.ts`, `frontend/e2e/polling-fallback.spec.ts`
- `ongoing/P0-003-sse-e2e-isolation/grill.md`, `spec.md`
- `specs/001-telegram-mini-app/contracts/api.md`
- `orchestration/tasks/003-*.md` (handoff history)

Flag any P0-003 file outside this list. Flag any file in this list that does not belong to
P0-003. Check `backend/app/test_reset.py` naming and pytest collection carefully. Check
that the reset transaction still rolls back on reseed failure and that the mutation check
still catches an early commit.

## Commands
Run at least:
```bash
git status --short
git diff --stat
git diff
git diff --check
UV_CACHE_DIR=../.uv-cache UV_OFFLINE=1 ./scripts/check.sh
```
Run a focused check or read-only probe only when you need to verify a specific claim.
Do not leave edits behind.

## Output
```text
Verdict: PASS | CHANGES_REQUIRED

Scope:
- P0-003 files: ok / findings
- Other worktree files (Declined to judge): list

P0 — blocker
- none or [file:line] Problem. Evidence. Expected.

P1 — must fix before merge
- none or [file:line] Problem. Evidence. Expected.

P2 — follow-up
- ...

ADR check:
- Files, links, wording: ok / findings

Security / test quality / architecture / cleanliness:
- Summaries with findings.

Checks run:
- exact commands and results

Declined to judge:
- one line per item
```

Do not commit, push, or edit files.
