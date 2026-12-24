# Task 004-planning: INTAKE → GRILL → PLAN for P0-004

## Role
Read `.opencode/agents/jobsearch-orchestrator.md` for the workflow rules and the planning
skills below. You are a planning worker only: no production code and no implementation.

## Required skills (read before work)
- `.opencode/skills/writing-plans/SKILL.md`
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/test-driven-development/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/stack-standards/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/docs-lookup/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Run **INTAKE → GRILL → PLAN only** for `ongoing/P0-004-telegram-real-auth-tunnel/`:
real Telegram bot, HTTPS tunnel, strict auth mode, security headers and strict E2E.
Update the planning artifacts under `ongoing/P0-004-telegram-real-auth-tunnel/**` so the
plan is ready for a human **Approve plan** gate. Do not implement.

## Required reading
- `ongoing/P0-004-telegram-real-auth-tunnel/grill.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/spec.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/plan.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/tasks.md`
- `.specify/memory/constitution.md`
- `docs/adr/README.md` (and `docs/adr/TEMPLATE.md`; existing ADRs 0001–0005)
- `ORCHESTRATION.md`
- `orchestration/PARALLEL_SPECS.md`
- Current repo structure for `backend/app/`, `frontend/`, `scripts/`, `.github/` (read-only)

## Context and constraints
- P0-004 is planned in parallel with P0-003 implementation (003 worktree is separate).
- 004 will be **stacked/sequential after 003**: implementation starts from 003's branch/PR
  or from updated `main` after 003 merges; record the dependency/base in the plan.
- Check and document overlaps with 003 owned/shared hotspots:
  `backend/app/config.py`, `backend/app/main.py`, `backend/.env.example`,
  `frontend/playwright.config.ts`, `frontend/e2e/**`, `docs/adr/`.
  Also note `backend/app/schemas.py`, `frontend/src/types.ts` if 004 changes API shapes.
- ADR numbering: reserve numbers after the 003 ADRs (003 starts at `0006`). Do not edit
  `docs/adr/**` in this planning task; state the reserved range and renumber-before-merge
  rule in the plan.
- Existing auth (`validate_init_data`, `DEV_MODE`), rate limiting, observability and UI
  error handling must be preserved; do not weaken auth/allowlist/approval/idempotency.
- No real tokens, real Telegram sessions or PII in repo, tests, docs or fixtures.
- Bot is a separate process; `TELEGRAM_BOT_ENABLED=false` by default; no external sends
  without approval (`EXECUTION_MODE=simulated` on MVP).
- Do not edit `specs/**`; if the API contract needs changes, document the proposed
  contract delta under `ongoing/P0-004-telegram-real-auth-tunnel/contracts/api.md` and in
  `plan.md`; syncing `specs/001-telegram-mini-app/contracts/api.md` and `frontend/src/types.ts`
  is a later CONTRACTS/implementation step.
- Decision on tunnel: `cloudflared` for local stand (grill Q1.2); production domain/Caddy
  belongs to P1-006.
- Open grill items that need user confirmation before implementation (bot name/URL,
  `TELEGRAM_NOTIFY_APPROVALS`, tunnel choice, initData TTL) must be listed explicitly with
  recommended defaults under **Approve plan / Open questions**; do not silently decide
  product secrets or live-bot setup.

## Allowed files (only these may be edited)
- `ongoing/P0-004-telegram-real-auth-tunnel/**` — update `grill.md`, `spec.md`, `plan.md`,
  `tasks.md`; optionally add `contracts/api.md` and planning notes inside this folder.

## Forbidden
- Do not edit `backend/**`, `frontend/**`, `scripts/**`, `.github/**`, `specs/**`,
  `docs/**`, `orchestration/**`, `.specify/**`, `.opencode/**`, `career-ops/**`,
  `README.md`, `ORCHESTRATION.md`, or secrets/`.env`.
- Do not write or modify production code, tests, migrations or dependencies.
- Do not commit, push, open a PR or dispatch other workers.
- Do not invent library APIs/config keys; verify with docs-lookup or report what needs
  checking.

## Required output in the artifacts
1. **grill.md** — finalized recommendations and decisions from the existing grill,
   grouped clearly: approved/recommended decisions, remaining ⚠️ items that need user
   confirmation at Approve plan, and explicit non-goals.
2. **spec.md** — tighten/complete user stories, FR-* / SC-* (keep traceability), edge
   cases, assumptions, privacy/security constraints for strict auth + bot + tunnel + E2E.
3. **plan.md** — per `writing-plans` + `architecture-guidelines` + TDD:
   - Goal, Architecture, Tech Stack, Global Constraints, Review Focus, Out of Scope;
   - contract-first changes (`backend/app/schemas.py`, `contracts/api.md`, `frontend/src/types.ts`
     or `CONTRACTS: none — <reason>`);
   - backend modules/layers/ports/adapters (bot behind a fakeable Telegram API port,
     separate process entrypoint; thin routers/services; no FastAPI imports in pure logic);
   - frontend vertical-slice/feature boundaries and E2E fixtures;
   - tasks with exact files, `FR/SC`, Interfaces (Consumes/Produces), TDD RED/GREEN
     commands, test names that catch concrete breaks, and docs-lookup items;
   - overlap/dependency matrix vs 003 and other specs (004 after 003);
   - ADR expectations and reserved number range;
   - worker split (implementer, test/E2E writer, reviewer, diff-reviewer) with disjoint
     files, so no two workers touch the same files;
   - verification loop: `cd backend && uv run pytest`, `cd frontend && npm run typecheck`,
     `npm run build`, `npm run test:e2e`, `./scripts/check.sh`, `git diff --check`.
4. **tasks.md** — ordered traceable tasks T4xx with phases and checkboxes, matching
   plan.md (including RED tests and final review/verify tasks). Remove vague tasks like
   "add validation"; name concrete tests/files.
5. Self-review: every FR/SC maps to a task or explicit out-of-scope; no TBD/vague steps;
   interfaces/env/contract fields consistent; every Review Focus risk has an owning test.

## Stop condition and report
When artifacts are updated, STOP at the human gate. Do not implement anything.
Return a concise plan summary for the user with:
- `[STATE: INTAKE]`, `[STATE: GRILL]`, `[STATE: SPEC]`, `[STATE: PLAN]` markers;
- goal, scope, out of scope;
- files/components affected, overlap with 003 and stack/dependency note;
- risks and security implications;
- contracts and architecture decisions;
- worker split with allowed files;
- acceptance checks and ADR expectations;
- open questions requiring confirmation;
- final line **`Approve plan` / `Revise plan`**.
