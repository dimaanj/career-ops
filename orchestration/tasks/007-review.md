# Task 007-review: independent read-only review of P1-007 implementation

## Role
Read `.opencode/agents/jobsearch-reviewer.md` and follow it. You are READ-ONLY:
do not edit files, do not fix code, do not commit or push. Do not dispatch workers.

## Required skills (read before review)
- `.opencode/skills/requesting-code-review/SKILL.md`
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/code-simplifier/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Independently review the P1-007 implementation (T701–T718) on branch
`007-career-ops-profile-kz`, base `main` (`4fe95f3`), worktree `007-kz`. Focus on spec
compliance, privacy/security, parser correctness/safety, setup script safety/idempotency,
test quality (mutation/edge cases, no network/mocks-only/tautologies), architecture
boundaries, cleanliness, and ADR/code-link consistency.

## Spec references
- `ongoing/P1-007-career-ops-profile-kz/spec.md` (FR-701..FR-715, SC-701..SC-706)
- `ongoing/P1-007-career-ops-profile-kz/plan.md`
- `ongoing/P1-007-career-ops-profile-kz/tasks.md` (T719–T720 are user actions, out of scope)
- `ongoing/P1-007-career-ops-profile-kz/grill.md`
- `ongoing/P1-007-career-ops-profile-kz/contracts/jobs-json-v1.md`
- `.specify/memory/constitution.md`
- `ORCHESTRATION.md`, `orchestration/PARALLEL_SPECS.md`
- `docs/adr/README.md`, `docs/adr/TEMPLATE.md`, `docs/adr/0010–0013-007-*.md`

## Context / current tree
Implementation files (uncommitted in this worktree):
- `career-ops-kz/**` — `templates/{cv.md,profile.yml,_profile.md,portals.kz.snippet.yml}`,
  `local/kz/{kz_jobs.py,kz_http.py,hh-kz-jobs.py,astana-hub-jobs.py,workbench-kz-jobs.py,telegram-kz-feed.py}`,
  `tests/{test_kz_jobs.py,test_parsers.py,test_setup_script.py,test_templates.py}`,
  `tests/fixtures/*` (synthetic), `README.md`.
- `scripts/setup-career-ops.sh` (executable).
- `docs/adr/0010-007-career-ops-kz-templates-and-setup.md`,
  `0011-007-kz-local-parsers-jobs-json-v1.md`, `0012-007-career-ops-kz-setup-safety.md`,
  `0013-007-kz-canonical-url-dedup.md`.
- `ongoing/P1-007-career-ops-profile-kz/**` planning docs/contract and T701–T718 checkboxes.
- `orchestration/tasks/007-*.md` are orchestration artifacts; ignore for code findings.

Worker evidence to verify independently:
- RED: backend venv fallback `pytest` gave 64 failed before implementation (missing code/
  templates/setup); host python3 has no pytest module (documented fallback).
- GREEN: `backend/.venv/bin/python -m pytest career-ops-kz/tests -q` (or
  `cd backend && uv run --offline python -m pytest ../career-ops-kz/tests -q`) → 64 passed.
- `./scripts/check.sh` reported green (backend 53, frontend typecheck/build, E2E 4).
- Mutations reported caught: canonical URL filter, dedupe, setup marker guard, captcha
  guard.
- `validate-portals.mjs --file` reported 0 errors/0 warnings; `validate-profile` no
  structural problems; `doctor --cli opencode` on disposable root exit 0 (2 unrelated env
  warnings); real career-ops checkout untouched; `git diff --check` clean.
- T719–T720 were not done; no real CV/contacts/tokens read or copied.

## Review focus
1. **Privacy/PII/secrets**: templates/fixtures/tests/docs/ADRs contain no real CV, contacts,
   emails/phones, tokens or personal data; `career-ops/` not committed; parser errors/logs
   do not leak tokens/cookies/PII. Verify no hidden real data in fixtures/README.
