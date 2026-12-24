# Task 004-backend-core: P0-004 backend GREEN implementation (T401, T404–T409)

## Role
Read `.opencode/agents/jobsearch-implementer.md` and follow it.

## Required skills
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/test-driven-development/SKILL.md`
- `.opencode/skills/stack-standards/SKILL.md`
- `.opencode/skills/docs-lookup/SKILL.md`
- `.opencode/skills/systematic-debugging/SKILL.md`
- `.opencode/skills/code-simplifier/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/pr-diff-reviewer/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`
- `.opencode/skills/asd-ste100/SKILL.md` (STE-flavored mode for ADR/contract prose if helpful)

## Spec references
- `ongoing/P0-004-telegram-real-auth-tunnel/spec.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/plan.md` (Architecture, Interfaces, T401, T404–T409)
- `ongoing/P0-004-telegram-real-auth-tunnel/tasks.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/grill.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/contracts/api.md`
- `.specify/memory/constitution.md`
- `docs/adr/README.md`, `docs/adr/TEMPLATE.md`, existing ADRs 0001–0013 (avoid number collision)

## Workspace / branch / PR
- Spec: `P0-004-telegram-real-auth-tunnel`, GitHub issue #3
- Worktree: `/Users/Dzmitry_Tamashevich/orca/workspaces/tg/tg-auth`
- Branch: `004-telegram-real-auth-tunnel` | Base: `main` (`6ae7cbe`, includes merged P0-003)
- PR base: `main`; no stack dependency remaining (003 merged)
- Other active workers: `004-scripts-docs` edits only scripts/docs/TELEGRAM_SETUP/ADR 0019;
  `004-e2e-strict` owns `frontend/playwright.config.ts`, `frontend/e2e/initData.ts`,
  `frontend/e2e/strict-auth.spec.ts`, ADR 0018. Do not touch those files.

## Goal
Implement T401 + T404–T409 backend GREEN for P0-004:

1. **T401 CONTRACTS**: sync the response-header/strict-auth/config delta from
   `ongoing/P0-004-telegram-real-auth-tunnel/contracts/api.md` into
   `specs/001-telegram-mini-app/contracts/api.md` and `backend/.env.example`
   (`APP_BASE_URL`, `BOT_POLLING_TIMEOUT_SECONDS=25`, `TELEGRAM_NOTIFY_APPROVALS=false`,
   comments for bot/token/admin/allowlist, `BOT_NAME` docs-only). Record
   `CONTRACTS: none` for `backend/app/schemas.py`/`frontend/src/types.ts` (no API body/type
   delta; do not edit them).
2. **T404 Runtime config/startup/auth edge hardening**:
   - `backend/app/config.py`: add `app_base_url: str = ""`,
     `bot_polling_timeout_seconds: int = 25`, `telegram_notify_approvals: bool = False`;
     implement `validate_runtime_settings(settings)` (reject `app_env not in
     {"development","staging","production"}` and `app_env=="production" and dev_mode`);
     implement `validate_bot_config(settings)` (no-op if bot disabled; else require
     non-empty `bot_token`, non-empty `allowed_ids`, HTTPS `app_base_url` with host,
     polling timeout 1..60, and `admin_chat_id` if notifications enabled).
   - `backend/app/main.py`: call `validate_runtime_settings` before configure_logging/
     engine/seed/alerts; keep 003 middleware/router/reset/static mount intact; never
     import/start bot from API.
   - `backend/app/auth.py`: `FUTURE_TOLERANCE_SECONDS = 60`; reject non-object `user`,
     `bool`/non-positive `user.id` as `InitDataError` (401); keep HMAC/TTL/future
     tolerance/no initData logging; add `# ADR:` link to 0014.
3. **T405 Security headers**:
   - Create `backend/app/security_headers.py` with pure
     `build_security_headers(*, is_https: bool)` and ASGI
     `SecurityHeadersMiddleware`, exact values from `contracts/api.md` (CSP, nosniff,
     Referrer-Policy, X-Robots-Tag, HSTS only HTTPS/proxy; no `unsafe-eval`; no
     `X-Frame-Options: DENY`; CSP-exempt `/docs`, `/redoc`, `/openapi.json`).
   - Register outermost/last in `main.py` after RequestId so headers appear on 200/401/
     403/429/404/static/SSE and preserve `X-Request-ID`.
   - Docs-lookup: verify installed Starlette/FastAPI middleware ordering and header
     replacement in `http.response.start`; check Cloudflare `X-Forwarded-Proto`/
     `CF-Visitor` docs before implementing proxy HTTPS detection; report sources.
4. **T406 Telegram bot core module**:
   - Create `backend/app/modules/__init__.py` and `backend/app/modules/telegram/`
     (`__init__.py` public exports, `port.py`, `handlers.py`, `client.py`, `status.py`).
   - `TelegramBotApi` Protocol + `TelegramBotApiError` (no token/URL in error);
     `HttpTelegramBotApi` on existing httpx (MockTransport seam, JSON sendMessage/
     getUpdates, `ok`/HTTP error handling, fixed structured logs without token);
     pure `BotCommandHandler` (`/start`/`/app` web_app inline button to HTTPS
     `app_base_url`, `/status` PII-free counts, allowlist + private-only, empty
     allowlist fail closed, unknown/non-command ignored); `SqlAlchemyStatusProvider`
     counts/status only.
   - Pure files must not import FastAPI/SQLAlchemy/httpx; only public API via
     `__init__.py`; docs-lookup Bot API sendMessage/getUpdates/WebAppInfo + installed
     httpx 0.29.
