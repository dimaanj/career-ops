# Orchestration status

Last update: 2026-12-24

## Current work

- Spec: `P0-004-telegram-real-auth-tunnel` (issue #3) — implementation
- Stage: `DONE` — local verification green; PR next (user standing delivery instruction)
- Branch/worktree: `004-telegram-real-auth-tunnel` / `tg-auth` (base `main` `6ae7cbe`)
- Done: INTAKE, GRILL, SPEC, PLAN approved, BRANCH, T401 contracts synced, T402/T403 RED,
  T404–T409 backend GREEN (147 passed), T410–T412 scripts/docs/ADR 0019,
  T413 strict E2E GREEN (5 passed; full E2E 12 x2), T414 simplify, visual evidence
  (3 screenshots), T415 independent review, T416 diff review PASS; T418 manual device
  smoke pending user
- Active workers: none
- Next: commit, push branch, open PR with issue #3 link, merge after green gate
- Blocked: none

## Specs / issues / PRs

| Spec | Issue | Status | Branch | PR |
|---|---|---|---|---|
| P0-003-sse-e2e-isolation | #2 | Merged | `main` | #7 |
| P0-004-telegram-real-auth-tunnel | #3 | Verification | `004-telegram-real-auth-tunnel` | — |
| P1-005-integrations-outreach | #4 | Draft / planning | `005-integrations-outreach` | — |
| P1-006-production-quality | #5 | Draft / planning | `006-production-quality` | — |
| P1-007-career-ops-profile-kz | #6 | Merged | `main` | #1 |

## Active workers

- none

## Links

- Issues: https://github.com/dimaanj/career-ops/issues
- PRs: https://github.com/dimaanj/career-ops/pulls
- Flow rules: `ORCHESTRATION.md`, `orchestration/PARALLEL_SPECS.md`,
  `orchestration/PR_TEMPLATE.md`, `orchestration/ISSUE_TEMPLATE.md`
- Delivery skills: `.opencode/skills/pr-description/SKILL.md`,
  `.opencode/skills/spec-github-issue/SKILL.md`,
  `.opencode/skills/spec-visualization/SKILL.md`
- Visual evidence rules: `docs/evidence/README.md` (screenshots and optional reports)
- Report builder: `scripts/build_spec_report.py`, `orchestration/REPORT_TEMPLATE.json`
