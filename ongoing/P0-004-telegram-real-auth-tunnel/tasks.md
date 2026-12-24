# Tasks: 004 — Telegram-бот, HTTPS-туннель, строгий auth

**Input**: `ongoing/P0-004-telegram-real-auth-tunnel/`
**Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md) | **Grill**: [grill.md](./grill.md)
**Contract delta**: [contracts/api.md](./contracts/api.md)
**Branch / base**: `004-telegram-real-auth-tunnel` ← `003-sse-e2e-isolation` (or updated
`main` after 003 merges); **Depends on** P0-003. ADR range `0014`–`0019` (003 uses
`0006`–`0007`, 007 uses `0010`–`0013`; renumber before merge only if occupied numbers change).

## Phase 0 — Contracts / RED tests

- [x] **T401 CONTRACTS (backend-core)**: sync response-header/strict-auth/config delta into
  `specs/001-telegram-mini-app/contracts/api.md` and `backend/.env.example`
  (`APP_BASE_URL`, `BOT_POLLING_TIMEOUT_SECONDS=25`, `TELEGRAM_NOTIFY_APPROVALS=false`,
  updated comments for `BOT_TOKEN`/`ALLOWED_TELEGRAM_IDS`/`TELEGRAM_BOT_ENABLED`/
  `ADMIN_CHAT_ID`, `BOT_NAME` docs-only). Record `CONTRACTS: none` for
  `backend/app/schemas.py` and `frontend/src/types.ts` (no request/response body or type
  changes). **FR-404, FR-412, FR-414; SC-403.**

- [x] **T402 Backend tests RED (004-backend-tests, test-writer)**: create only new test
  files:
  - `backend/tests/test_auth_edges.py` — `test_auth_rejects_user_payload_not_object`,
    `test_auth_rejects_boolean_user_id`, `test_auth_rejects_non_positive_user_id`,
    `test_auth_accepts_extra_signed_fields`,
    `test_auth_rejects_future_auth_date_over_60s`,
    `test_auth_rejects_missing_hash_and_user`,
    `test_auth_failure_does_not_log_init_data`,
    `test_strict_mode_with_empty_bot_token_returns_401`.
  - `backend/tests/test_runtime_config.py` — `test_create_app_refuses_production_with_dev_mode`,
    `test_create_app_refuses_unknown_app_env`,
    `test_create_app_allows_production_strict_mode`,
    `test_create_app_does_not_start_bot_process`.
  - `backend/tests/test_security_headers.py` — `test_security_headers_present_on_api_response`,
    `test_security_headers_present_on_auth_error`,
    `test_security_headers_present_on_healthz`, `test_hsts_only_over_https`,
    `test_security_headers_preserve_request_id`,
    `test_security_headers_skip_swagger_docs`,
    `test_csp_has_no_unsafe_eval_and_allows_telegram_script`.
  - `backend/tests/test_bot_handlers.py` — `test_start_returns_web_app_button_to_app_base_url`,
    `test_app_command_same_as_start`, `test_command_with_bot_username_suffix_is_recognized`,
    `test_non_allowlisted_user_gets_refusal_without_data_or_button`,
    `test_empty_allowlist_refuses_all_users`, `test_group_chat_message_is_ignored`,
    `test_status_returns_summary_without_pii`,
    `test_status_command_with_seeded_db_contains_counts_and_no_contact_fields`,
    `test_unknown_command_is_ignored`, `test_non_command_text_ignored`,
    `test_pure_bot_logic_has_no_framework_imports`.
  - `backend/tests/test_telegram_client.py` —
    `test_send_message_posts_to_bot_api_with_token_path_and_payload`,
    `test_get_updates_passes_offset_timeout_and_allowed_updates`,
    `test_send_message_raises_on_api_ok_false_without_leaking_token`,
    `test_http_error_raises_typed_error_without_token`.
  - `backend/tests/test_bot_polling.py` — `test_poll_once_dispatches_update_and_advances_offset`,
    `test_polling_advances_offset_after_batch`,
    `test_polling_skips_non_message_and_malformed_updates`,
    `test_polling_survives_api_error_and_retries`,
    `test_polling_survives_handler_and_send_errors`,
    `test_polling_stops_cleanly_on_cancel`.
  - `backend/tests/test_bot_config.py` — `test_validate_bot_config_noop_when_disabled`,
    `test_validate_bot_config_rejects_missing_token`,
    `test_validate_bot_config_rejects_empty_allowlist`,
    `test_validate_bot_config_rejects_non_https_app_base_url`,
    `test_validate_bot_config_rejects_polling_timeout_out_of_range`,
    `test_validate_bot_config_rejects_notifications_without_admin_chat_id`,
    `test_run_bot_disabled_exits_without_polling`,
    `test_run_bot_config_error_logs_without_token`.
  - `backend/tests/test_bot_notifications.py` —
    `test_notifications_disabled_by_default_sends_nothing`,
    `test_notifications_enabled_sends_pii_free_message_to_admin_chat`,
    `test_notifications_do_not_resend_and_skip_old_events`,
    `test_notifications_skip_without_admin_chat_id`.
  - `backend/tests/test_dev_scripts.py` —
    `test_dev_tunnel_script_requires_cloudflared`,
    `test_dev_tunnel_script_prints_url_and_checks_health`,
    `test_smoke_script_passes_against_strict_stub`,
    `test_smoke_script_fails_when_telegram_script_missing`,
    `test_smoke_script_fails_on_non_401_strict_api`.
  Do not edit `conftest.py`/existing tests/production. RED command: `cd backend && uv run
  pytest tests/test_auth_edges.py tests/test_runtime_config.py
  tests/test_security_headers.py tests/test_bot_handlers.py
  tests/test_telegram_client.py tests/test_bot_polling.py tests/test_bot_config.py
  tests/test_bot_notifications.py tests/test_dev_scripts.py -q`. Record RED evidence.
  **FR-401–FR-405, FR-407, FR-408, FR-412–FR-418; SC-401, SC-403, SC-405, SC-406.**

