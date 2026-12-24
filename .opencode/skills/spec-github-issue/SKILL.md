---
name: spec-github-issue
description: "Use when creating or updating a GitHub issue from a spec: before/after gap, target Mermaid architecture, scope, requirements, acceptance checks, and delivery links."
---

# Spec GitHub Issue

Create or update one GitHub issue for each active spec. The issue must show the gap
between the current repository and the target outcome. It must also give the delivery
status and acceptance checks in a form that a human can scan quickly.

Use this skill with `orchestration/ISSUE_TEMPLATE.md`, `orchestration/PARALLEL_SPECS.md`,
and `.opencode/skills/asd-ste100/SKILL.md` (STE-flavored mode). The body language is
English unless the user asks for another language. Keep the existing issue title on
updates.

## Inputs to read first

1. `ongoing/<spec>/grill.md`, `spec.md`, `plan.md`, and `tasks.md`.
2. Current code and configuration that the spec will change. Read the real files and
   record what exists now.
3. `orchestration/STATUS.md`, current branches/worktrees, and existing PRs.
4. User actions under `ongoing/user-actions/` that block or unblock this spec.
5. Existing issue, if one exists: `gh issue view <number> --json number,title,body,labels,state`.
6. Current spec status: `Draft`, `Planned`, `Implementing`, `Review`, `PR open`, or
   `Merged`. Do not write `done` for work that is not on the PR head or merged.
7. Optional visual report data under `docs/evidence/<spec-id>/`: `report.json`,
   `report.md`, `report.html`, and screenshots. Use `.opencode/skills/spec-visualization/SKILL.md`.
   In GitHub, use only GitHub-safe Markdown, Mermaid, tables, `<details>`, alerts, and
   links. Never paste custom HTML, CSS, or Chart.js into the issue.

If a fact is not in the repository or GitHub, write `TBD` with the owner or ask the user.
Do not invent a target behavior, a diagram edge, or a status.

## Find or create the issue

1. List candidate issues before creating:
   `gh issue list --state all --label spec --limit 100 --json number,title,state`.
2. If an issue already links this spec path, update it. Do not create a duplicate.
3. Label a new issue with `spec` and `priority:P0` or `priority:P1`.
4. Use this title format: `P0-004: <short outcome>` or `P1-006: <short outcome>`.
5. Create with `gh issue create`, or update with `gh issue edit <number> --body-file <file>`.
   Do not overwrite comments. Move decisions into the body only when the spec files agree.

## Required issue body structure

### 1. Why now

Write 1 to 3 sentences about the problem and the ordering reason. State dependencies on
other specs or user actions.

### 2. Outcome

Use 3 to 5 bullets. Each bullet states what becomes true for the user or operator after
the spec is complete.

### 3. Key numbers

Use a compact 3 to 5 row table from the spec, plan, and current data:

```markdown
| Metric | Value | Base | Status |
|---|---|---|---|
| Functional requirements | 14 | FR-401..FR-414 | Planned |
```

Use the status words `Done`, `In progress`, `Planned`, `Blocked`, and `Failed`. Do not
invent a metric. If the spec has no useful metric, leave this section out.

### 4. Before → After

Use a Markdown table with the real gap. Include the proof column with FR/SC IDs, test
names, or commands.

```markdown
| Area | Before (current repository) | After (target) | Proof |
|---|---|---|---|
| E2E state | Tests share one database and depend on run order | Each test resets the database before it starts | FR-310, SC-302 |
```

Rules:

- Write the current state from the repository, not from the wish list.
- Put exact defaults, status codes, env names, and limits in backticks.
- Keep one row for one change. Split mixed rows.
- Do not write "improved" or "better" without a measurable difference.

### 5. Architecture, waves, and timeline

Add one Mermaid diagram of the target architecture after this spec. Show only components
named in the spec and plan. When the spec runs in waves or has several ordered phases, add
one short Mermaid `flowchart LR` for the wave order or state timeline. Do not use `gantt`
without real dates.

- Use `flowchart LR` or `flowchart TD` for components and data flow.
- Use `sequenceDiagram` for one key acceptance scenario when the order matters.
- Label external services, test-only paths, and local-only data.
- Mark planned components in the label or caption with `target`. Do not draw a planned
  component as if it already exists.
- Keep the diagram small. Show the changed path and its direct neighbours.

Example:

```mermaid
flowchart LR
  Test["Playwright test"] -->|"POST /api/v1/test/reset"| Reset["test_support router"]
  Reset --> DB["SQLite test database"]
  Test --> UI["Mini App"]
  UI -->|"SSE or polling"| API["FastAPI API"]
```

### 6. Scope

Use two short lists: `In scope` and `Out of scope`. Put the main artifacts, files, or
areas in the scope list. State the user actions that remain outside the agent's work.

### 7. Requirements

Use a compact table that groups FR IDs by theme. Do not paste every FR sentence from
`spec.md`. Keep the exact FR IDs and one-line outcomes.

