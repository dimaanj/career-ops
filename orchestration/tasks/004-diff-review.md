# Task 004-diff-review: fresh read-only final git diff gate (T416)

## Role
Read `.opencode/agents/jobsearch-reviewer.md` and follow it. You are READ-ONLY:
do not edit files, do not fix code, do not commit or push. Do not dispatch workers.

## Required skills
- `.opencode/skills/pr-diff-reviewer/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/asd-ste100/SKILL.md` (review delivery/PR readiness facts)

## Spec references
- `ongoing/P0-004-telegram-real-auth-tunnel/spec.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/plan.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/tasks.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/grill.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/contracts/api.md`
- `.specify/memory/constitution.md`
- `orchestration/PR_TEMPLATE.md`, `docs/evidence/README.md`

## Workspace / branch / PR
- Spec: `P0-004-telegram-real-auth-tunnel`, GitHub issue #3
- Worktree: `/Users/Dzmitry_Tamashevich/orca/workspaces/tg/tg-auth`
- Branch: `004-telegram-real-auth-tunnel` | Base: `main` (`6ae7cbe`)
- Changes are uncommitted in the worktree; inspect `git status --short`,
  `git diff main --stat`, `git diff main`, untracked files vs base.

## Context from T415 review
Independent review (`004-review`) returned `APPROVE_WITH_FOLLOWUPS`, P0=0, P1=0,
P2 follow-ups only:
- `backend/tests/test_bot_notifications.py` env hermeticity / shared fixtures pin app_env;
- missing explicit 404/429/SSE security-header automated assertions (code verified manually);
- unhandled 500 responses lack headers (documented limitation in ADR 0015);
- whitespace-padded `app_base_url` and non-numeric `ADMIN_CHAT_ID` validation;
- httpx logger duplicate setup/status_code formatter gap;
- ADR 0019 sed wording; stale planning/status/task counts (T402 checkbox, spec Draft,
  STATUS 147 vs fresh 237); realistic seeded literals in a handler test; coverage gaps.
Review checks: backend 237 passed, frontend typecheck/build ok, strict E2E 5 passed,
full E2E 12 passed, scripts syntax clean, git diff --check clean; visual evidence 3 PNGs
390x844 <1MB; T418 manual device smoke pending user.

## Required diff-review checks
1. **Scope**: changed/new paths against allowed P0-004 ownership only:
   - backend app files (config/auth/main/security_headers/bot/modules/telegram), `.env.example`,
     `specs/001-telegram-mini-app/contracts/api.md`, backend tests (new 9 files + mechanical
     `test_test_support.py` dev_mode=False change);
   - frontend `playwright.config.ts`, `frontend/e2e/initData.ts`, `strict-auth.spec.ts`,
     ADR 0018; no frontend/src or 003 fixtures/spec edits;
   - scripts `dev-tunnel.sh`, `telegram_smoke.sh` executable; `docs/TELEGRAM_SETUP.md`;
     ADRs 0014–0019; visual evidence `docs/evidence/P0-004-telegram-real-auth-tunnel/*`;
     planning/contracts/status/handoffs.
   - No changes to `.specify/**`, `.opencode/**`, `career-ops/**`, migrations, lockfiles/
     `pyproject.toml`/`package.json`, `.github/**`, `scripts/check.sh`, `docs/adr/README.md`,
     `schemas.py`/`types.ts` (CONTRACTS: none), secrets/`.env`, db/dist/test-results.
2. **Git hygiene**: `git status --short --untracked-files=all`, `git diff --check` clean,
   no conflict markers/trailing whitespace, scripts executable, no generated/ignored files
   staged, no secrets/PII in diff or evidence metadata, evidence files valid PNG <=1MB.
3. **Dependencies/config**: no new deps/lock changes; `.env.example` safe defaults/no real
   secrets; contracts/env sync consistent.
4. **Style/cleanliness**: typed code, no new `any`/`@ts-ignore`/`@ts-expect-error`/unsafe
   `as`, no TODO/FIXME/dead code/obvious comments/swallowed errors; ADR links resolve.
5. **Tests/evidence**: 9 new backend test files + strict E2E cover FR/SC; RED/GREEN
   evidence plausible; mutation evidence present; no weakened existing tests; visual
   evidence 2–5 files under correct folder names/viewport synthetic.
6. **Delivery readiness**: check PR body will have real before/after, Mermaid current,
   visual evidence raw URLs ready (head SHA not yet available until commit; report
   readiness), issue #3 link, ADR list, verification table; note any P2 follow-ups to carry.

## Commands (read-only)
- `git status --short --untracked-files=all`, `git diff --stat main`, `git diff --check main`
- `cd backend && backend/.venv/bin/python -m pytest -q` (or `.venv/bin/python`)
- `bash -n scripts/dev-tunnel.sh scripts/telegram_smoke.sh`
- Inspect evidence files metadata (`file`/`sips` or Python PNG header) and verify allowed
  names/count/size; do not run live network/Telegram.
- No edits; no commit/push.

## Output
- Verdict: `PASS` or `CHANGES_REQUIRED` (P0/P1 must block; P2 follow-ups listed).
- Scope/allowed-files report; dependency/config; style/cleanliness; tests/evidence;
  security/privacy; ADR/docs; git hygiene; delivery-readiness risks.
- Exact checks run/results and `Declined to judge`.