- [x] **T403 Strict E2E infra + tests RED (004-e2e-strict, E2E writer)**: modify
  `frontend/playwright.config.ts` (Playwright 1.66 project-specific `webServer`; `dev`
  project preserves 003 env `E2E_PORT`/`E2E_DB`/`E2E_RESET_TOKEN` + dev tests; add
  `strict-auth` project with `E2E_STRICT_PORT` default 8002, `E2E_STRICT_DB` default
  `./data/e2e-strict.db`, env `DEV_MODE=false APP_ENV=staging BOT_TOKEN=e2e-bot-token
  ALLOWED_TELEGRAM_IDS=42 E2E_TEST_MODE=true E2E_RESET_TOKEN=e2e-reset-token
  SEED_DEMO=true EXECUTION_MODE=simulated INIT_DATA_TTL_SECONDS=3600`); create
  `frontend/e2e/initData.ts` (`buildInitData`) and `frontend/e2e/strict-auth.spec.ts`
  with tests: `strict mode with valid signed initData shows dashboard`,
  `strict mode without initData shows auth error banner`,
  `strict mode with tampered signature shows auth error banner`,
  `strict mode with valid signature for foreign user id is forbidden`,
  `strict mode sends security headers allowing Telegram script`. Route-stub
  `**/telegram-web-app.js` before `page.goto`; inject `window.Telegram.WebApp.initData` via
  `page.addInitScript`; consume `frontend/e2e/fixtures.ts` from 003 without editing it.
  Run `cd frontend && npm run build && npx playwright test --project=strict-auth`; record
  RED on missing security headers/CSP (auth 200/401/403 may pass on existing auth).
  **FR-411, FR-412, FR-417; SC-401, SC-405, SC-407.**

