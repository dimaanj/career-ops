# Worker Handoff Template

Use this template for every Orca worker. Save the filled file under
`orchestration/tasks/<task-id>.md` and pass it with `--spec-file`.

```markdown
# Task <task-id>: <short title>

## Role
Read `.opencode/agents/<role>.md` and follow it.

## Required skills (read before work)
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/test-driven-development/SKILL.md`
- `.opencode/skills/stack-standards/SKILL.md`
- `.opencode/skills/docs-lookup/SKILL.md` (before using any library/API not already in this codebase)
- `.opencode/skills/systematic-debugging/SKILL.md` (for bug fixes / failing tests)
- `.opencode/skills/code-simplifier/SKILL.md` (refactor pass after tests are green)
- `.opencode/skills/security-audit/SKILL.md` (OWASP-style self-check/review)
- `.opencode/skills/test-quality-review/SKILL.md` (when tests change or are reviewed)
- `.opencode/skills/pr-diff-reviewer/SKILL.md` (final read-only diff checklist)
- `.opencode/skills/requesting-code-review/SKILL.md` (reviewer tasks)
- `.opencode/skills/verification-before-completion/SKILL.md`
- `.opencode/skills/writing-plans/SKILL.md` (when implementing a plan task)
- `.opencode/skills/asd-ste100/SKILL.md` (STE-flavored mode for README, ADR, review, and
  delivery text that a human reads)
- For this repo's stack rules, enforce `stack-standards` even if the task does not name it.
- The orchestrator applies `spec-github-issue` and `pr-description` after worker reports.
  Workers return the source facts; they do not edit GitHub issues or PRs.

## Goal
<one paragraph: what must be true after this task>

## Spec references
- `specs/001-telegram-mini-app/spec.md`: FR-xxx, SC-xxx
- `specs/001-telegram-mini-app/plan.md`
- `specs/001-telegram-mini-app/contracts/api.md`
- `ongoing/<feature>/spec.md`, `plan.md`, `tasks.md`, `grill.md` (when present)
- `.specify/memory/constitution.md`

## Context
<current state, relevant files, existing behavior, known constraints>

