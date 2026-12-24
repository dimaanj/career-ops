---
name: pr-description
description: "Use when writing or updating a spec delivery PR body: real before/after difference tables, current Mermaid architecture diagrams, factual evidence, and plain STE-flavored English."
---

# PR Description

Write a PR body that lets a reviewer see what changed, why it matters, and how to test it
without reading the full diff first. The body must show the difference between the base
branch and the PR head. It must use facts from the current diff and current check output.

Use this skill with `orchestration/PR_TEMPLATE.md`, `orchestration/PARALLEL_SPECS.md`, and
`.opencode/skills/asd-ste100/SKILL.md` (STE-flavored mode). The body language is English
unless the user asks for another language.

## Inputs to read first

1. `orchestration/PR_TEMPLATE.md` and the spec links in `ongoing/<spec>/spec.md`,
   `plan.md`, `tasks.md`, `grill.md`.
2. Delivery metadata: branch, base, dependencies, merge order, issue number, changed files,
   review verdicts, ADR files, and check output.
3. Git facts from the current head:
   - `git diff --stat <base>...<head>` and `git diff --name-status <base>...<head>`
   - `git diff <base>...<head> -- <path>` for each area that you describe
   - `git diff --check`
4. Current behavior from the code on the base branch and on the PR head. Do not copy
   "before" text from an old plan without checking the base code.
5. Fresh check results. Never claim a check that did not run. If a check did not run, write
   `not run` and the reason.
6. Worker reports and review reports for RED/GREEN evidence, P2 follow-ups, and verdicts.
7. Visual evidence from `docs/evidence/<spec-id>/` and `docs/evidence/README.md`. For a
   user-visible flow, use screenshots from the current PR head. If the spec changes no
   UI, record `Visual evidence: none — <reason>`.
8. Optional report data `docs/evidence/<spec-id>/report.json`, `report.md`, and
   `report.html`. Apply `.opencode/skills/spec-visualization/SKILL.md`. In GitHub, use
   only GitHub-safe Markdown, Mermaid, `<details>`, alerts, and links. Never paste custom
   HTML, CSS, or Chart.js into the PR body.

If any input is missing, ask for it or write `not available` with the reason. Do not invent
facts, file names, test counts, diagrams, or review verdicts.

## Required PR body structure

Start with `Closes #<issue-number>` on the first line. Then use these sections in this order.

### 1. Summary

Write 2 to 4 short sentences. State what the user or operator gets after this PR and why
the change is needed. Lead with the outcome. Do not repeat the changed-file list here.

### 2. Key numbers

Use a compact 3 to 5 row table when the PR has useful measured facts. Omit it when no
metric helps.

```markdown
| Metric | Value | Base | Status |
|---|---|---|---|
| Backend tests | 79 | `uv run pytest` | Done |
| E2E tests | 7 | `npm run test:e2e` | Done |
```

Use the status words `Done`, `In progress`, `Planned`, `Blocked`, and `Failed`. Use only
values from the current PR head. Do not invent a metric or a base.

### 3. What changed — before and after

Use a Markdown table. Write concrete behavior, not file names. Add one row for each area
that the PR changes: user-visible behavior, API/contract, data or migration, config/env,
runtime or CI, and tests. Include a proof column with FR/SC IDs, test names, or commands.

```markdown
| Area | Before (base) | After (this PR) | Proof |
|---|---|---|---|
| SSE reconnect | Reconnect started from the current max ID | Client sends `Last-Event-ID`; server sends missed events | FR-301, `test_sse_last_event_id` |
```

Rules for the table:

- Write "not present" when a capability is new. Do not write vague words such as "improved".
- Put exact limits, defaults, status codes, and env names in backticks.
- Keep one row for one change. Split mixed rows.
- If the PR does not change behavior in an area, do not add that row.

### 4. Architecture

Add one current Mermaid diagram of the affected components after this PR. The diagram shows
only components that exist on the PR head and only connections present in code.

- Use `flowchart LR` or `flowchart TD` for components and data flow.
- Use `sequenceDiagram` for one important changed interaction when order matters.
- Name nodes with the real file, service, component, or contract name.
- Mark external systems and test-only paths with a short label.
- Do not draw planned components that this PR does not implement.
- If this PR does not change architecture, write `Architecture: unchanged.` and show the
  touched path only when it helps the reader.

Example:

```mermaid
flowchart LR
  Hook["useEventStream hook"] -->|"Last-Event-ID"| Stream["GET /api/v1/events/stream"]
  Stream --> DB["Event table"]
  Hook -->|"polling fallback"| API["GET /api/v1/overview"]
```

Check the Mermaid syntax before you send the body. Use quoted labels for punctuation,
parentheses, colons, and slashes.