## Phase 1 — Backend GREEN

- [x] **T404 Runtime config, startup guard, auth edge hardening (004-backend-core)**:
  modify `backend/app/config.py` (`app_base_url`, `bot_polling_timeout_seconds`,
  `telegram_notify_approvals`, `validate_runtime_settings`, `validate_bot_config`),
  `backend/app/main.py` (call `validate_runtime_settings` before side effects; never start
  bot), `backend/app/auth.py` (`FUTURE_TOLERANCE_SECONDS = 60`; reject non-object `user`,
  bool/non-positive `user.id` → 401; keep no `initData` logging; `# ADR:` link to 0014).
  Run RED `tests/test_auth_edges.py tests/test_runtime_config.py`, then GREEN + full
  `cd backend && uv run pytest`. **FR-401, FR-402, FR-403, FR-405, FR-412; SC-403.**

- [x] **T405 Security headers middleware (004-backend-core)**: create
  `backend/app/security_headers.py` (`build_security_headers`, `SecurityHeadersMiddleware`
  with exact CSP/nosniff/Referrer-Policy/X-Robots-Tag/HSTS contract; Swagger paths CSP
  exempt; no `X-Frame-Options: DENY`; no `unsafe-eval`); register last/outermost in
  `backend/app/main.py`; docs-lookup Starlette middleware ordering + Cloudflare Tunnel
  origin header (`X-Forwarded-Proto`/`CF-Visitor`). Create ADR
  `docs/adr/0015-004-security-headers.md` + `# ADR:` links. Run
  `pytest tests/test_security_headers.py -q` → GREEN; full `cd backend && uv run pytest`.
  **FR-404, FR-417; SC-405, SC-403.**

- [x] **T406 Telegram bot core module (004-backend-core)**: create
  `backend/app/modules/__init__.py`, `backend/app/modules/telegram/__init__.py`,
  `port.py` (`TelegramBotApi` Protocol + `TelegramBotApiError`), `handlers.py` (pure
  `BotCommandHandler`, `IncomingMessage`/`OutgoingMessage`/`StatusSummary`/`StatusProvider`;
  `/start`/`/app` web_app inline button to HTTPS `app_base_url`, `/status` PII-free counts,
  allowlist + private-chat-only, empty allowlist fail closed, unknown/non-command ignored),
  `status.py` (`SqlAlchemyStatusProvider` counts/status only), `client.py`
  (`HttpTelegramBotApi` on `httpx` with `MockTransport` seam, JSON Bot API, errors without
  token). Public API only via `__init__.py`; pure files import no FastAPI/SQLAlchemy/httpx.
  Docs-lookup Bot API `sendMessage`/`getUpdates`/`WebAppInfo` + installed `httpx` 0.29
  APIs. Run `pytest tests/test_bot_handlers.py tests/test_telegram_client.py -q` → GREEN;
  full pytest. **FR-406, FR-407, FR-412, FR-416; SC-406.**

- [x] **T407 Bot polling loop, entrypoint, fail-fast config (004-backend-core)**: create
  `backend/app/modules/telegram/polling.py` (`poll_once`, `run_polling`: long polling
  `getUpdates` `allowed_updates=["message"]`, offset = `update_id + 1`, retries with
  `bot.polling_failed`, per-update/send error isolation, clean `CancelledError` return),
  `backend/app/bot.py` (`run_bot(settings, api_factory=None) -> int`, `main() -> int`,
  `python -m app.bot`; configure logging first; disabled → `bot.disabled` + exit 0 without
  polling/factory; invalid enabled config (or runtime guard failure) → `bot.config_invalid`
  + exit 1 without token; API process never starts bot), update
  `modules/telegram/__init__.py`; link ADR `0016` (file finalized in T409). Docs-lookup
  Bot API `getUpdates` long-poll semantics + httpx timeout > poll timeout. Run
  `pytest tests/test_bot_polling.py tests/test_bot_config.py tests/test_runtime_config.py
  -q` → GREEN; full pytest. **FR-408, FR-415, FR-416; SC-406.**

