#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ -f "$ROOT/orchestration/STATUS.md" ]]; then
  cat "$ROOT/orchestration/STATUS.md"
else
  echo "orchestration/STATUS.md not found"
fi

echo
echo "--- Orca workers ---"
if command -v orca >/dev/null 2>&1; then
  orca orchestration worker-list 2>/dev/null | sed -n '1,20p' || true
else
  echo "orca CLI not available"
fi

echo
echo "--- Git ---"
echo "branch: $(git -C "$ROOT" branch --show-current)"
git -C "$ROOT" status --short
