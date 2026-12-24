#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "[1/3] Backend pytest"
(cd "$ROOT/backend" && uv run pytest)

echo "[2/3] Frontend typecheck"
(cd "$ROOT/frontend" && npm run typecheck)

echo "[3/3] Frontend E2E (build + Playwright)"
(cd "$ROOT/frontend" && npm run test:e2e)

echo "All checks passed."