## Workspace / branch / PR
- Spec / feature: `<feature-id>`
- Worktree: `<worktree name or current>` (never edit another spec's worktree)
- Branch: `<feature-branch>` | Base: `<main or parent spec branch>`
- PR base / stack dependency: `<main or parent PR / none>`
- GitHub issue: `<#<number> or pending — orchestrator creates it>`
- Other specs' owned files to avoid: `<paths or none>`
- PR body template: `orchestration/PR_TEMPLATE.md` (prepared by orchestrator after approval;
  workers do not commit/push/open PRs)

## Allowed files
- `<path>` — <why>
- `<path>` — <why>
- `docs/adr/**` — create/update ADR notes and template/README if this task makes decisions.
- `docs/evidence/<spec-id>/**` — only for a worker that captures key-flow screenshots for
  a user-visible change; follow `docs/evidence/README.md`.

## Architecture and contracts (per architecture-guidelines)
- Contract-first: list contract files to change/confirm — `backend/app/schemas.py`,
  `specs/.../contracts/api.md`, `frontend/src/types.ts` — or write
  `CONTRACTS: none — <reason>`. New/changed endpoints need explicit Pydantic schemas and
  `response_model` (no anonymous `dict`).
- Backend boundaries: `<modules/services/ports/adapters/models-to-schemas mappers>`;
  routers thin, no private helper imports across routers, ORM models never returned
  directly, pure logic free of FastAPI/SQLAlchemy/SDK, integrations behind ports/fakes.
- Frontend slice: `<new/changed code under src/features/<feature>/ or legacy justification>`;
  public `index.ts`, no cross-feature imports, shared only by rule of three, thin
  components, API logic in hooks.
- Typing/errors/cleanliness: no new `any`/`@ts-ignore`/`@ts-expect-error`/unsafe `as`,
  typed registries instead of long type branches, typed errors mapped at boundary, no
  swallowed exceptions/obvious comments/TODO stubs/unused imports.

## TDD steps (mandatory for behavior changes)
- [ ] Task/FR: `<FR/SC>` — test `<path>::<test_name>` catches `<break>`.
- [ ] RED: run `<exact command>`; expected failure `<message>` (record it).
- [ ] GREEN: minimal implementation in `<path>`; run `<exact command>`.
- [ ] Full relevant suite: `<exact command>`.
- [ ] REFACTOR if needed; tests stay green.

If the change is config/docs-only and TDD does not apply, say why in the report.
For bug fixes include: reproduction, layer evidence, root cause `file:line`, failing
regression test first, one minimal fix, then green.

## Docs / API checks
- List libraries/APIs whose current usage must be verified via `docs-lookup` (Context7 or
  installed package docs/types) and report the library, version, and source checked.
- Do not invent signatures or config keys.

## Quality passes
- After GREEN: one `code-simplifier` pass (dead code/aliases, early returns, duplication,
  premature abstractions); no behavior change; tests stay green after each step.
- Self-check with `security-audit`: no secrets/PII, no weakened auth/allowlist/approval/
  idempotency/rate limit, test-only code gated, no injection/XSS/SSRF.
- If tests changed: `test-quality-review` (name break, mutation check, edge cases, no
  over-mocking/tautologies/weakened assertions).
- Before final report: `pr-diff-reviewer` — only allowed files, no new deps without
  permission, style/naming, tests+evidence, ADR/docs, git hygiene, no commit/push.

## ADR notes
- Read `docs/adr/README.md` and `docs/adr/TEMPLATE.md`.
- For each non-trivial decision, create/update
  `docs/adr/NNNN-<task-id>-<slug>.md`. Use the next free number and include the task ID.
- Add direct code links above affected classes, methods, functions, components, or key
  constants: `# ADR: docs/adr/NNNN-...md`, `// ADR: docs/adr/NNNN-...md`, or SQL
  `-- ADR: ...`.
- If the task makes no non-trivial decision, report `ADR: no new decisions`.

## Forbidden
- Do not edit files outside the allowed list.
- Do not edit `.specify/`, `.opencode/**`, `career-ops/`, secrets, or `.env`.
- Do not send real emails/messages or auto-submit applications.
- Do not commit, push, or open a PR.

## Required behavior
1. <step>
2. <step>

## Evidence required
- Exact commands run and their results:
  - `cd backend && uv run pytest`
  - `cd frontend && npm run typecheck && npm run build && npm run test:e2e`
  - `git diff --check`
- Architecture/contract note: contract files changed or `none`, modules/ports/slices
  touched, boundaries respected.
- For each behavior: `RED <test> — <command> — <failure>` and
  `GREEN — <command> — <passed count>`.
- Root cause with `file:line` for bugs.
- List of changed files with one-line reasons.
- Branch/worktree and base verified; no files outside this spec's ownership touched.
- Refactor pass summary and proof tests stayed green.
- `security-audit` areas checked; `test-quality-review` verdict + mutation check (when
  tests changed); `pr-diff-reviewer` verdict/checklist.
- Docs checked (library/version/source), if new APIs were used.
- ADR files created or updated, or `ADR: no new decisions`.
- Code decision links added with file and symbol locations.
- Exact checks with pass/fail counts and full-suite result.
- Delivery facts for the spec issue and PR:
  - before/after behavior per changed area (state the base behavior and the new behavior);
  - changed components and connections for the Mermaid architecture diagram, with real
    file and contract names;
  - changed files grouped by area with one-line reasons;
  - contracts changed or `none`, compatibility note, and ADR list;
  - review/security/test-quality/diff-review verdicts and P2 follow-ups;
  - visual evidence for user-visible flows: saved file paths under
    `docs/evidence/<spec-id>/`, viewport, flow name, and proof, or `none — no UI change`;
  - visual summary facts when the spec needs a report: key metrics, wave/phase order,
    achieved/gaps, large table rows, and links; use `orchestration/REPORT_TEMPLATE.json`
    and `scripts/build_spec_report.py`;
  - residual risks, rollback or migration notes.
- Remaining risks/blockers.
```
