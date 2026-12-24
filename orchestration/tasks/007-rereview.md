# Task 007-rereview: independent read-only re-review of P1-007 fixes

## Role
Read `.opencode/agents/jobsearch-reviewer.md` and follow it. You are READ-ONLY:
do not edit files, do not fix code, do not commit or push. Do not dispatch workers.

## Required skills
- `.opencode/skills/requesting-code-review/SKILL.md`
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/code-simplifier/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Fresh independent re-review of P1-007 after the implementer fixed the two P1 findings from
the previous review (`/tmp/007-review-report.md`, verdict `CHANGES_REQUESTED`). Verify
closure of both P1s, check fixes did not introduce regressions/security/test-quality/
architecture/ADR/scope issues, and confirm no remaining P0/P1 before approval.

## Previous P1 findings to verify closed
1. **P1-1 — title filter false positives:** bare `intern`/`sales` substring filters
   dropped International/Internal/Salesforce roles in `kz_jobs`, Workbench parser and
   `portals.kz.snippet.yml`. Implementer reports switching English negative filters to
   career-ops `word:` terms (`word:intern`, `word:interns`, `word:internship`,
   `word:sales`; kept `стажировка`, `1c`, `bitrix` substring) with fixture/regression tests.
2. **P1-2 — setup partial writes / missing parser source:** `scripts/setup-career-ops.sh`
   wrote files before validating target/portals/markers and could exit 0 with a missing
   parser source. Implementer reports fixed template/parser manifest (incl. `kz_http.py`),
   target path type validation, marker pairing/order, portals inline layout + staged
   portals content validation before any target write, failure-atomicity tests, ADR
   0010/0012/README sync.

## Context / current tree
Worktree `007-kz`, branch `007-career-ops-profile-kz`, base `main` (`4fe95f3`).
Changed/new files remain within allowed paths: `career-ops-kz/**`,
`scripts/setup-career-ops.sh`, `ongoing/P1-007-career-ops-profile-kz/**`, new
`docs/adr/0010–0013-007-*.md`; `orchestration/tasks/007-*.md` are orchestration artifacts.
No commit/push; T719–T720 user actions not done; no real CV/contacts/tokens.
Worker evidence reported: RED 20 failed/69 passed before fixes; GREEN
`backend/.venv/bin/python -m pytest career-ops-kz/tests -q` → 90 passed (also
`cd backend && uv run --offline python -m pytest ../career-ops-kz/tests -q` → 90 passed);
`./scripts/check.sh` green (backend 53, frontend typecheck/build, E2E 4); four mutations
caught (word-boundary off, snippet `word:` reverted, target pre-validation off, parser
manifest weakened); `validate-portals` 0 errors/0 warnings; `git diff --check` clean.
P2 follow-ups from previous review remain: installed-copy Telegram default path,
dedicated captcha branch assertion, conditional YAML tests skip, flat-container HTML
heuristic, base-url credential rejection/redaction (P2-1 robustness tests were added).

## Spec references
- `ongoing/P1-007-career-ops-profile-kz/spec.md` (FR-701..FR-715, SC-701..SC-706)
- `ongoing/P1-007-career-ops-profile-kz/plan.md`, `tasks.md`, `grill.md`
- `ongoing/P1-007-career-ops-profile-kz/contracts/jobs-json-v1.md`
- `.specify/memory/constitution.md`
- `docs/adr/README.md`, `docs/adr/TEMPLATE.md`, `docs/adr/0010–0013-007-*.md`

## Required checks
1. **P1-1 closure:** inspect `kz_jobs.py` filter matching semantics and
   `portals.kz.snippet.yml`; run/reason tests proving International/Internal/Salesforce
   kept and Intern/Internship/стажировка/Sales Manager/1c/Bitrix excluded; verify
   `word:` prefix parsing works for both kz_jobs and career-ops semantics (validate
   `portals.yml` with `node validate-portals.mjs --file <temp>` if checkout available);
   check missing `internship`/`interns` variants don't regress valid target titles.
2. **P1-2 closure:** inspect setup script pre-validation/atomicity; probe failure cases in
   temporary `/tmp` copies only (malformed/unpaired/misordered markers, inline
   `tracked_companies`, non-regular target paths, missing parser source, portals directory)
   and confirm target tree completely unchanged on failure; verify happy-path setup,
   idempotency, `--force`, marker merge/preserve, missing root; confirm no writes before
   validation and no source manifest omissions; ADR 0012/0010 wording matches code.
3. **Regression/security/privacy:** no new PII/secrets; no new deps; stdlib Python 3.9+
   compatibility; parser bounded fetch/captcha/no bypass/no credential leak; paths quoted;
   only allowed files changed; `docs/adr/README.md` and backend/frontend/etc untouched.
4. **Test quality:** new tests actually catch the P1 breaks (mutation check rationale/
   evidence); no network/mocks-only/tautologies; no weakened existing tests; temp cleanup.
5. **ADR/scope/git:** ADR files/links valid; `git diff --check` clean; no commit/push.

## Commands (read-only)
- `git status --short`, `git diff --stat`, `git diff --check`
- `PYTHONDONTWRITEBYTECODE=1 backend/.venv/bin/python -m pytest -p no:cacheprovider career-ops-kz/tests -q`
- `bash -n scripts/setup-career-ops.sh`
- Offline parser and setup temp-root checks only; no real `career-ops/` edits, no network
- Optional targeted mutations in `/tmp` copies only, leave no edits.

## Output
- Verdict: `APPROVE_WITH_FOLLOWUPS` or `CHANGES_REQUESTED`.
- Explicit closure status for P1-1 and P1-2 with evidence.
- P0/P1/P2 findings with `file:line`, expected behavior.
- Architecture/contract, security/privacy, test-quality (mutation), pr-diff-reviewer,
  ADR sections; `Declined to judge`; checks run/results.

Do not edit files, do not fix code, do not commit or push.