5. **T407 Polling + bot entrypoint + fail-fast**:
   - Create `backend/app/modules/telegram/polling.py` (`poll_once`, `run_polling`:
     long polling allowed_updates=["message"], offset=update_id+1, error isolation,
     fixed log events, clean `CancelledError` return, retry/sleep injection,
     notification_poll hook).
   - Create `backend/app/bot.py` (`run_bot(settings, api_factory=None) -> int`, `main()`,
     `python -m app.bot`): configure logging; disabled → `bot.disabled`, exit 0, no
     factory/polling; invalid enabled/runtime config → `bot.config_invalid` without
     secrets, exit 1; success → engine/session factory, handler/status provider,
     `HttpTelegramBotApi` timeout = polling timeout + 5, watcher if notifications,
     `asyncio.run(run_polling(...))`, dispose engine, exit 0.
6. **T408 Approval notifications**:
   - Create `backend/app/modules/telegram/notifications.py`
     (`ApprovalNotificationWatcher`: initialize cursor at current max Event.id; poll_once
     sends PII-free event/type + web_app button for new `approval.created` events to
     `admin_chat_id` only when `telegram_notify_approvals=true`; no old/duplicate sends;
     disabled/empty admin chat no-op with `bot.notification_skipped`; cursor advances
     safely even on missing approval_id/send error). Wire in `bot.py` only when enabled.
7. **T409 ADR notes + links**: create `docs/adr/0014-004-strict-runtime-auth-guard.md`,
   `0015-004-security-headers.md`, `0016-004-telegram-bot-process-port.md`,
   `0017-004-bot-approval-notifications.md` per TEMPLATE; add `# ADR:` links above
   affected symbols/constants (no links to nonexistent files; no secrets/PII). Do not
   edit `docs/adr/README.md` or ADR 0018/0019.

## Allowed files
- `backend/app/config.py`
- `backend/app/main.py`
- `backend/app/auth.py`
- `backend/app/security_headers.py` (new)
- `backend/app/bot.py` (new)
- `backend/app/modules/__init__.py`, `backend/app/modules/telegram/**` (new)
- `backend/.env.example`
- `specs/001-telegram-mini-app/contracts/api.md`
- `docs/adr/0014-004-strict-runtime-auth-guard.md`
- `docs/adr/0015-004-security-headers.md`
- `docs/adr/0016-004-telegram-bot-process-port.md`
- `docs/adr/0017-004-bot-approval-notifications.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/tasks.md` only to tick T401/T404–T409 if needed.

## Forbidden
- Do NOT edit `backend/tests/**` (tests belong to `004-backend-tests`; if a test
  contradicts spec, stop and report; do not weaken tests), `frontend/**`, `scripts/**`,
  `docs/TELEGRAM_SETUP.md`, `docs/adr/README.md`, ADR 0018/0019, `.specify/**`,
  `.opencode/**`, `career-ops/**`, migrations, secrets/`.env`.
- Do NOT add dependencies or change lockfiles/pyproject/package.json.
- Do NOT start bot from API, make real Telegram/HTTP external calls in tests, or log
  tokens/initData/message text/contact data.
- No commit, push, PR, subagents.

## TDD steps
- [ ] Read the 9 new RED test files and run focused RED commands first with:
  `cd backend && backend/.venv/bin/python -m pytest ... -q` (or `backend/.venv/bin/python
  -m pytest`; `uv run --offline` may need `UV_CACHE_DIR=/tmp/uv-cache-dsh`; do not rely on
  full-access `~/.cache/uv`). Record exact RED results (61 failed/7 passed expected).
- [ ] Implement incrementally by task T404→T408; run focused tests after each step.
- [ ] GREEN: all new 004 tests plus existing full suite:
  `cd backend && backend/.venv/bin/python -m pytest -q` (or `uv run --offline pytest -q`
  with allowed temp cache). Expected full backend green.
- [ ] Refactor (`code-simplifier`) without behavior change; tests stay green.
- [ ] Quality passes: `security-audit` (auth bypass/token/PII/headers/bot fail-closed/
  no external sends), `test-quality-review` (no weakened tests; mutation rationale),
  `pr-diff-reviewer` (allowed files only, no new deps/secrets, `git diff --check`).
- [ ] Do not edit tests; if a test fails due to test bug/spec mismatch report to coordinator.

## Docs / API checks
List libraries/APIs checked via docs-lookup (installed sources/types or official docs):
Starlette/FastAPI middleware order & ASGI response header mutation; Cloudflare
`X-Forwarded-Proto`/`CF-Visitor`; httpx 0.29 AsyncClient/MockTransport/timeout; Telegram
Bot API sendMessage/getUpdates/WebAppInfo. Report version/source/result.

## Evidence required
- Exact RED and GREEN commands/results (focused + full suite), per-task mapping.
- Changed files with one-line reasons; Contracts/API note (`CONTRACTS: none` for
  schemas/types; contract/env changes).
- ADR files created and code link locations; ADR/contracts synced.
- Security audit, test-quality, pr-diff-reviewer self-checks; docs-lookup report.
- `git diff --check` clean; no commit/push; T418 manual device smoke pending user.
