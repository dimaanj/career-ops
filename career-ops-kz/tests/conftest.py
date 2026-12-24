from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
LOCAL_KZ_DIR = REPO_ROOT / "career-ops-kz" / "local" / "kz"

if str(LOCAL_KZ_DIR) not in sys.path:
    sys.path.insert(0, str(LOCAL_KZ_DIR))
