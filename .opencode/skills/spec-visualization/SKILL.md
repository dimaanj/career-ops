---
name: spec-visualization
description: "Use when a spec, issue, or PR needs visual summaries: GitHub-safe tables, Mermaid waves and timelines, details tables, alerts, screenshots, and optional self-contained HTML reports."
---

# Spec Visualization

Use this skill for `ongoing/<spec>/spec.md`, `plan.md`, GitHub issues, PR bodies, and
spec reports. Show the result in a form that GitHub renders and a person can scan.

Use it with `.opencode/skills/spec-github-issue/SKILL.md`,
`.opencode/skills/pr-description/SKILL.md`, `docs/evidence/README.md`, and
`.opencode/skills/asd-ste100/SKILL.md` (STE-flavored prose).

## GitHub-safe visual rules

GitHub Issues, PR bodies, and Markdown files render GitHub Flavored Markdown. They do
not run JavaScript and they remove most custom HTML and CSS.

| Goal | Use in GitHub | Do not use |
|---|---|---|
| Key metrics | Markdown table: Metric, Value, Base, Status | Custom `stat-card` HTML, inline CSS |
| Before / after | Markdown table with a proof column | Free-form prose only |
| Timeline | Mermaid `flowchart LR` chain or `gantt` when dates are real | JavaScript charts |
| Wave map | Mermaid `flowchart LR` or `flowchart TD` | Images of text you can edit |
| Long tables | `<details><summary>...</summary>` with a Markdown table | Walls of rows on the first screen |
| Status badge | Status word in a table or `**Done**` | Custom CSS badges and emoji |
| Callout | GitHub alert: `> [!WARNING]` or `> [!IMPORTANT]` | `<div class="alert">` |
| Images | PNG/WebP in `docs/evidence/<spec-id>/` plus raw URL with SHA | Base64 images in issue text |
| Full HTML report | Link to `docs/evidence/<spec-id>/report.html` or a screenshot | Embedded HTML, `<style>`, `<script>`, Chart.js |

Use a compact visual block at the top of the issue or spec when it helps:

1. **Key numbers**: 3 to 5 rows. Each row has a metric, value, base, and status.
2. **Before → After**: the real gap and proof IDs.
3. **Waves and timeline**: Mermaid for multi-step specs or parallel waves. Use one
   `flowchart LR` for the wave order and one for the phase timeline when both help.
4. **Achieved and gaps**: a short table with statuses `Done`, `In progress`, `Planned`,
   `Blocked`, or `Failed`.
5. **Full details**: collapse long tables under `<details>`.
6. **Report links**: link to `report.json`, `report.md`, `report.html`, and screenshots.

Do not add every section to a small spec. Add a visual block only when it carries facts.
Do not use raw `<style>`, `<script>`, `<canvas>`, CSS classes, or Chart.js in a GitHub
issue, PR, or spec. Do not invent numbers, statuses, or diagrams.

## Status words

Use one spelling across tables, issues, specs, and the HTML report:

- `Done`
- `In progress`
- `Planned`
- `Blocked`
- `Failed`

Do not use emoji for status. Do not use colour as the only status signal.

## Mermaid rules

- Keep diagrams small: show the changed path and direct neighbours.
- Use `["quoted labels"]` for punctuation, slashes, dots, and parentheses.
- Name nodes with real files, components, phases, or issues.
- In specs and issues, mark planned components with `target` when they do not exist yet.
- In PRs, show only components present on the PR head.
- Check Mermaid syntax before you send the body.
- Use `gantt` only when real dates exist. Use a `flowchart LR` chain when order matters
  but dates do not.

Example wave map:

```mermaid
flowchart LR
  W0["Wave A: P0-003 · Done"] --> W1["Wave B: P0-004 · In progress"]
```

Example timeline:

```mermaid
flowchart LR
  T0["INTAKE · Done"] --> T1["IMPLEMENT · Planned"] --> T2["REVIEW · Planned"]
```

## Optional standalone HTML report

For a large spec or multi-wave delivery, keep one source JSON and two generated views:

```text
docs/evidence/<spec-id>/
├── report.json          # source data for the report
├── report.md            # GitHub-safe visual summary
├── report.src.html      # CodeMie page source with CSS placeholder
├── report.html          # self-contained HTML built from the source
└── screenshots...       # key-flow visual evidence when UI changed
```

Start from `orchestration/REPORT_TEMPLATE.json` and run:

```bash
python3 scripts/build_spec_report.py docs/evidence/<spec-id>/report.json
```

The script writes `report.md` and `report.src.html` beside the JSON. It uses only the
Python standard library. The Markdown fragment is ready for an issue, spec, or PR body.
It contains only GitHub-safe tables, Mermaid blocks, `<details>`, and links.

If the global `codemie-html-report` skill is available, build the HTML source with its
`scripts/build.mjs`:

```bash
node <codemie-html-report-skill>/scripts/build.mjs \
  docs/evidence/<spec-id>/report.src.html \
  --out docs/evidence/<spec-id>/report.html
```

The built HTML must be one self-contained file that opens offline. It must not fetch
fonts, scripts, styles, or images from the network. Use the CodeMie design system classes
from that skill. Do not copy its CSS into this repository. If the skill or build script
is unavailable, keep `report.md` and the screenshots. Do not publish `report.src.html`
with an unresolved CSS placeholder.

Link the HTML report from the issue and PR with a raw URL pinned to a commit SHA:

```markdown
[Full visual report](https://raw.githubusercontent.com/<owner>/<repo>/<sha>/docs/evidence/<spec-id>/report.html)
```

GitHub shows the HTML report as a download or a raw page. Do not paste its markup into
the issue. Put the main numbers and tables in the issue itself so a reader does not need
the HTML file.

## Report JSON contract

Use `orchestration/REPORT_TEMPLATE.json` as the starting shape.

- `spec_id`: spec folder name or issue key.
- `title`: short finding, not a generic dashboard name.
- `subtitle`: period, issue, and generation date.
- `alert`: optional callout with `level` and `text`.
- `metrics`: 3 to 5 items with `label`, `value`, `note`, and optional `status`.
- `before_after`: items with `area`, `before`, `after`, and `proof`.
- `waves`: ordered items with `name`, `items`, and `status`.
- `timeline`: ordered items with `phase`, `status`, and `detail`.
- `achieved`: items with `item`, `status`, and `evidence`.
- `details`: optional large table with `title`, `columns`, and `rows`.
- `links`: label and URL pairs for the spec, issue, PR, JSON, HTML, and screenshots.

Every value must come from the repository, spec, test results, or user instructions.
State the base for each number. Do not put secrets, tokens, personal data, `initData`, or
local `.env` values in `report.json`, `report.md`, or the HTML files.

## Prose and checks

- Write captions and section text in STE-flavored English. Run
  `.opencode/skills/asd-ste100/scripts/ste-lint.py` on the prose draft and remove hard
  findings.
- Keep table cells short. Put details in the collapsed table or the HTML report.
- Do not use marketing adjectives or emoji.
- Rebuild `report.md`, `report.src.html`, and `report.html` when the source JSON changes.
- Check the final issue and PR for: valid Mermaid, working links, current SHA, correct
  status words, and no personal data.
