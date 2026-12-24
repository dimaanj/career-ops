# Worker Handoff Template

Use this template for every Orca worker. Save the filled file under
`orchestration/tasks/<task-id>.md` and pass it with `--spec-file`.

```markdown
# Task <task-id>: <short title>

## Role
Read `.opencode/agents/<role>.md` and follow it.

## Goal
<one paragraph: what must be true after this task>

## Spec references
- `specs/001-telegram-mini-app/spec.md`: FR-xxx, SC-xxx
- `specs/001-telegram-mini-app/plan.md`
- `specs/001-telegram-mini-app/contracts/api.md`
- `.specify/memory/constitution.md`

## Context
<current state, relevant files, existing behavior, known constraints>

## Allowed files
- `<path>` — <why>
- `<path>` — <why>
- `docs/adr/**` — create/update ADR notes and template/README if this task makes decisions.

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
- Do not edit `.specify/`, `.opencode/agents/`, `career-ops/`, secrets, or `.env`.
- Do not send real emails/messages or auto-submit applications.
- Do not commit, push, or open a PR.

## Required behavior
1. <step>
2. <step>

## Evidence required
- Exact commands run and their results:
  - `cd backend && uv run pytest`
  - `cd frontend && npm run typecheck && npm run test:e2e`
- List of changed files with one-line reasons.
- ADR files created or updated, or `ADR: no new decisions`.
- Code decision links added with file and symbol locations.
- Remaining risks/blockers.
```
