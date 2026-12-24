# Task 002-review: independent review of P0-002

## Role
Read `.opencode/agents/jobsearch-reviewer.md` and follow it. You are read-only.

## Goal
Independently review the P0-002 implementation for spec compliance, constitution
compliance, security, correctness, migrations, logging privacy, alert dedupe/delivery,
rate limiting, and test quality.

## Spec references
- `ongoing/P0-002-db-observability/spec.md`: FR-201…FR-215, SC-201…SC-205
- `ongoing/P0-002-db-observability/plan.md`
- `ongoing/P0-002-db-observability/grill.md`
- `ongoing/P0-002-db-observability/tasks.md`
- `.specify/memory/constitution.md`
- Existing MVP contract in `specs/001-telegram-mini-app/spec.md` and
  `specs/001-telegram-mini-app/contracts/api.md`

## Context
- Inspect the working tree diff and changed files from W1/W2/W3.
- W1 implemented backend, migrations and 5 ADR notes (0001–0005). W2 added 31 tests.
  W3 updated Playwright startup and regression assertion. W1 fixed the auth-failure
  rate-limit header overwrite bug after W2 exposed it.
- Current evidence: backend `pytest` 53 passed; Playwright E2E 4 passed.
- Confirmed constraints: one uvicorn process, optional webhook disabled by default, local
  demo SQLite DB may be rebuilt after backup, no real external sends in tests.
- Do not edit any file. Do not fix code. Do not commit or push.

## Required review checks
- Alembic: no `create_all` in production path; migration upgrade/downgrade; `/readyz`;
  clean import behavior; no destructive changes to local DB.
- Rate limiting: endpoint coverage, user/IP keying, headers/`Retry-After`, health exclusion,
  rejected decision has no side effects, concurrency/SSE handling.
- Logs: request id propagation, JSON fields, no `initData`/tokens/emails/message bodies,
  no crashes on non-serializable objects.
- Alerts: dedupe/cooldown 15 minutes, persistence before delivery, no external sends by
  default, ack/active filtering, summary compatibility, rules coverage, no PII in payloads
  or logs.
- Constitution: human-in-the-loop, local-first/privacy, secure-by-default, no weakened
  auth/approval/idempotency/audit.
- ADR: every non-trivial decision has an ADR or an explicit `no new decisions` note; code
  links of the form `# ADR: docs/adr/...`/`// ADR: ...` sit above affected classes, methods,
  functions, components, or key constants; ADR text matches code and spec; no secrets/PII
  in ADR files.
- Tests: behavior-focused coverage for FR/SC, no flaky sleeps, no test-only production
  hacks.

## Output
Return findings ranked P0/P1/P2 with `file:line`, evidence, and expected behavior. State
`Verdict: APPROVE_WITH_FOLLOWUPS` or `CHANGES_REQUESTED`. Include the checks you ran and
inspected.
