# Parallel specs, worktrees and PRs

This guide explains how the orchestrator runs several specs in parallel and delivers them
through mergeable PRs.

## One spec = one branch + worktree + PR

- Branch: use the `Feature Branch` from `spec.md` (for example `003-sse-e2e-isolation`) or
  `spec/<feature-id>`; base on `main`.
- Worktree: a single spec uses `--worktree current`; parallel specs MUST use separate
  worktrees (`--worktree new-child --name <short-name>` or an existing spec worktree).
- PR: one PR per spec, or an explicit stack when a spec is split (for example backend first,
  frontend/E2E second with base = parent spec branch).
- No two code workers run on the same spec/files or in the same worktree.

## Parallelism check (before starting workers)

For each candidate spec collect from `plan.md`/`tasks.md`:

1. Owned / allowed files and directories.
2. Shared hotspots it may touch: `backend/app/config.py`, `backend/app/main.py`,
   `backend/app/models.py`, `backend/app/schemas.py`, `frontend/src/types.ts`,
   `.github/workflows/ci.yml`, `scripts/check.sh`, `README.md`, `docs/adr/README.md`,
   `backend/alembic/versions/**`, `backend/pyproject.toml`, `frontend/package.json`.
3. Dependency edges: does it need an endpoint, schema, migration, contract or script from
   another spec?
4. ADR numbers it will create (reserve a range or renumber before merge).

Run in parallel only specs with disjoint ownership and no dependency edge. Dependent or
overlapping specs run in waves; stacked PRs are allowed when the dependency is explicit and
the base branch is the parent spec branch.

## Recommended waves for 002–007

| Wave | Specs | Reason |
|---|---|---|
| A | 003 (current single-spec worktree) | CI/E2E test isolation foundation |
| B (planning in parallel) | 004, 006, 007 | auth/tunnel, production quality, career-ops KZ can be planned in parallel; implementations sequenced where they share config/CI/docs |
| B (implementation) | 007 independently; 004 after 003 backend contracts; 006 after 003 CI | avoids `config.py`/`main.py`/CI conflicts |
| C | 005 | large integrations spec; depends on contracts, migrations and live-mode gates from earlier specs |

## PR lifecycle

1. `BRANCH`: after plan approval, create/verify branch and worktree; record base and
   dependencies in handoffs and the status note.
2. Implementation, review, simplify, ADR, diff review, verify: all workers work only in that
   spec worktree.
3. `DONE`: local result accepted by the user; no commit/push yet.
4. `PR`: after explicit user approval, commit, push branch, open PR using
   `orchestration/PR_TEMPLATE.md`; include checks, contracts, ADRs, risks and merge order.
   Merge the open PR without a separate approval when the merge gate is green.
5. Merge queue: merge in dependency order automatically once the merge gate is green; no
   separate merge approval is required. After a parent merge, rebase the child branch,
   delegate conflict resolution to the implementer worker, re-run `./scripts/check.sh` and
   `git diff --check`, refresh PR evidence.
6. Merge gate: fresh green checks on current head, P0/P1 closed, contracts synced. Report
   merged SHA, unblocked specs and P2 follow-ups.