### 5. Spec / Plan

List the tracking issue, spec, plan, tasks, contract, and covered FR/SC IDs. Use repository
paths in backticks.

### 6. Scope

- Branch: `<head>` → Base: `<main or parent branch>`
- Depends on: `<parent PR/spec or none>`
- Merge order: `<position or n/a>`
- Changed files: group files in a table with area, files, and one-line reason. Put the
  full file list in a `<details>` block when the PR changes many files.
- Call out files outside the spec's ownership. If there are none, write `none`.

### 7. Contracts

State what changed in `backend/app/schemas.py`, `specs/.../contracts/api.md`, and
`frontend/src/types.ts`. If nothing changed, write `CONTRACTS: none — <reason>`.
State whether the API change is compatible or breaking. Record the typing and boundary
checks from `architecture-guidelines`.

### 8. Visual evidence

For every PR that changes a user-visible flow, add a table and embed screenshots from
`docs/evidence/<spec-id>/`:

```markdown
## Visual evidence

| Flow | Viewport | Evidence | Proves |
|---|---|---|---|
| Dashboard live update | mobile 390×844 | [dashboard-mobile.png](https://raw.githubusercontent.com/<owner>/<repo>/<sha>/docs/evidence/<spec-id>/dashboard-mobile.png) | Pending approval count changes without reload |

<img src="https://raw.githubusercontent.com/<owner>/<repo>/<sha>/docs/evidence/<spec-id>/dashboard-mobile.png" width="360" alt="Dashboard live update on mobile">
```

Rules:

- Use screenshots from the current PR head. Do not use old screenshots or mockups as
  proof.
- Save files under `docs/evidence/<spec-id>/` with lowercase ASCII names. Follow
  `docs/evidence/README.md`.
- Show synthetic or seeded data only. Do not show real names, contacts, tokens, or
  `initData`.
- Cover 2 to 5 key flows or states, including error or empty states when they matter.
- Pin raw URLs to the PR head SHA so a later branch update cannot change the image.
- If the PR changes no user-visible UI, write `Visual evidence: none — <reason>.`
- For a large spec or multi-wave change, optionally link the generated `report.md`
  summary, `report.json`, and the self-contained `report.html` under
  `docs/evidence/<spec-id>/`. Pin raw URLs to the PR head SHA. Keep the key numbers and
  tables in the PR body. Do not paste HTML, CSS, or Chart.js into the PR.

### 9. Verification

Use a table with only commands that ran on the current head:

```markdown
| Gate | Command | Result |
|---|---|---|
| Backend tests | `cd backend && uv run pytest` | `79 passed` |
| Frontend build | `cd frontend && npm run typecheck && npm run build` | `exit 0` |
```

Add RED/GREEN evidence for behavior changes: the failing test and failure before the fix,
then the passing result after the fix. Add the independent review, security audit,
test-quality review, and `pr-diff-reviewer` verdicts.

### 10. ADR

Use a table with ADR file, decision in one line, and code link location. If no ADR exists,
write `ADR: no new decisions`.

### 11. Risks and follow-ups

List P2 items, known limits, rollback notes, and migration notes. If there are none, write
`none`.

### 12. Review notes

State the independent review verdict and the human acceptance date or reference. Do not
write approval that did not happen.

## Update rules

- Refresh the PR body when the head changes materially: after conflict resolution, rebase,
  a new review round, or changed checks. Re-check the key numbers, before/after table, the
  diagram, the file list, the visual evidence, and the checks.
- When `report.json` changes, rebuild `report.md` and the HTML report with
  `scripts/build_spec_report.py` and the shared visual rules before you update the PR.
- Use `gh pr edit <number> --body-file <file>` to update the body. Do not create a second
  PR for the same spec.
- Keep the PR title factual and use the spec ID when it helps.
- Do not include secrets, tokens, `initData`, personal data, or local `.env` content in
  text or screenshots.

## Language and readability

Apply `.opencode/skills/asd-ste100/SKILL.md` in STE-flavored mode to all prose:

- Use active voice and short sentences. Keep each description under 25 words.
- Do not use semicolons.
- Use one term for one thing across the body. Do not rotate synonyms.
- Avoid empty quality claims that give no measurement.
- Keep hedges exact. Do not turn "may" into "does".
- Put steps or conditions in lists or tables.

Run `.opencode/skills/asd-ste100/scripts/ste-lint.py` on the prose draft. Remove hard
findings. Keep Mermaid blocks and code blocks out of the lint input.

## Output

Write the finished PR body to a temporary file and pass it to `gh pr create` or
`gh pr edit`. In the final chat reply, show the PR link and one short line about what
changed in the body. Do not paste the full body in chat when the PR exists.