- [x] **T408 Bot approval notifications (004-backend-core)**: create
  `backend/app/modules/telegram/notifications.py` (`ApprovalNotificationWatcher`:
  `initialize()` cursor at current max `Event.id`; `poll_once()` sends PII-free event-type
  + web_app button to `admin_chat_id` for new `Event.type == "approval.created"` only when
  `TELEGRAM_NOTIFY_APPROVALS=true`; no old events/duplicates; disabled/empty admin chat
  no-op with `bot.notification_skipped`), wire in `bot.py` only when enabled, update
  `__init__.py`; create ADR `docs/adr/0017-004-bot-approval-notifications.md` + links. Run
  `pytest tests/test_bot_notifications.py -q` → GREEN; full pytest. **FR-413, FR-414,
  SC-406, SC-403.**

- [x] **T409 ADR notes 0014–0017 + code links (004-backend-core)**: create
  `docs/adr/0014-004-strict-runtime-auth-guard.md`,
  `docs/adr/0015-004-security-headers.md`,
  `docs/adr/0016-004-telegram-bot-process-port.md`,
  `docs/adr/0017-004-bot-approval-notifications.md` per `docs/adr/TEMPLATE.md`; verify
  every `# ADR:` link points to an existing file above the symbol; no secrets/PII. Note
  renumber-before-merge rule if 003 ADR count differs. **ADR gate; SC-403.**

## Phase 2 — Scripts & documentation

- [x] **T410 `scripts/dev-tunnel.sh` (004-scripts-docs)**: create executable script with
  env `BACKEND_URL` (default `http://127.0.0.1:8000`), `CLOUDFLARED_BIN` (default
  `cloudflared`), `HEALTH_TIMEOUT_SECONDS` (default `30`); check binary availability with
  install hint and non-zero exit; start `cloudflared tunnel --url "$BACKEND_URL"` with log,
  cleanup trap; wait for `https://<id>.trycloudflare.com`; poll `$URL/healthz` (curl) until
  200; print URL + BotFather hint (`/setmenubutton`, `APP_BASE_URL=$URL`) and note URL
  rotation / no SSE → polling fallback; keep tunnel in foreground. Run
  `pytest tests/test_dev_scripts.py -k "dev_tunnel" -q` → GREEN; `bash -n`; `chmod +x`.
  **FR-409; SC-404.**

- [x] **T411 `scripts/telegram_smoke.sh` (004-scripts-docs)**: create executable script
  (`BASE_URL` arg/env default `http://127.0.0.1:8000`, `EXPECT_STRICT_AUTH` default
  `true`): check `/healthz` JSON ok (`200`), `/` contains `<title>Job Search Mini App</title>`
  and `telegram-web-app.js`, security headers (CSP with `https://telegram.org`, `nosniff`,
  `Referrer-Policy`, HSTS for `https://`), and `/api/v1/summary` without `initData` → 401
  when strict; concrete failure message and non-zero exit on any failure. Run
  `pytest tests/test_dev_scripts.py -k "smoke" -q` → GREEN; `bash -n`; `chmod +x`.
  **FR-418; SC-404, SC-405, SC-402 (automatable part).**

- [x] **T412 `docs/TELEGRAM_SETUP.md` + ADR 0019 (004-scripts-docs)**: write BotFather
  steps, env table without secrets, frontend build/migrations/API start, tunnel + menu
  button, separate bot process start/stop, smoke usage, security/privacy notes, Quick
  Tunnel limitations (no SSE → polling fallback, URL rotation, no uptime guarantee),
  production-domain/Caddy deferred to P1-006, and manual iOS/Android/Desktop checklist
  with result fields (no PII/secrets). Create
  `docs/adr/0019-004-local-tunnel-cloudflared.md` (decisions, alternatives, consequences,
  code/script links). **FR-410; SC-402, SC-404.**

