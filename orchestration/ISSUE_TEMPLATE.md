# GitHub Issue Template — spec tracking

Use this body when you create or update the GitHub issue for a spec. Follow
`.opencode/skills/spec-github-issue/SKILL.md`. Keep the issue factual: write the current
repository state in `Before`, the target state in `After`, and the live state in
`Delivery`. Apply `.opencode/skills/asd-ste100/SKILL.md` in STE-flavored mode to the prose.

Labels: `spec` plus `priority:P0` or `priority:P1`.
Title: `P0-004: <short outcome>` or `P1-006: <short outcome>`.

```markdown
## Why now
<1–3 sentences: problem, ordering reason, main dependency>

## Outcome
- <what becomes true for the user or operator>
- <second result>
- <third result>

## Key numbers

<3–5 rows from the spec, plan, and current data. Omit when no useful metric exists.>

| Metric | Value | Base | Status |
|---|---|---|---|
| `<metric>` | `<value>` | `<basis>` | `<Done / In progress / Planned / Blocked / Failed>` |

## Before → After

| Area | Before (current repository) | After (target) | Proof |
|---|---|---|---|
| <behavior/contract/config/CI/tests> | <current behavior> | <target behavior> | <FR/SC, test, or command> |

## Architecture

<Target architecture after this spec. Use only components named in the spec/plan.
Mark planned components as target.>

```mermaid
flowchart LR
  A["<component>"] -->|"<contract or event>"| B["<component>"]
```

## Waves and timeline

<Optional. Add a Mermaid wave map or phase timeline for a multi-wave spec. Omit for a
single-step spec. Use real dates only for gantt.>

```mermaid
flowchart LR
  W0["Wave A: <spec> · Done"] --> W1["Wave B: <spec> · In progress"]
```

## Scope
- In scope: `<main artifacts and areas>`
- Out of scope: `<explicit limits and user-owned work>`

## Requirements

| Theme | Requirements | Outcome |
|---|---|---|
| `<theme>` | `<FR-...>` | `<one-line result>` |

- [ ] `<SC-...>`: `<acceptance check and evidence once true>`
- [ ] `<SC-...>`: `<acceptance check and evidence once true>`

## Achieved and gaps

<Use when the spec is in progress or merged.>

| Item | Status | Evidence |
|---|---|---|
| `<outcome>` | `<Done / In progress / Planned / Blocked / Failed>` | `<FR/SC, test, or link>` |

<details>
<summary>Full requirement or task table (optional)</summary>

| ID | Requirement | Status |
|---|---|---|
| `<FR-...>` | `<short outcome>` | `<status>` |

</details>

## Verification
```bash
cd backend && uv run pytest
cd frontend && npm run typecheck && npm run build && npm run test:e2e
./scripts/check.sh
git diff --check
```

<Add spec-specific commands when needed. Do not list unsupported commands.>

## Visual evidence

<List key flows for a user-visible spec. Before implementation write `No screenshots
yet` and name the flows to capture. After PR creation, add a table with screenshots
from `docs/evidence/<spec-id>/` or link the PR section. Use synthetic or seeded data
only. Pin raw URLs to the PR head SHA or the merge commit SHA. Write
`Visual evidence: none — <reason>.` when the spec changes no user-visible UI.>

| Flow | Viewport | Evidence | Proves |
|---|---|---|---|
| `<flow>` | `mobile 390×844` | [<file>.png](https://raw.githubusercontent.com/<owner>/<repo>/<sha>/docs/evidence/<spec-id>/<file>.png) | `<FR/SC or behavior>` |

<For a large spec, optionally link `docs/evidence/<spec-id>/report.md`, `report.json`,
and the self-contained `report.html`. Keep the key numbers and tables in the issue.
Do not paste custom HTML, CSS, or Chart.js into the issue.>

## Delivery

| Item | Value |
|---|---|
| Branch | `<branch>` |
| Worktree | `<current or worktree name>` |
| PR | `<#number or not created>` |
| Status | `<Draft / Planned / Implementing / Review / PR open / Merged>` |
| Issue closure | `Closes #<number>` in the PR body |

## Dependencies and user actions
- Depends on: `<spec/PR or none>`
- Shared hotspots: `<paths or none>`
- User actions: `<ongoing/user-actions/... links and what they unblock, or none>`

## Links
- Spec: `ongoing/<spec>/spec.md`
- Plan: `ongoing/<spec>/plan.md`
- Tasks: `ongoing/<spec>/tasks.md`
- Grill: `ongoing/<spec>/grill.md`
- Contracts/ADR: `<paths or none>`
- Status board: `orchestration/STATUS.md`
```

## Rules

- One spec has one issue. Search existing `spec` issues before you create a new one.
- Preserve the issue number, labels, and comments on updates. Update the body with
  `gh issue edit <number> --body-file <file>`.
- Write `After` from the spec and plan. Write `Before` from the current code. Do not
  copy old plan text without checking the repository.
- Mark a success-criteria checkbox only when the evidence is true in the current code or
  merged result. Write the evidence next to the box or in `Delivery`.
- Update the issue at plan approval, branch creation, PR creation, and merge. After merge,
  close the issue if GitHub did not close it, and record the merged PR and date.
- Add key-flow screenshots at PR creation and after UI changes. Follow
  `docs/evidence/README.md`. Keep the issue evidence in sync with the PR.
- Use `.opencode/skills/spec-visualization/SKILL.md` for visual blocks. Use only GitHub-safe
  Markdown, Mermaid, `<details>`, alerts, and links. Do not paste HTML cards, CSS, or
  Chart.js into the issue. Rebuild `report.md` after `report.json` changes.
- Keep prose in STE-flavored English. Run `.opencode/skills/asd-ste100/scripts/ste-lint.py`
  on the prose draft and remove hard findings.
- Do not include secrets, tokens, `initData`, personal data, or local `.env` content in
  text or screenshots.
- Link `ongoing/user-actions/` files instead of copying personal decisions or secrets.
