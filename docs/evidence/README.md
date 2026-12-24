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
