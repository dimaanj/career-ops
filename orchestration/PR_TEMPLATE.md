# PR Template — spec delivery

Use this body when the user approves opening a PR for a spec branch. Follow
`.opencode/skills/pr-description/SKILL.md`. Keep the body factual. Include only checks
that ran on the PR head, only files in the diff, and only behavior on the PR head.
Apply `.opencode/skills/asd-ste100/SKILL.md` in STE-flavored mode to the prose.

```markdown
Closes #<issue-number>

## Summary
<2–4 short sentences: what the user or operator gets and why it matters>

## Key numbers

<Optional 3–5 rows of measured facts from the current PR head. Omit when no metric helps.>

| Metric | Value | Base | Status |
|---|---|---|---|
| `<metric>` | `<value>` | `<command or source>` | `<Done / In progress / Planned / Blocked / Failed>` |

## What changed — before and after

| Area | Before (base) | After (this PR) | Proof |
|---|---|---|---|
| <behavior/contract/config/CI/tests> | <current behavior on base> | <new behavior on head> | <FR/SC, test, or command> |

## Architecture

<One current Mermaid diagram of the affected path after this PR. Use only components
that exist on the head. Write "Architecture: unchanged." when relevant. For a multi-wave
or multi-phase delivery, add one short Mermaid `flowchart LR` wave map or timeline.>

```mermaid
flowchart LR
  A["<real component>"] -->|"<contract or event>"| B["<real component>"]
```

## Spec / Plan
- GitHub issue: `#<issue-number>`
- Spec: `ongoing/<spec>/spec.md`
- Plan/tasks: `ongoing/<spec>/plan.md`, `ongoing/<spec>/tasks.md`
- Grill/contract: `ongoing/<spec>/grill.md`, `<contract path or none>`
- FR/SC covered: `<FR-...>`, `<SC-...>`

## Scope
- Branch: `<head>` → Base: `<main or parent branch>`
- Depends on: `<parent PR/spec or none>`
- Merge order: `<position or n/a>`
- Changed files:

| Area | Files | Reason |
|---|---|---|
| `<area>` | `<path>` | `<one-line reason>` |

<details>
<summary>Full changed file list</summary>

- `<path>` — `<one-line reason>`

</details>

## Contracts
- `backend/app/schemas.py` / `specs/.../contracts/api.md` / `frontend/src/types.ts`:
  `<changed summary and compatibility or CONTRACTS: none — reason>`
- Typing/architecture checks: `<no new any/@ts-ignore/unsafe as; boundaries observed>`

## Visual evidence

<List 2–5 key flows for a user-visible change. Save screenshots under
`docs/evidence/<spec-id>/` and follow `docs/evidence/README.md`. For a layout change,
include before and after images. Embed at least one image for each changed key flow.
Use raw URLs pinned to the PR head SHA.>

| Flow | Viewport | Evidence | Proves |
|---|---|---|---|
| `<flow>` | `mobile 390×844` | [<file>.png](https://raw.githubusercontent.com/<owner>/<repo>/<sha>/docs/evidence/<spec-id>/<file>.png) | `<FR/SC or behavior>` |

<img src="https://raw.githubusercontent.com/<owner>/<repo>/<sha>/docs/evidence/<spec-id>/<file>.png" width="360" alt="<flow> on mobile">

<Write `Visual evidence: none — <reason>.` when the PR changes no user-visible UI. For a
large spec, optionally link `report.md`, `report.json`, and the self-contained
`report.html` under `docs/evidence/<spec-id>/`. Keep the key numbers and tables in the PR
body. Do not paste custom HTML, CSS, or Chart.js into the PR.>

## Verification

| Check | Command | Result |
|---|---|---|
| Backend tests | `cd backend && uv run pytest` | `<passed count or not run — reason>` |
| Frontend typecheck/build | `cd frontend && npm run typecheck && npm run build` | `<result>` |
| Playwright E2E | `cd frontend && npm run test:e2e` | `<result>` |
| Full gate | `./scripts/check.sh` | `<result>` |
| Diff check | `git diff --check` | `<clean or failure>` |

- RED/GREEN evidence: `<failing test before, passing result after>`
- Security audit: `<verdict or not run — reason>`
- Test quality review: `<verdict or not run — reason>`
- `pr-diff-reviewer`: `<verdict or not run — reason>`

## ADR

| ADR | Decision | Code link |
|---|---|---|
| `<docs/adr/NNNN-...md>` | `<one-line decision>` | `<file: symbol>` |

Write `ADR: no new decisions` when no ADR exists.

## Risks and follow-ups
- P2 / known limits: `<... or none>`
- Rollback / migration notes: `<... or none>`

## Review notes
- Independent review verdict: `<verdict>`
- Human acceptance: `<date/approval reference>`
```

## Rules

- Every spec PR links its GitHub issue with `Closes #<issue-number>` at the top.
- The before/after table shows real behavior from the base branch and the PR head. Do
  not use vague claims. Put exact limits, defaults, status codes, and env names in
  backticks.
- The Mermaid diagram matches the code on the PR head. Do not draw unimplemented
  components. Re-check the diagram after a material code change.
- Screenshots match the PR head and show synthetic or seeded data only. Do not show
  real contacts, CV data, tokens, or `initData`. Refresh images when the UI changes.
- Use `.opencode/skills/spec-visualization/SKILL.md` for key numbers, waves, timelines,
  and report links. GitHub-safe Markdown only: tables, Mermaid, `<details>`, alerts, and
  links. Do not paste HTML cards, CSS, or Chart.js into the PR body.
- Refresh the body after rebase, conflict resolution, a new review round, or changed
  checks. Use `gh pr edit <number> --body-file <file>`.
- Keep prose in STE-flavored English. Run `.opencode/skills/asd-ste100/scripts/ste-lint.py`
  on the prose draft and remove hard findings.
- PR base is `main` unless this is a stacked PR. Stacked PRs name the parent branch and
  re-run checks after the parent merges.
- Do not include secrets, tokens, `initData`, personal data, or local `.env` files.
- Do not open or delete a PR without explicit user approval. Merge the open PR without a
  separate approval once the merge gate is green: checks pass, P0/P1 closed, contracts
  synced, and the PR body matches the head.
- After merge, report the merge SHA, follow-up P2 list, and any specs unblocked by it.
