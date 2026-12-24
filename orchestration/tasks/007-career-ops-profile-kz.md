# Task 007-career-ops-profile-kz: career-ops profile, setup and KZ local parsers

## Role
Read `.opencode/agents/jobsearch-implementer.md` and follow it.

## Required skills (read before work)
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/test-driven-development/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/stack-standards/SKILL.md`
- `.opencode/skills/docs-lookup/SKILL.md` (before relying on any library/API not already used here)
- `.opencode/skills/systematic-debugging/SKILL.md` (for unexpected failures/bugs)
- `.opencode/skills/code-simplifier/SKILL.md` (refactor pass after green)
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Implement Phase 1–3 and Verification from `ongoing/P1-007-career-ops-profile-kz/tasks.md`
(T701–T718) on branch `007-career-ops-profile-kz`, base `main` (`4fe95f3`), worktree
`007-kz` (`/Users/Dzmitry_Tamashevich/orca/workspaces/tg/007-kz`). Deliver:

- `career-ops-kz/templates/` — `cv.md`, `profile.yml`, `_profile.md`,
  `portals.kz.snippet.yml`;
- `scripts/setup-career-ops.sh` — idempotent setup with `--career-ops-root PATH` and
  `--force`, marker-managed `portals.yml` block;
- `career-ops-kz/local/kz/` — stdlib-only Python 3.9+ local parsers + shared pure helper
  (`kz_jobs.py`, `hh-kz-jobs.py`, `astana-hub-jobs.py`, `workbench-kz-jobs.py`,
  `telegram-kz-feed.py`);
- `career-ops-kz/tests/` with synthetic fixtures (no real PII/tokens/network) covering
  parsers, dedup/canonical URL, errors, setup idempotency/force/marker, templates;
- `career-ops-kz/README.md`;
- ADR notes `docs/adr/0010–0019-007-*.md` and `ADR:` links above affected symbols.

Do NOT implement T719–T720 (real local `career-ops/cv.md` and
`career-ops/config/profile.yml` with personal data; those are user actions). Do not read
or copy real CV/contacts into the repo or worker output.

## Spec references
- `ongoing/P1-007-career-ops-profile-kz/spec.md` (FR-701..FR-715, SC-701..SC-706)
- `ongoing/P1-007-career-ops-profile-kz/plan.md` (Architecture, Contracts, Files, Tasks,
  Review Focus, Verification)
- `ongoing/P1-007-career-ops-profile-kz/tasks.md` (T701–T718; T719–T720 user-only)
- `ongoing/P1-007-career-ops-profile-kz/grill.md` (approved decisions)
- `ongoing/P1-007-career-ops-profile-kz/contracts/jobs-json-v1.md`
- `.specify/memory/constitution.md`
- `ORCHESTRATION.md`, `orchestration/PARALLEL_SPECS.md`
- `docs/adr/README.md`, `docs/adr/TEMPLATE.md`, existing ADRs 0001–0005

## Context
- P1-007 is independent of P0-003/P0-004/P1-005. No backend/frontend/CI/docs-README edits.
- `career-ops/` is a local gitignored checkout (separate repo). Do not commit it, modify
  user files in it, or copy real personal data from it. Tests use temporary roots/fixtures.
- Existing ADRs are 0001–0005; 003 starts at 0006. **Reserve `0010–0019` for 007** and
  do not overwrite other numbers; renumber-before-merge if collision occurs later.
- `python3` on the host is 3.9 without pytest installed by default. Parsers must be
  Python 3.9-compatible stdlib-only scripts. For test commands, first try
  `python3 -m pytest career-ops-kz/tests`; if pytest is missing, bootstrap the repo
  backend venv and run the equivalent from the backend project (`cd backend && uv sync
  --extra dev`, then `backend/.venv/bin/python -m pytest ../career-ops-kz/tests` or
  `cd backend && uv run --offline python -m pytest ../career-ops-kz/tests`). Report the
  exact command/environment fallback; keep tests pytest-compatible.
- The 007 worktree is fresh and may lack `backend/.venv`, `frontend/node_modules`,
  `frontend/dist`, or `career-ops/`. Bootstrap dependencies needed for `./scripts/check.sh`
  without committing generated/ignored files (`node_modules`, `.venv`, `dist`, caches).
  If `./scripts/check.sh` cannot run due to missing local toolchain, report the exact
  blocker rather than claiming green; do not weaken the script.
- No new dependencies. No network in tests.

## Allowed files
- `career-ops-kz/**` — templates, local parsers, tests/fixtures, README.
- `scripts/setup-career-ops.sh` — setup script.
- `ongoing/P1-007-career-ops-profile-kz/**` — only if a small docs/task checkbox update is
  needed; do not rewrite the approved plan/spec/grill/contract silently.
- `docs/adr/0010-007-*.md` … `docs/adr/0019-007-*.md` — new ADR notes only; do NOT edit
  existing ADRs or `docs/adr/README.md`.

## Forbidden
- Do NOT edit `backend/**`, `frontend/**`, `.github/**`, `scripts/check.sh`, `README.md`,
  `ORCHESTRATION.md`, `docs/HOW_TO_RUN_SPECS.md`, `docs/adr/README.md`, `.specify/**`,
  `.opencode/**`, `career-ops/**`, secrets or `.env`.
- Do NOT add real CV, contacts, emails, phones, Telegram initData, tokens or personal data
  to code, fixtures, docs, ADRs, tests or logs. Do not copy the user's real CV.
- Do NOT implement Taylor.kz/Staffing.kz/Young&Junior, backend sync, two-way tracker sync,
  T719/T720, or real external sends/requests. No captcha bypass; parsers must fail cleanly
  on captcha/login/HTTP errors.
- Do NOT commit, push, open a PR, or dispatch other workers.

## Architecture and contracts (per architecture-guidelines)
- CONTRACTS: `ongoing/P1-007-career-ops-profile-kz/contracts/jobs-json-v1.md` is the
  contract for parser stdout, canonical URL, CLI flags, Telegram feed, setup CLI, templates.
  Keep implementation and tests consistent with it; report any necessary contract delta to
  the orchestrator instead of silently weakening it.
- Pure logic in `career-ops-kz/local/kz/kz_jobs.py`: canonical URL, normalize/filter/dedupe,
  jobs-json-v1 emit, HTML/JSON parsing helpers. It must not import backend modules or
  FastAPI/SQLAlchemy; stdlib only.
- CLI scripts are thin adapters: `--input` offline fixture or bounded HTTP fetch via
  `urllib.request` with timeout/max pages; valid JSON only on success to stdout; clear
  error to stderr + non-zero exit on failure. No tokens/cookies logged.
- Setup script: `set -euo pipefail`, quote all paths, validate root, no overwrite without
  `--force`, idempotent marker `# >>> career-ops-kz` / `# <<< career-ops-kz`, no network.
- Templates: only placeholders/TODO, no example identity that belongs to the user; YAML
  must parse (use stdlib-compatible test or PyYAML only if already available; do not add
  dependency for tests — a small structural/YAML check via existing tool or python is fine).
  `profile.yml` must pass career-ops `validate-profile.mjs` when available.

## TDD steps (mandatory)
- [ ] Write failing tests first under `career-ops-kz/tests/` for:
  - canonical URL/dedup/filter/jobs-json-v1 helper (`test_kz_jobs.py`);
  - all four parser CLIs via `subprocess` with `--input` fixtures, schema, dedup,
    captcha/error/missing feed/remote filter (`test_parsers.py`);
  - setup script on temp root: creation, idempotency, preserve without `--force`,
    `--force`, marker once, missing root (`test_setup_script.py`);
  - template requirements/privacy (`test_templates.py` or inside existing test module).
- [ ] RED command: `python3 -m pytest career-ops-kz/tests -q` (or documented venv
  fallback). Record exact failures proving missing files/behavior, not typos/test bugs.
- [ ] Implement incrementally; run focused tests after each behavior.
- [ ] GREEN: `python3 -m pytest career-ops-kz/tests` (or documented fallback) all pass.
- [ ] Full gate: `./scripts/check.sh` green; `git diff --check` clean.
- [ ] Refactor (`code-simplifier`): remove dead code/duplication, flatten nesting with
  early returns, no behavior change; tests stay green after each step.

## Quality passes
- `test-quality-review`: each test names the break it catches; mutation check rationale
  (e.g. remove dedup/canonicalization/marker guard and expect failure); edge cases
  (malformed JSON/HTML, missing file, duplicate URLs, existing user files, missing root,
  remote filter); no network/over-mocking/tautologies/weakened assertions.
- `security-audit`: no PII/secrets/tokens in repo or logs; parser URL/arg handling no shell
  injection (use argv lists, no `shell=True`), bounded fetch/timeout, no captcha bypass;
  setup paths quoted/no destructive overwrite without `--force`.
- `pr-diff-reviewer`: only allowed files changed, no new dependencies, no `career-ops/`
  or generated artifacts staged, ADR links valid, no commit/push/PR.

## ADR notes
- Create ADR files under `docs/adr/` using numbers in `0010–0019` and task id `007`, e.g.
  decisions for local-parser architecture/jobs-json-v1, canonical URL dedup, setup
  safety/idempotency/privacy. Follow `docs/adr/TEMPLATE.md`.
- Add direct `# ADR: docs/adr/...` links above affected functions/classes/constants in
  Python scripts and `# ADR:` in shell where relevant.
- Do not edit `docs/adr/README.md` or existing ADR files.

## Required behavior (summary)
1. Templates `cv.md`, `profile.yml`, `_profile.md`, `portals.kz.snippet.yml` per plan;
   compensation $4000 net, ~$5100 gross regular, ~$4530 gross Astana Hub; EAEU/relocation;
   Fullstack TS/React/Next/Node/NestJS primary + Java/Spring secondary; RU/EN segments;
   fact-lock/TODO; no real PII.
2. `scripts/setup-career-ops.sh` with `--career-ops-root PATH`, `--force`, marker block,
   copies `local/kz/*.py`, creates missing files only, idempotent, user files preserved.
3. Four parsers + shared helper: `--input` fixtures offline; canonical URL dedup; bounded
   live fetch; clear errors; `jobs-json-v1`; Telegram feed file contract; no backend imports.
4. Tests/fixtures synthetic, offline, pytest-compatible; README with setup/privacy/smoke.
5. ADR notes/links; `docs/adr/README.md` untouched.

## Evidence required
- Exact commands and results:
  - RED: `python3 -m pytest career-ops-kz/tests -q` (or documented fallback) with failure
    summary and which production gap each catches.
  - GREEN: same command with pass count.
  - `./scripts/check.sh` — exit 0/pass summary (include bootstrap commands if used).
  - `git diff --check` — clean.
- Changed files list with one-line reasons.
- Architecture/contract note: files/modules created, boundaries respected, contract delta
  or none.
- ADR files created and code link locations; confirm `docs/adr/README.md` unchanged.
- Refactor pass summary + proof tests stayed green.
- Self-checks: `security-audit`, `test-quality-review` verdict + mutation check,
  `pr-diff-reviewer` verdict/checklist.
- Root cause with `file:line` for any bug fixed.
- Risks/blockers/follow-ups; explicitly confirm T719–T720 were not done and no PII was
  copied/committed.