## Phase 3 — E2E GREEN & full verification

- [x] **T413 Strict E2E GREEN + regression (004-e2e-strict)**: after T405/T404 GREEN, run
  `cd frontend && npm run typecheck && npm run build && npx playwright test
  --project=strict-auth` → all strict tests GREEN; finalize ADR
  `docs/adr/0018-004-strict-e2e-signed-initdata.md` + `// ADR:` link; mutation check
  (break `buildInitData` → valid test fails; missing CSP caught by header test; revert);
  run full `cd frontend && npm run test:e2e` (dev 003 + strict 004) twice and a single
  middle test; verify shard/port/DB isolation with 003 CI assumptions (no CI edits).
  **FR-411, FR-417; SC-401, SC-405, SC-407.**

- [x] **T414 SIMPLIFY pass (004-backend-core + 004-e2e-strict, disjoint files)**:
  `code-simplifier` on green code only (remove dead code/unused imports/obvious comments/
  TODOs/test-only production aliases; early returns; keep ADR links and port/adapter
  boundaries; no behavior change/new deps). After each step run narrow + full relevant
  suites (`pytest`, `npm run typecheck`, strict E2E, full `npm run test:e2e`). Any behavior
  change → stop and separate TDD fix. **All FR/SC; regression gate.**

- [x] **T415 Independent review (004-reviewer, read-only)**: fresh reviewer per
  `requesting-code-review`, `architecture-guidelines`, `security-audit`,
  `test-quality-review`, `stack-standards`, `code-simplifier`; check spec/plan/tasks/
  contracts/constitution/ADRs, auth/allowlist/approval/idempotency, headers/CSP/HSTS,
  bot safety/PII/logging, test quality/mutation, architecture boundaries, ADR links,
  docs-lookup evidence; return P0/P1/P2 with `file:line`, test-quality verdict, security
  summary, `Declined to judge`. P0/P1 fixed before VERIFY. **All FR/SC; SC-403, SC-405,
  SC-406.**

- [x] **T416 Diff review (004-diff-reviewer, read-only)**: fresh `pr-diff-reviewer` over
  `git status --short`, `git diff --stat`, `git diff`, `git diff --check`; verify allowed
  files only, no new deps/locks, no `any`/`@ts-ignore`/unsafe `as`, no secrets/PII,
  no db/dist/test-results, scripts executable, contracts/ADR links valid, tests and
  RED/GREEN evidence present. PASS or P0/P1 → owners → rerun affected checks/gate.
  **All FR/SC; SC-403.**

- [x] **T417 Coordinator verification loop + ADR/contracts gate**: fresh
  `cd backend && uv run pytest`; `cd frontend && npm run typecheck`; `cd frontend && npm
  run build`; `cd frontend && npm run test:e2e`; `./scripts/check.sh`; `git diff --check`.
  Confirm contracts sync (`specs/001-telegram-mini-app/contracts/api.md`,
  `backend/.env.example`, `contracts/api.md`), `schemas.py`/`types.ts` unchanged with
  documented `CONTRACTS: none`; ADRs 0014–0019 exist and links valid (renumber if 003
  count differs); SC-402 manual T418 pending is reported honestly. **All FR/SC;
  SC-401–SC-407.**

- [ ] **T418 Manual device smoke (user-owned, pending real bot)**: user creates
  `@BotFather` test bot, sets local env (never commit), runs API/frontend/tunnel/bot,
  completes `docs/TELEGRAM_SETUP.md` checklist on iOS/Android/Desktop (open from menu,
  themes, foreign account refusal, simulated approve, UI refresh incl. polling under
  Quick Tunnel, `/start`/`/status`), records results without PII/secrets. **FR-410,
  FR-414; SC-402** — not run in CI; remains pending until user completes.
