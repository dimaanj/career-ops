# Task 003-rereview2: final read-only review of P0-003 backend after test-fix

## Role
Read `.opencode/agents/jobsearch-reviewer.md` and follow it. Read-only: no edits, no
commits, no push.

## Required skills
- `.opencode/skills/requesting-code-review/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`

## Goal
Verify the final P1 closure from `003-rereview` (reset test Artifact coverage) and give a
final verdict for the P0-003 backend work before moving to frontend E2E.

## Context
Previous `003-rereview` verdict: CHANGES_REQUESTED with one P1:
- `_RESET_DELETE_ORDER` includes `Artifact`, but reset tests did not assert Artifact
  cleanup; removing Artifact left 79 tests green.
- Rollback test model tuple missed Artifact/Vacancy/Source/Channel/Setting.

Fix worker `003-backend-testfix` reported:
- `test_reset_restores_seeded_state_and_clears_rate_limits` now captures baseline
  Artifact count/IDs (8, IDs 1-8) and approval-1 artifact IDs (3), asserts restored after
  reset;
- `test_reset_rolls_back_when_reseed_fails` covers Action, Alert, Approval, Artifact,
  Channel, Contact, Event, Run, Setting, Source, Vacancy;
- mutation removing Artifact from `_RESET_DELETE_ORDER` fails the test as expected;
- focused 12 passed, full suite 79 passed, only `backend/tests/test_test_support.py` changed.

## Scope
Review the complete P0-003 backend dirty tree as it now stands, paying special attention to:
1. `backend/tests/test_test_support.py` Artifact assertions and rollback model tuple:
   - baseline assertions are meaningful (count + IDs + approval-1 artifacts);
   - rollback tuple includes all reset tables;
   - no weakened existing tests/auth/rate-limit/reset-token assertions;
   - mutation check for Artifact omission would now fail.
2. Confirm prior P1 #1 (`_FrontendStaticMount`, 405/307/404) and P1 #2 (19-digit
   Last-Event-ID bound) remain closed.
3. Scope/diff-check cleanliness: `git status --short`, `git diff --check`, only expected
   files, no production edits from testfix, no temp files/commits.

## Commands
- `git status --short`, `git diff`, `git diff --check`
- `cd backend && UV_CACHE_DIR=../.uv-cache uv run --offline pytest tests/test_test_support.py -q`
- `cd backend && UV_CACHE_DIR=../.uv-cache uv run --offline pytest -q`
- Read-only mutation probe if practical (leave no edits).

## Output
- Verdict: `APPROVE` or `APPROVE_WITH_FOLLOWUPS` or `CHANGES_REQUESTED`.
- P0/P1/P2 findings with `file:line` + evidence.
- Explicit closure of the Artifact-coverage P1 and confirmation previous P1s remain closed.
- Test-quality / security / pr-diff-reviewer / ADR check summaries.
- `Declined to judge` + exact commands/results.

Do not edit files, do not commit or push.
