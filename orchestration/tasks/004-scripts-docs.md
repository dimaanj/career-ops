# Task 004-scripts-docs: P0-004 tunnel/smoke scripts and docs (T410–T412)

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
- `.opencode/skills/asd-ste100/SKILL.md` (STE-flavored docs/README prose)

## Spec references
- `ongoing/P0-004-telegram-real-auth-tunnel/spec.md` (FR-409, FR-410, FR-418, SC-402, SC-404, SC-405)
- `ongoing/P0-004-telegram-real-auth-tunnel/plan.md` (Interfaces/Scripts, T410–T412)
- `ongoing/P0-004-telegram-real-auth-tunnel/tasks.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/grill.md`
- `ongoing/P0-004-telegram-real-auth-tunnel/contracts/api.md`
- `.specify/memory/constitution.md`

## Workspace / branch / PR
- Spec: `P0-004-telegram-real-auth-tunnel`, GitHub issue #3
- Worktree: `/Users/Dzmitry_Tamashevich/orca/workspaces/tg/tg-auth`
- Branch: `004-telegram-real-auth-tunnel` | Base: `main` (`6ae7cbe`, includes merged P0-003)
- Other active worker `004-backend-core` edits backend/spec/.env/ADR 0014–0017; do not
  touch those. `004-e2e-strict` owns frontend/playwright/e2e/ADR 0018; do not touch.

## Goal
Implement T410–T412:
1. `scripts/dev-tunnel.sh` (executable):
   - env `BACKEND_URL` default `http://127.0.0.1:8000`, `CLOUDFLARED_BIN` default
     `cloudflared`, `HEALTH_TIMEOUT_SECONDS` default 30;
   - check binary availability; clear install/start hint and non-zero exit if missing;
   - start `cloudflared tunnel --url "$BACKEND_URL"` with temp log + cleanup trap; wait
     for `https://<id>.trycloudflare.com`; poll `$URL/healthz` via curl until 200 or
     timeout with clear error; print `HTTPS URL:` plus BotFather hint (`/setmenubutton`,
     `APP_BASE_URL=$URL`) and Quick Tunnel limits (URL rotates, no SSE → polling fallback);
     hold process until Ctrl-C, cleanup.
   - run `bash -n` and targeted `test_dev_tunnel_*` tests from `backend/tests/test_dev_scripts.py`
     (created by T402) → GREEN.
2. `scripts/telegram_smoke.sh` (executable, `BASE_URL` arg/env default
   `http://127.0.0.1:8000`, `EXPECT_STRICT_AUTH` default `true`):
   - check `/healthz` 200 JSON ok; `/` 200 contains `<title>Job Search Mini App</title>`
     and `telegram-web-app.js`; security headers CSP with `https://telegram.org`, no
     `unsafe-eval`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`; HSTS for
     `https://`; when strict, `/api/v1/summary` without initData is exactly 401;
   - clear failure message + non-zero on any failure; no jq dependency (curl/sed/grep).
   - run `bash -n`, chmod +x, targeted `test_smoke_script_*` tests → GREEN.
3. `docs/TELEGRAM_SETUP.md`:
   - BotFather steps (`/newbot`, token only in local `backend/.env`), env table without
     secrets (`APP_ENV`, `DEV_MODE=false`, `BOT_TOKEN`, `ALLOWED_TELEGRAM_IDS`,
     `APP_BASE_URL`, `ADMIN_CHAT_ID`, `TELEGRAM_BOT_ENABLED=false` default,
     `TELEGRAM_NOTIFY_APPROVALS=false`, `INIT_DATA_TTL_SECONDS=3600`, polling timeout),
     frontend build/migrations/API start, tunnel + menu button, separate bot process
     start/stop (`cd backend && uv run python -m app.bot` only when enabled), smoke usage,
     security/privacy notes, Quick Tunnel limitations (no SSE → polling fallback ≤15s,
     rotating URL, no uptime), production domain/Caddy deferred P1-006;
   - manual iOS/Android/Desktop checklist with date/device/result fields and no PII/
     secrets; T418 remains pending user (do not claim executed).
4. `docs/adr/0019-004-local-tunnel-cloudflared.md` per TEMPLATE (decision cloudflared
   Quick Tunnel, alternatives, consequences no SSE/URL rotation, code/script links, no
   secrets/PII). Add `# ADR: docs/adr/0019-...md` comments in scripts if appropriate.
   Do NOT edit `docs/adr/README.md` or other ADRs.

## Allowed files
- `scripts/dev-tunnel.sh` (new, executable)
- `scripts/telegram_smoke.sh` (new, executable)
- `docs/TELEGRAM_SETUP.md` (new)
- `docs/adr/0019-004-local-tunnel-cloudflared.md` (new)
- `ongoing/P0-004-telegram-real-auth-tunnel/tasks.md` only to tick T410–T412 if needed.

## Forbidden
- Do NOT edit backend/**, frontend/**, tests, other scripts, specs, `.specify/**`,
  `.opencode/**`, `career-ops/**`, `docs/adr/README.md`, other ADRs, secrets/`.env`.
- No new dependencies; no network calls from tests; no real tokens/PII in docs/scripts.
- No commit, push, PR, subagents.

## TDD steps
- [ ] Read `backend/tests/test_dev_scripts.py` red tests; run focused RED:
  `cd backend && backend/.venv/bin/python -m pytest tests/test_dev_scripts.py -k "dev_tunnel" -q`
  and `-k "smoke"` (record expected missing script failures; use backend/.venv).
- [ ] Implement scripts/docs/ADR.
- [ ] GREEN focused script tests; `bash -n scripts/dev-tunnel.sh scripts/telegram_smoke.sh`;
  `chmod +x`.
- [ ] `git diff --check` clean; no production secrets.
- [ ] Self-check `security-audit` (no token/PII, safe quoting, no arbitrary commands),
  `test-quality-review` (script tests catch missing binary/health/header/401 breaks),
  `pr-diff-reviewer` (allowed files only, executable bits).

## Evidence required
- RED and GREEN commands/results for `test_dev_scripts.py` script tests.
- Changed files list; executable modes; env/behavior contract.
- ADR 0019 file + code links; README/docs checklist status (T418 pending).
- `bash -n`, `git diff --check`, security/test-quality/diff verdicts; docs-lookup if used.
