# Task 004-review: independent read-only review of P0-004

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
- `.opencode/skills/stack-standards/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Spec references
- `ongoing/P0-004-telegram-real-auth-tunnel/spec.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/plan.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/tasks.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/grill.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/contracts/api.md`
- `.specify/memory/constitution.md`
- `docs/adr/README.md`, `docs/adr/TEMPLATE.md`, ADRs 0014–0019
- `orchestration/PR_TEMPLATE.md`, `docs/evidence/README.md`

## Workspace / branch / PR
- Spec: `P0-004-telegram-real-auth-tunnel`, GitHub issue #3
- Worktree: `/Users/Dzmitry_Tamashevich/orca/workspaces/tg/tg-auth`
- Branch: `004-telegram-real-auth-tunnel` | Base: `main` (`6ae7cbe`, includes merged P0-003)
- Review the current working tree diff against `main` (`git diff main...HEAD` plus
  `git status --short` — changes are uncommitted in worktree; compare against `main`).

## Context / changed areas
- Backend: `backend/app/config.py`, `auth.py`, `main.py`, new `security_headers.py`,
  `bot.py`, `modules/__init__.py`, `modules/telegram/{__init__,port,handlers,client,status,polling,notifications}.py`,
  `backend/.env.example`, `specs/001-telegram-mini-app/contracts/api.md`.
- Backend tests: 9 new files from T402 (`test_auth_edges.py`, `test_runtime_config.py`,
  `test_security_headers.py`, `test_bot_handlers.py`, `test_telegram_client.py`,
  `test_bot_polling.py`, `test_bot_config.py`, `test_bot_notifications.py`,
  `test_dev_scripts.py`) plus mechanical 003 test update in
  `backend/tests/test_test_support.py` (production reset cases now `dev_mode=False`).
- Frontend/E2E: `frontend/playwright.config.ts`, new `frontend/e2e/initData.ts`,
  `strict-auth.spec.ts`; 003 dev specs/fixtures unchanged.
- Scripts/docs: `scripts/dev-tunnel.sh`, `scripts/telegram_smoke.sh`,
  `docs/TELEGRAM_SETUP.md`, ADR 0019.
- ADRs: `0014-004-strict-runtime-auth-guard.md`, `0015-004-security-headers.md`,
  `0016-004-telegram-bot-process-port.md`, `0017-004-bot-approval-notifications.md`,
  `0018-004-strict-e2e-signed-initdata.md`, `0019-004-local-tunnel-cloudflared.md`.
- Evidence: `docs/evidence/P0-004-telegram-real-auth-tunnel/*.png` (3 screenshots).
- Planning/status: `ongoing/P0-004-telegram-real-auth-tunnel/**`, `orchestration/STATUS.md`,
  `orchestration/tasks/004-*.md` (ignore handoffs for code findings).

Worker-reported evidence to verify independently:
- RED T402: 61 failed / 7 passed on 9 new test files; T403 strict RED 4 passed / 1 failed
  on missing CSP; T410/T411 scripts RED missing.
- GREEN backend: focused 004 tests 63 passed; full backend 147 passed (1 warning).
- GREEN strict E2E: `npm run typecheck && npm run build && npx playwright test
  --project=strict-auth` → 5 passed; full E2E twice 12 passed; middle test 1 passed;
  custom port/DB isolation 12 passed; shard listing 7 dev/shard1 + 5 strict/shard2;
  CI-like shard 2/2 passed 5 strict tests.
- Mutations: `buildInitData` HMAC key broke valid-auth; removing CSP broke header test.
- T414 simplify backend + e2e done; ADRs 0014–0019; `git diff --check` clean; T418 manual
  device smoke pending user (not run).

## Review focus
1. **Spec/constitution**: FR-401..FR-418, SC-401..SC-407 coverage; HITL/simulated mode;
   no real tokens/sessions/PII; auth/allowlist/approval/idempotency not weakened.
2. **Auth/runtime config**: strict `DEV_MODE=false`, production/unknown APP_ENV startup
   refusals, `validate_init_data` edge cases (future >60s, non-object user, bool/non-positive
   id, empty hash/BOT_TOKEN), no initData logging; `validate_bot_config` fail-fast/disabled.
3. **Security headers**: CSP exact values/no unsafe-eval/Swagger exempt/HSTS only HTTPS or
   trusted proxy/nosniff/referrer/robots/no X-Frame-Options DENY; outermost middleware
   order; headers on 200/401/403/429/404/static/SSE; preserves X-Request-ID; no weakening.
4. **Bot module**: pure logic separated from adapters (no FastAPI/SQLAlchemy/httpx in
   pure files), public API via `__init__.py`, port/adapter seam, sendMessage/getUpdates
   JSON/offset/allowed_updates, errors without token, private-chat/allowlist/empty
   allowlist fail closed, `/start`/`/app` web_app button HTTPS, `/status` PII-free,
   polling retry/cancel/error isolation, separate `python -m app.bot` process, disabled
   no factory, notifications flag default false/PII-free/no resend/old events/cursor.
5. **E2E/config**: dev 003 env/fixtures/specs preserved; strict project port/DB/env
   isolated; signed initData algorithm; route stub before goto; no waitForTimeout/CSS
   selectors; strict tests catch 200/401/403/CSP; shard/port/DB no conflict; no CI edits.
6. **Scripts/docs/evidence**: cloudflared Quick Tunnel script checks binary/health/URL/
   cleanup/no secrets; smoke script checks health/title/script/headers/HSTS/401 no jq;
   `docs/TELEGRAM_SETUP.md` no secrets/PII and honest T418 pending; visuals valid
   synthetic, <=1MB, 390x844, no real data; ADR 0019.
7. **Tests quality**: each new test names break; edge cases; mutation evidence; no
   network/real sends/over-mocking/tautologies/weakened existing checks; T403/T402 RED
   claims consistent; backend test update mechanical only.
8. **Architecture/ADR/scope/cleanliness**: contract sync (`specs/.../contracts/api.md`
   headers/env; `schemas.py`/`types.ts` unchanged `CONTRACTS: none`), typed code, no new
   deps/lock changes, no dead code/TODO stubs/obvious comments, ADR links exist above
   symbols, `docs/adr/README.md` untouched, only allowed files + evidence/planning/status,
   executable scripts, `git diff --check` clean.

## Commands (read-only)
- `git status --short`, `git diff --check`, `git diff main -- ...`
- Backend: `cd backend && backend/.venv/bin/python -m pytest -q` (or `.venv/bin/python -m pytest -q`; avoid full-access uv cache)
- Frontend: `cd frontend && npm run typecheck && npm run build`; `npx playwright test --project=strict-auth`; full `npm run test:e2e` if time permits (be aware dev server ports 8001/8002 free)
- Scripts: `bash -n scripts/dev-tunnel.sh scripts/telegram_smoke.sh`; script tests
- Mutation checks in `/tmp` copies only if needed; leave no edits.
- Do not run real external sends/network/Telegram/tunnel live.

## Output
- Verdict: `APPROVE_WITH_FOLLOWUPS` or `CHANGES_REQUESTED`.
- Findings ranked P0/P1/P2 with `file:line`, evidence, expected behavior.
- Architecture/contract report; security audit summary; test-quality report with mutation
  evidence/verdict; `pr-diff-reviewer` report; ADR/evidence check; `Declined to judge`;
  exact checks run with results.

Do not edit files, do not fix code, do not commit or push.
