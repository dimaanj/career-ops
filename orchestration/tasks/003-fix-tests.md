# Task 003-fix-tests: close P1 review findings in SSE tests (RED)

## Role
Read `.opencode/agents/jobsearch-test-writer.md` and follow it. You are a test writer:
edit ONLY the allowed test file below. Do not edit production code.

## Required skills (read before work)
- `.opencode/skills/test-driven-development/SKILL.md`
- `.opencode/skills/test-quality-review/SKILL.md`
- `.opencode/skills/systematic-debugging/SKILL.md`
- `.opencode/skills/security-audit/SKILL.md`
- `.opencode/skills/verification-before-completion/SKILL.md`

## Goal
Fix the two P1 findings from the independent review of 003-backend-core in
`backend/tests/test_sse.py`:

1. **P1 heartbeat test gap** (`backend/tests/test_sse.py:257-275`):
   `test_sse_heartbeat_emitted_when_idle` only requires any heartbeat within 1.0s with
   `sse_poll_seconds=0.02`, `sse_heartbeat_seconds=0.05`. A tick-based regression
   (`ticks % 15`) or hardcoded interval still passes. Strengthen the test(s) so they are
   timing-discriminating for configurable/time-based heartbeat (FR-302/FR-303):
   - catch tick-based heartbeat (e.g. poll interval large enough that 15 ticks takes much
     longer than the deadline, while time-based heartbeat is emitted promptly);
   - catch a hardcoded too-fast/too-slow interval (e.g. assert no heartbeat before
     `sse_heartbeat_seconds` when configured large, and one after it, keeping enough margin
     to avoid flakiness on local CI);
   - keep read timeouts bounded and close streams cleanly.
   Use existing fixtures/helpers in `conftest.py` (`_sse_app`, `_client`, `iter_sse_frames`,
   `read_connected_frame`, etc.). Do not make tests depend on exact microsecond timing.

2. **P1 oversized numeric Last-Event-ID** (`backend/app/routers/events.py:26`):
   Header value `"9" * 5000` currently causes `int()` ValueError and aborts the stream.
   Add a regression test (e.g. `test_sse_oversized_numeric_last_event_id_ignored`) on the
   live uvicorn fixture:
   - create one event to establish current max;
   - connect with `Last-Event-ID: "9" * 5000`;
   - expect HTTP 200, `stream.connected` with `last_event_id == current_max`;
   - create a newer event and expect it delivered within timeout (no aborted stream /
     unhandled ASGI error).
   This test MUST fail on current production code (RED) for the right reason
   (ValueError/aborted stream), and will go GREEN after implementer fixes
   `parse_last_event_id`.

## Allowed files
- `backend/tests/test_sse.py` — only this file.

## Forbidden
- Do NOT edit `backend/app/**` production code, other tests, conftest (unless absolutely
  required and reported; prefer existing helpers), frontend, docs, `.specify`, `.opencode`.
- Do NOT weaken or remove existing assertions/tests; keep existing coverage.
- Do NOT commit, push, open a PR or dispatch workers.

## TDD / verification steps
- [ ] Add strengthened heartbeat test(s) and oversized-ID regression test.
- [ ] Run focused tests and record exact output:
  `cd backend && uv run --offline pytest tests/test_sse.py -q`
  Expected RED: oversized-ID test fails due to ValueError/stream abort; heartbeat
  strengthened test passes against current time-based implementation (it is a regression
  guard). If `uv run` cache is blocked, use the existing venv:
  `cd backend && .venv/bin/python -m pytest tests/test_sse.py -q`.
- [ ] Mutation check (read-only, do not leave edits): copy `backend/app/routers/events.py`
  to a temporary scratch copy/working copy or use an isolated temp git worktree to replace
  heartbeat logic with tick-based `ticks % 15` and verify the strengthened heartbeat test
  fails; report exact command/evidence. Never leave production changes in the worktree.
- [ ] Confirm existing 9 SSE tests + 2 new/strengthened tests; `git diff --check` clean.
- [ ] Report: changed file, RED/GREEN evidence, mutation check evidence, edge cases, and
  exact remaining production fix expected from implementer.

## Evidence required
- Exact commands and outputs (RED and GREEN).
- Which production break each new/strengthened test catches.
- Mutation check result for tick-based/hardcoded heartbeat.
- Confirm only `backend/tests/test_sse.py` changed; no production edits; no commit/push.
