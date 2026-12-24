# Task 004-e2e-strict: strict-auth Playwright infra + RED tests (T403)

## Role
Read `.opencode/agents/jobsearch-e2e-playwright.md` and follow it.

## Required skills
- `.opencode/skills/test-driven-development/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/stack-standards/SKILL.md`
- `.opencode/skills/docs-lookup/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Spec references
- `ongoing/P0-004-telegram-real-auth-tunnel/spec.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/plan.md` (Interfaces, Review Focus, T403/T413)
- `ongoing/P0-004-telegram-real-auth-tunnel/tasks.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/grill.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/contracts/api.md`
- `.specify/memory/constitution.md`
- `docs/adr/README.md`, `docs/adr/TEMPLATE.md`, existing ADR 0008/0009 from P0-003
- `docs/evidence/README.md` (for later T413 screenshots if capturing now)

## Workspace / branch / PR
- Spec: `P0-004-telegram-real-auth-tunnel`, GitHub issue #3
- Worktree: `/Users/Dzmitry_Tamashevich/orca/workspaces/tg/tg-auth`
- Branch: `004-telegram-real-auth-tunnel` | Base: `main` (`6ae7cbe`, includes merged P0-003)
- PR base: `main`; no stack dependency remaining (003 merged)
- Do not edit other specs' files; do not commit/push/open PR.

## Goal
Implement the Playwright strict-auth project infra and RED tests for P0-004 T403:
preserve the 003 `dev` project/env/fixtures/tests, add a `strict-auth` project with its
own server/DB/port, generate synthetic signed Telegram `initData` in Node, and add strict
E2E coverage (200 valid, 401 missing/tampered, 403 foreign ID, security headers/CSP).
Green completion of T413 happens later after backend T405 is implemented; in this task
you record RED and may finalize ADR 0018.

## Allowed files
- Modify: `frontend/playwright.config.ts`
- Create: `frontend/e2e/initData.ts`
- Create: `frontend/e2e/strict-auth.spec.ts`
- Create/finalize: `docs/adr/0018-004-strict-e2e-signed-initdata.md`
- Optional (only if you capture screenshots during this run): `docs/evidence/P0-004-telegram-real-auth-tunnel/**`

## Forbidden
- Do NOT edit `frontend/src/**`, `frontend/e2e/fixtures.ts`, `frontend/e2e/miniapp.spec.ts`,
  `frontend/e2e/sse-live.spec.ts`, `frontend/e2e/polling-fallback.spec.ts`, backend code,
  scripts, specs, `.specify/**`, `.opencode/**`, `career-ops/**`, secrets/`.env`.
- Do NOT add new npm dependencies or change `package.json`/lockfile.
- Do NOT use real Telegram tokens/initData/network; use `e2e-bot-token`, user IDs 42/43,
  synthetic names, route stub for `telegram-web-app.js`.
- No `waitForTimeout`; no CSS-class selectors; no weakened assertions.
- No commit/push/PR.

## Required interfaces (from plan)
- Preserve 003 dev project/env: `E2E_PORT` default 8001, `E2E_DB` default `./data/e2e.db`,
  `E2E_RESET_TOKEN` default `e2e-reset-token`; dev project runs existing 003 specs and
  imports `fixtures.ts` (test/expect with auto reset). Keep `workers: 1` etc.
- Add strict project env: `E2E_STRICT_PORT` default 8002, `E2E_STRICT_DB` default
  `./data/e2e-strict.db`; strict webServer deletes DB(+wal/shm), runs `alembic upgrade head`,
  starts uvicorn with `DEV_MODE=false`, `APP_ENV=staging`, `BOT_TOKEN=e2e-bot-token`,
  `ALLOWED_TELEGRAM_IDS=42`, `E2E_TEST_MODE=true`, `E2E_RESET_TOKEN=e2e-reset-token`,
  `SEED_DEMO=true`, `EXECUTION_MODE=simulated`, `INIT_DATA_TTL_SECONDS=3600`,
  `DATABASE_URL=sqlite:///<E2E_STRICT_DB>`, health URL by port, `reuseExistingServer: false`.
- Verify installed Playwright version supports project-specific `webServer` and
  `projects[].testMatch/testIgnore` via docs-lookup (installed `@playwright/test` types/
  docs or Context7). Use project-specific `webServer` if supported; if not, document the
  fallback and keep dev behavior unchanged.
- `initData.ts`: export `buildInitData({ botToken, userId, authDate?, firstName?,
  username?, extra? }) -> string`; HMAC-SHA256 with secret key
  `HMAC_SHA256("WebAppData", botToken)` (Telegram WebApp algorithm), sorted data-check
  string without `hash`, URLSearchParams encoding; synthetic defaults only.
- `strict-auth.spec.ts`: import `test`/`expect` from `./fixtures`; route
  `**/telegram-web-app.js` to empty JS stub before `page.goto`; inject
  `window.Telegram = { WebApp: { initData, ready(){}, expand(){}, onEvent(){} } }` via
  `page.addInitScript`; tests:
  - valid signed initData shows dashboard (`Обзор`, `Ждут апрува: 3`, API 200);
  - missing initData → `/api/v1/summary` 401, error banner + `Повторить` visible, no
    `Обзор`/`Ждут апрува`;
  - tampered signature (wrong bot token) → 401 + error banner;
  - valid signature foreign user id 43 → 403 + error banner/no data;
  - security headers/CSP allowing Telegram script: CSP has `script-src 'self'
    https://telegram.org`, no `unsafe-eval`; `X-Content-Type-Options: nosniff`;
    `Referrer-Policy`; no `X-Frame-Options: DENY`; page contains `telegram-web-app.js`.
- Constraints: strict reset fixture from 003 uses `X-E2E-Token`; make sure reset works on
  strict server and does not leak tokens into artifacts.

## TDD steps
- [ ] Inspect current `frontend/playwright.config.ts` (003 merged) and `frontend/e2e/**`;
  preserve dev env/tests.
- [ ] Implement config + `initData.ts` + strict spec + ADR 0018 draft/final (include
  `// ADR:` link above `buildInitData`/strict config constants), no production code edits.
- [ ] Run `cd frontend && npm run typecheck && npm run build`.
- [ ] Run RED: `cd frontend && npx playwright test --project=strict-auth` (record exact
  output). Expected: existing auth 200/401/403 tests may pass (they rely on existing auth);
  the new security-headers/CSP test MUST fail because T405 security headers are not
  implemented yet (or strict project/config missing before config — fix that first).
  Do not weaken assertions to force GREEN.
- [ ] Run full `cd frontend && npm run test:e2e` (or at least confirm dev project still
  passes after config change; if strict project fails as expected, record that dev project
  passes and strict headers test is RED).
- [ ] If any real screenshots are captured, save 2–5 under
  `docs/evidence/P0-004-telegram-real-auth-tunnel/` with synthetic data only; otherwise
  report `Visual evidence: pending T413` (not final UI change until strict green).
- [ ] Self-check security/test-quality/diff; `git diff --check` clean.

## Evidence required
- Playwright docs-lookup source/version and project-specific webServer/testMatch decision.
- Exact RED command/output with which assertion fails; dev project regression result.
- Changed files list only allowed files; config env contract; initData algorithm check.
- ADR 0018 status/links; visual evidence paths or pending reason.
- `npm run typecheck`/build/results; `git diff --check`; no commit/push; remaining GREEN
  steps for T413 after backend T405.
