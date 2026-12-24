# Task 004-backend-tests: P0-004 backend RED tests (T402)

## Role
Read `.opencode/agents/jobsearch-test-writer.md` and follow it. You are a test writer:
write failing tests only. Do NOT edit production code.

## Required skills
- `.opencode/skills/test-driven-development/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/architecture-guidelines/SKILL.md`
- `.opencode/skills/stack-standards/SKILL.md`
- `.opencode/skills/docs-lookup/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/systematic-debugging/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Spec references
- `ongoing/P0-004-telegram-real-auth-tunnel/spec.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/plan.md` (Interfaces, Review Focus, Tasks T402)
- `ongoing/P0-004-telegram-real-auth-tunnel/tasks.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/grill.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/contracts/api.md`
- `.specify/memory/constitution.md`

## Workspace / branch / PR
- Spec: `P0-004-telegram-real-auth-tunnel`, GitHub issue #3
- Worktree: `/Users/Dzmitry_Tamashevich/orca/workspaces/tg/tg-auth`
- Branch: `004-telegram-real-auth-tunnel` | Base: `main` (`6ae7cbe`, includes merged P0-003)
- PR base: `main`; no stack dependency remaining (003 merged)
- Do not edit other specs' files; do not commit/push/open PR.

## Goal
Create the new backend test files that define T402 contracts (RED) for P0-004:
runtime config/startup guard, auth edge hardening, security headers, Telegram bot
port/handlers/client/polling/config/notifications, and dev/smoke scripts. Tests must fail
for missing implementation behavior, not for typos/test bugs. Production code must not
change.

## Allowed files
Create ONLY these new files:
- `backend/tests/test_auth_edges.py`
- `backend/tests/test_runtime_config.py`
- `backend/tests/test_security_headers.py`
- `backend/tests/test_bot_handlers.py`
- `backend/tests/test_telegram_client.py`
- `backend/tests/test_bot_polling.py`
- `backend/tests/test_bot_config.py`
- `backend/tests/test_bot_notifications.py`
- `backend/tests/test_dev_scripts.py`

## Forbidden
- Do NOT edit `backend/app/**`, `backend/tests/conftest.py`, existing test files,
  `frontend/**`, `scripts/**`, `docs/**`, `specs/**`, `.specify/**`, `.opencode/**`,
  `career-ops/**`, `orchestration/**`, secrets/`.env`.
- Do NOT add dependencies or weaken existing fixtures/auth/rate-limit checks.
- Do NOT use real tokens/initData/network; no real Telegram/Gmail sends.
- No commit, push, PR, or subagents.

## Required test contracts (from plan T402)
- `test_auth_edges.py`:
  `test_auth_rejects_user_payload_not_object`, `test_auth_rejects_boolean_user_id`,
  `test_auth_rejects_non_positive_user_id`, `test_auth_accepts_extra_signed_fields`,
  `test_auth_rejects_future_auth_date_over_60s`, `test_auth_rejects_missing_hash_and_user`,
  `test_auth_failure_does_not_log_init_data`,
  `test_strict_mode_with_empty_bot_token_returns_401`.
- `test_runtime_config.py`:
  `test_create_app_refuses_production_with_dev_mode`,
  `test_create_app_refuses_unknown_app_env`,
  `test_create_app_allows_production_strict_mode`,
  `test_create_app_does_not_start_bot_process`.
- `test_security_headers.py`:
  `test_security_headers_present_on_api_response`,
  `test_security_headers_present_on_auth_error`,
  `test_security_headers_present_on_healthz`, `test_hsts_only_over_https`,
  `test_security_headers_preserve_request_id`,
  `test_security_headers_skip_swagger_docs`,
  `test_csp_has_no_unsafe_eval_and_allows_telegram_script`.
- `test_bot_handlers.py`:
  `test_start_returns_web_app_button_to_app_base_url`,
  `test_app_command_same_as_start`, `test_command_with_bot_username_suffix_is_recognized`,
  `test_non_allowlisted_user_gets_refusal_without_data_or_button`,
  `test_empty_allowlist_refuses_all_users`, `test_group_chat_message_is_ignored`,
  `test_status_returns_summary_without_pii`,
  `test_status_command_with_seeded_db_contains_counts_and_no_contact_fields`,
  `test_unknown_command_is_ignored`, `test_non_command_text_ignored`,
  `test_pure_bot_logic_has_no_framework_imports`.
- `test_telegram_client.py`:
  `test_send_message_posts_to_bot_api_with_token_path_and_payload`,
  `test_get_updates_passes_offset_timeout_and_allowed_updates`,
  `test_send_message_raises_on_api_ok_false_without_leaking_token`,
  `test_http_error_raises_typed_error_without_token`.
- `test_bot_polling.py`:
  `test_poll_once_dispatches_update_and_advances_offset`,
  `test_polling_advances_offset_after_batch`,
  `test_polling_skips_non_message_and_malformed_updates`,
  `test_polling_survives_api_error_and_retries`,
  `test_polling_survives_handler_and_send_errors`,
  `test_polling_stops_cleanly_on_cancel`.
- `test_bot_config.py`:
  `test_validate_bot_config_noop_when_disabled`,
  `test_validate_bot_config_rejects_missing_token`,
  `test_validate_bot_config_rejects_empty_allowlist`,
  `test_validate_bot_config_rejects_non_https_app_base_url`,
  `test_validate_bot_config_rejects_polling_timeout_out_of_range`,
  `test_validate_bot_config_rejects_notifications_without_admin_chat_id`,
  `test_run_bot_disabled_exits_without_polling`,
  `test_run_bot_config_error_logs_without_token`.
- `test_bot_notifications.py`:
  `test_notifications_disabled_by_default_sends_nothing`,
  `test_notifications_enabled_sends_pii_free_message_to_admin_chat`,
  `test_notifications_do_not_resend_and_skip_old_events`,
  `test_notifications_skip_without_admin_chat_id`.
- `test_dev_scripts.py`:
  `test_dev_tunnel_script_requires_cloudflared`,
  `test_dev_tunnel_script_prints_url_and_checks_health`,
  `test_smoke_script_passes_against_strict_stub`,
  `test_smoke_script_fails_when_telegram_script_missing`,
  `test_smoke_script_fails_on_non_401_strict_api`.

Expected interfaces are in `plan.md` section Interfaces and `contracts/api.md`; use
existing `conftest` helpers (`upgrade_database`, `make_test_app`, `strict_client`,
`make_init_data`, etc.) without weakening them. Write local helpers inside the new test
files where needed. For bot client use `httpx.MockTransport` and fake API classes; for
scripts use temp dirs/fake executables on `PATH`/local stub HTTP server; no real network.

## TDD RED steps
- [ ] Write the tests first (all listed names/traceable behavior).
- [ ] Run:
  `cd backend && uv run pytest tests/test_auth_edges.py tests/test_runtime_config.py tests/test_security_headers.py tests/test_bot_handlers.py tests/test_telegram_client.py tests/test_bot_polling.py tests/test_bot_config.py tests/test_bot_notifications.py tests/test_dev_scripts.py -q`
  Record exact RED summary/failures. Expected failures are missing 004 behavior/modules/
  scripts or assertion failures; unexpected import/typo errors in test code must be fixed.
- [ ] Run existing full suite `cd backend && uv run pytest -q` to confirm existing tests
  still pass (RED only in new files).
- [ ] Self-check `test-quality-review`: each test names its break, edge cases, no
  over-mocking/tautology/weakened checks; `security-audit`: no real secrets/PII/network.
- [ ] `git diff --check` clean; no production edits.

## Evidence required
- Exact RED command/output summary and per-file test names; explanation of which
  production gap each catches.
- List of created files only (confirmed allowed list); existing suite still green.
- Docs checked (library/version/source) if you relied on httpx/FastAPI/Starlette APIs.
- Test-quality/security self-check verdict; `pr-diff-reviewer` scope check.
- Remaining expectations for `004-backend-core` / `004-scripts-docs`.
