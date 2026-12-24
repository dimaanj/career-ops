# Visual evidence

This folder stores screenshots that show key user flows for a spec. The PR and the
tracking issue embed the same files. A reviewer can see the result without running the
app.

## When evidence is required

- A spec changes a user-visible screen, layout, component, error state, or browser flow.
- A spec changes an API that a screen uses when the change affects what the user sees.
- A spec changes an operator UI or a generated report.

If the spec changes no user-visible UI, write this line in the PR and issue:
`Visual evidence: none — <reason>.`

## File storage and names

- Folder: `docs/evidence/<spec-id>/`, for example
  `docs/evidence/P0-003-sse-e2e-isolation/`.
- Names: `<flow>-<viewport>[-<state>].png`, for example
  `dashboard-mobile.png`, `approval-edit-mobile.png`,
  `sync-status-desktop.png`. Use lowercase ASCII names with hyphens.
- Viewports: `mobile` for the Mini App at 390×844 and `desktop` for operator screens.
- For a changed screen, keep a `before-` and an `after-` image when the base screen is
  available. For a new screen, keep only the `after` image.
- Keep 2 to 5 images per spec. Each image must be at most 1 MB. Use PNG or WebP.
- Delete images that no longer match the current UI or spec.

## Content rules

- Use seeded demo data or synthetic fixtures only.
- Do not show real names, emails, phone numbers, CV content, tokens, `initData`, or
  `.env` values. Hide or crop any personal data before you save the image.
- Show the state that proves the flow, for example the approval count after an SSE
  update or the error banner after a 401 response.
- Do not edit a screenshot to show behavior that the code does not have. Do not use a
  mockup as proof of implementation.

## How to capture

Capture from the running app during E2E or manual verification. Use a local Playwright
run or the Orca browser CLI:

```ts
// Run from frontend/ during a local Playwright verification.
import path from "node:path";

await page.screenshot({
  path: path.resolve(process.cwd(), "../docs/evidence/<spec-id>/dashboard-mobile.png"),
  fullPage: false,
});
```

Do not add screenshot-only tests to CI. Keep screenshot capture in a local evidence run
or in the handoff task that owns the E2E change.

## Optional visual report

For a large spec or multi-wave delivery, keep one JSON source and generated views in the
same spec folder. A status snapshot that needs more than a few screenshots also fits here:

```text
docs/evidence/<spec-id>/
├── report.json
├── report.md
├── report.src.html
├── report.html
└── <flow>-<viewport>.png
```

Copy `orchestration/REPORT_TEMPLATE.json`, edit the facts, then run:

```bash
python3 scripts/build_spec_report.py docs/evidence/<spec-id>/report.json
```

The script writes `report.md` and `report.src.html` beside the JSON. The Markdown file is
a GitHub-safe `Visual summary` block with a KPI table, Before → After, Mermaid waves and
timeline, an achieved/gaps table, a `<details>` table, and links. Paste it into an issue,
spec, or PR body where it helps. Follow `.opencode/skills/spec-visualization/SKILL.md`.

For a self-contained HTML page, build `report.src.html` with the global
`codemie-html-report` skill's `scripts/build.mjs`:

```bash
node <codemie-html-report-skill>/scripts/build.mjs \
  docs/evidence/<spec-id>/report.src.html \
  --out docs/evidence/<spec-id>/report.html
```

The HTML must open offline, make no network requests, and embed its fonts and styles.
Do not paste HTML, CSS, or Chart.js into a GitHub issue or PR. Link the built file with a
raw URL pinned to the commit SHA. Do not publish `report.src.html` before the build
replaces `/* __CODEMIE_CSS__ */`.

## How to embed in GitHub

Use a raw URL pinned to the commit SHA, not a moving branch name:

```markdown
## Visual evidence

| Flow | Viewport | Evidence | Proves |
|---|---|---|---|
| Dashboard live update | mobile 390×844 | [dashboard-mobile.png](https://raw.githubusercontent.com/<owner>/<repo>/<sha>/docs/evidence/<spec-id>/dashboard-mobile.png) | Pending approval count changes without reload |

<img src="https://raw.githubusercontent.com/<owner>/<repo>/<sha>/docs/evidence/<spec-id>/dashboard-mobile.png" width="360" alt="Dashboard live update on mobile">
```

- Use the PR head SHA for an open PR. Use the merge commit SHA for a merged PR and a
  closed issue.
- For a Draft spec issue with no screenshots yet, list the key flows to capture and write
  `No screenshots yet`.
- In the PR body, embed at least one image for each changed key flow. A link alone is not
  enough when the flow is the main result of the PR.