```markdown
| Theme | Requirements | Outcome |
|---|---|---|
| SSE contract | FR-301..FR-305 | Reconnect, heartbeat, and disconnect work |
```

Then list the success criteria as checkboxes:

```markdown
- [ ] SC-301: Backend SSE tests pass and fail when delivery breaks.
- [ ] SC-302: E2E tests pass in any order.
```

Mark a box only when the check is true on the current implementation or merged code.
Record the evidence next to it or in the Delivery section.

When the spec is in progress or merged, add a compact `Achieved and gaps` table:

```markdown
| Item | Status | Evidence |
|---|---|---|
| Strict E2E 200/401/403 | In progress | SC-401 |
```

For a long requirement or task list, put the full table under
`<details><summary>...</summary>`. GitHub alert callouts such as `> [!WARNING]` fit a
blocker or user action. Do not use custom CSS, HTML cards, emoji, or JavaScript.

### 8. Verification

List the exact commands that prove the spec, for example:

```bash
cd backend && uv run pytest
cd frontend && npm run typecheck && npm run build && npm run test:e2e
./scripts/check.sh
git diff --check
```

Add command-specific checks for the spec when needed, such as shard runs or parser tests.
Do not add a command that the repository does not support.

### 9. Visual evidence

For a spec with a user-visible flow, show the key flow screenshots here or link the PR
section that contains them.

- Before implementation: list the key flows to capture and write `No screenshots yet`.
  Do not use mockups as proof of implementation.
- After implementation or PR creation: add a table with the flow, viewport, image link,
  and proof. Embed at least one image when the flow is the main result.
- Save files under `docs/evidence/<spec-id>/` and follow `docs/evidence/README.md`. Use
  synthetic or seeded data only. Do not show real contacts, CV data, tokens, or
  `initData`.
- Pin raw URLs to the PR head SHA or the merge commit SHA.
- If the spec changes no user-visible UI, write `Visual evidence: none — <reason>.`
- For a large spec or multi-wave status, link the generated `report.md` content and the
  optional `report.json` and `report.html` from `docs/evidence/<spec-id>/`. Pin raw URLs
  to the PR head SHA or merge commit SHA. The issue must still contain the key numbers
  and tables. Do not require the reader to open HTML for the main facts.

```markdown
| Flow | Viewport | Evidence | Proves |
|---|---|---|---|
| `<flow>` | `mobile 390×844` | [<file>.png](https://raw.githubusercontent.com/<owner>/<repo>/<sha>/docs/evidence/<spec-id>/<file>.png) | `<FR/SC or behavior>` |
```

### 10. Delivery

Use a table with the live delivery state:

```markdown
| Item | Value |
|---|---|
| Branch | `003-sse-e2e-isolation` |
| Worktree | current or worktree name |
| PR | `#<number>` or `not created` |
| Status | `Implementing` (see `orchestration/STATUS.md`) |
| Issue closure | Automatic through `Closes #<number>` in the PR |
```

Update this table at plan approval, branch creation, PR creation, and merge. Do not write a
PR number before the PR exists.

### 11. Dependencies and user actions

List dependent specs, shared hotspots, and user actions. Link the files under
`ongoing/user-actions/` when they exist. State what each action unblocks.

### 12. Links

List the spec, plan, tasks, grill, contracts, ADRs, and status board with repository paths.

## Update rules

- Update the issue after a spec change, plan approval, branch or PR creation, and PR merge.
- Refresh the key numbers, before/after table, diagrams, timeline, achieved/gaps table,
  and visual evidence from the current repository state. A merged spec must not show a
  planned component as missing.
- Add or update key-flow screenshots at PR creation and after UI changes. Check that the
  images match the current head and contain no personal data.
- If `report.json` changes, rebuild `report.md` and the HTML report with
  `scripts/build_spec_report.py` and shared visual rules before you update the issue.
- Use the current issue number. Preserve labels and comments.
- After merge, close the issue if `Closes #<number>` did not close it. Add the merged PR
  link and merged date in the Delivery table.
- Do not include secrets, tokens, `initData`, personal data, or local `.env` content in
  text or screenshots.

## Language and readability

Apply `.opencode/skills/asd-ste100/SKILL.md` in STE-flavored mode to all prose:

- Use active voice and short sentences. Keep each description under 25 words.
- Do not use semicolons.
- Use one term for one thing across the issue. Do not rotate synonyms.
- Do not use marketing adjectives.
- Keep hedges exact.
- Put sequences and conditions in lists or tables.

Run `.opencode/skills/asd-ste100/scripts/ste-lint.py` on the prose draft. Remove hard
findings. Keep Mermaid blocks and code blocks out of the lint input.

## Output

Write the body to a temporary file and pass it to `gh issue create` or `gh issue edit`.
In the final chat reply, show the issue links and the changed status. Do not paste the full
body in chat when the issue exists.