2. **Setup script safety/idempotency** (`scripts/setup-career-ops.sh`):
   - `--career-ops-root PATH`, `--force`, missing root errors; paths quoted, no shell
     injection, no network/external arbitrary execution;
   - creates missing `cv.md`, `config/profile.yml`, `modes/_profile.md`, `portals.yml`;
     preserves existing user files without `--force`; `--force` overwrites deliberately;
   - marker block `# >>> career-ops-kz`/`# <<< career-ops-kz` inserted/replaced exactly
     once, user entries preserved, repeat runs byte-identical;
   - copies `local/kz/*.py` (including `kz_http.py`) and keeps executable bits sensible.
3. **Local parsers** (`career-ops-kz/local/kz/**`):
   - jobs-json-v1 stdout contract, required `title`/`url`, deterministic output, canonical
     URL dedup (utm/fragment/query/host handling), fields/extra fields preserved;
   - `--input` offline fixtures; bounded live fetch/timeout/max pages; no network in tests;
     captcha/login/HTTP/bad JSON/HTML errors → non-zero exit + stderr, no partial JSON;
     no `shell=True`, no arbitrary URL/file traversal, Python 3.9+ stdlib-only (no
     backend/FastAPI/SQLAlchemy/httpx imports);
   - hh area=40/host=hh.kz/per_page; Astana Hub `/ru/vacancy/`; Workbench remote filter
     default/`--all`; Telegram feed file precedence and channel/message_url preservation.
4. **Templates/config**:
   - profile.yml has Fullstack TS/React/Next/Node/NestJS primary, Java/Spring secondary,
     archetypes, RU/EN segments, compensation $4000 net / $5100 gross / $4530 Astana Hub,
     EAEU/relocation, placeholders/TODO only; YAML/profile structure valid;
   - cv.md fact-lock/TODO/RU-EN/no real contacts; portals snippet has 4 local parsers,
     `format: jobs-json-v1`, filters, Telegram disabled by default; setup produces valid
     `portals.yml`.
5. **Tests quality** (`career-ops-kz/tests/**`):
   - each important behavior has a test that names the break it catches; mutation check
     evidence/reasoning; edge cases (bad input, missing feed, duplicate URLs, existing
     files, missing root, remote filter, captcha); no network, no mock-only/tautologies,
     no weakened assertions; temp dirs cleaned; subprocess uses `sys.executable` and
     deterministic env.
   - Confirm host python3 compatibility claims and pytest fallback note in README/report.
6. **Architecture/cleanliness**:
   - pure logic in `kz_jobs.py` without I/O/network/framework imports; thin CLI adapters;
     thin setup script; no dead code/obvious comments/TODO stubs/unused imports; no new
     dependencies in lock/pyproject/package files; only allowed files changed.
7. **ADR/docs**:
   - ADR 0010–0013 follow template, match code/spec, include symbols links existing and
     `ADR:` comments above affected helpers/constants/scripts; no secrets; README covers
     fill/steps/checks/privacy/smoke/T719–T720/follow-ups.
8. **Scope/git hygiene**:
   - `git status --short`, `git diff --stat`, untracked files only allowed paths +
     orchestration handoffs; `docs/adr/README.md` unchanged; no `career-ops/`, dist,
     node_modules, .venv, caches, db, secrets committed/staged.

## Commands you may run (read-only)
- `git status --short`, `git diff`, `git diff --check`, `find career-ops-kz ...`
- `backend/.venv/bin/python -m pytest career-ops-kz/tests -q` (or
  `cd backend && uv run --offline python -m pytest ../career-ops-kz/tests -q`)
- Parser subprocess checks with `career-ops-kz/tests/fixtures/*` (offline only)
- Setup script tests on temporary directories under `/tmp` (never touch real `career-ops/`)
- `bash -n scripts/setup-career-ops.sh`
- Optional targeted mutation checks in a temporary copy only; leave no edits in worktree.

## Output
Return findings ranked `P0` / `P1` / `P2` with `file:line`, evidence, expected behavior.
Include:
- Verdict: `APPROVE_WITH_FOLLOWUPS` or `CHANGES_REQUESTED`;
- Architecture/contract report;
- Security/privacy audit summary;
- Test-quality review report (mutation/edge-case evidence, verdict);
- `pr-diff-reviewer` scope/checklist report;
- ADR check;
- `Declined to judge` list;
- Exact checks run with results.

Do not edit files, do not fix code, do not commit or push.
