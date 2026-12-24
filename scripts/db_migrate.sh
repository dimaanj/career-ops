#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$ROOT/backend"
if [ "$#" -eq 0 ]; then
  set -- upgrade head
fi
# ADR: docs/adr/0001-002-core-alembic-schema-migrations.md
exec uv run alembic "$@"
