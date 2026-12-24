# PR Template — spec delivery

Use this body when the user approves opening a PR for a spec branch. Keep it factual:
only checks that were run, only files that changed.

```markdown
## Summary
<what the spec delivers and why>

## Spec / Plan
- Spec: `ongoing/<spec>/spec.md`
- Plan/tasks: `ongoing/<spec>/plan.md`, `ongoing/<spec>/tasks.md`
- FR/SC covered: `<FR-...>`, `<SC-...>`

## Scope
- Branch: `<head>` → Base: `<main or parent branch>`
- Depends on: `<parent PR/spec or none>`
- Merge order: `<position or n/a>`
- Changed files:
  - `<path>` — `<one-line reason>`

## Contracts
- `backend/app/schemas.py` / `specs/.../contracts/api.md` / `frontend/src/types.ts`:
  `<changed or CONTRACTS: none — reason>`
- Typing/architecture checks: `<no new any/@ts-ignore/unsafe as; boundaries observed>`

## Tests and verification
- [ ] `cd backend && uv run pytest` — `<result>`
- [ ] `cd frontend && npm run typecheck && npm run build` — `<result>`
- [ ] `cd frontend && npm run test:e2e` — `<result>`
- [ ] `./scripts/check.sh` — `<result>`
- [ ] `git diff --check` — clean
- RED/GREEN evidence: `<summary or task links>`
- Security audit / test quality review / pr-diff-reviewer: `<verdicts>`

## ADR
- `<docs/adr/...>` or `ADR: no new decisions`
- Code links: `<symbol -> ADR link>`

## Risks and follow-ups
- P2 / known limits: `<...>`

## Review notes
- Independent review verdict: `<verdict>`
- Human acceptance: `<date/approval reference>`
```

## Rules

- PR base is `main` unless this is a stacked PR; stacked PRs always name the parent branch
  and must be rebased and re-verified after the parent merges.
- Do not include secrets, tokens, `initData`, personal data or local `.env` files.
- Do not open or delete a PR without explicit user approval. Merge the open PR without a
  separate approval once the merge gate is green (checks pass, P0/P1 closed, contracts
  synced).
- After merge, report the merge SHA, follow-up P2 list and any specs unblocked by it.
