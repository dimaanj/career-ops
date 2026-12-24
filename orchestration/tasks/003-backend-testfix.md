# Task 003-backend-testfix: close reset-test coverage P1 from re-review

## Role
Read `.opencode/agents/jobsearch-test-writer.md` and follow it. You are a test writer:
edit only the test file below (no production code).

## Required skills
- `.opencode/skills/test-driven-development/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/systematic-debugging/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Close the remaining P1 weak-test finding from `003-rereview`:

`_RESET_DELETE_ORDER` includes `Artifact` (`backend/app/test_reset.py:27`), but no reset
test asserts Artifact state after reset. Removing `Artifact` from `_RESET_DELETE_ORDER`
currently leaves the whole backend suite green (79 passed) while reset returns 200 and
leaves duplicate artifacts (e.g. artifacts=16, baseline=8; approval 1 shows 6 artifacts
instead of 3).

## Required fix (test-only)
File: `backend/tests/test_test_support.py`

1. In `test_reset_restores_seeded_state_and_clears_rate_limits`:
   - capture baseline `Artifact` count and ID range/max (and/or approval 1 artifact list)
     before mutation;
   - after reset assert Artifact count/IDs are restored to baseline (and approval 1
     artifacts match baseline IDs if useful);
   - keep all existing assertions intact.
2. In `test_reset_rolls_back_when_reseed_fails`:
   - extend the model tuple to include `Artifact`, `Vacancy`, `Source`, `Channel`,
     `Setting` (in addition to current `Action, Alert, Approval, Contact, Event, Run`) so
     rollback verifies all reset tables;
   - import missing models from `app.models`.
3. Mutation verification (do not leave production edits or temp files in repo):
   - verify that removing `Artifact` from `_RESET_DELETE_ORDER` makes the reset test fail
     (use an isolated temp copy/worktree or in-memory monkeypatch if possible; restore
     everything afterward and confirm `git status --short` unchanged);
   - report exact mutation evidence.

## Allowed files
- `backend/tests/test_test_support.py` — only this file.

## Forbidden
- Do NOT edit production code (`backend/app/**`), other tests, conftest, frontend, docs,
  `.specify`, `.opencode`, or orchestration files (except your report in chat).
- Do NOT weaken/remove existing assertions or auth/rate-limit/reset-token checks.
- Do NOT commit, push, open a PR, or dispatch workers.

## Verification
- Focused:
  `cd backend && UV_CACHE_DIR=../.uv-cache uv run --offline pytest tests/test_test_support.py -q`
  must be green.
- Full backend:
  `cd backend && UV_CACHE_DIR=../.uv-cache uv run --offline pytest -q`
  must be green.
- `git diff --check` clean.

## Evidence required
- Changed lines summary and which regression they catch.
- Focused/full pytest outputs.
- Mutation check result for omitting `Artifact` from reset order (test must fail under
  mutation, pass after restoring).
- Confirm only `backend/tests/test_test_support.py` changed by this task; no commit/push.
