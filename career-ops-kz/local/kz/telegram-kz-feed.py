#!/usr/bin/env python3
"""Telegram KZ normalized JSON feed parser (offline file contract)."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Optional, Sequence

from kz_http import parse_json_text, read_text_file
from kz_jobs import ParserError, emit_jobs, parse_telegram_feed_payload

# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
FEED_ENV_VAR = "KZ_TELEGRAM_FEED"
DEFAULT_FEED_RELATIVE_PATH = Path("backend") / "data" / "feeds" / "telegram-kz.json"


def _default_feed_path() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "career-ops-kz").is_dir() or (parent / ".git").exists():
            return parent / DEFAULT_FEED_RELATIVE_PATH
    return Path.cwd() / DEFAULT_FEED_RELATIVE_PATH


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def resolve_feed_path(input_path: Optional[str]) -> Path:
    if input_path:
        return Path(input_path)
    env_path = os.environ.get(FEED_ENV_VAR)
    if env_path:
        return Path(env_path)
    return _default_feed_path()


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Read a normalized Telegram KZ JSON feed")
    parser.add_argument("--input", dest="input_path", help="offline normalized feed JSON path")
    args = parser.parse_args(argv)
    try:
        feed_path = resolve_feed_path(args.input_path)
        text = read_text_file(str(feed_path), label="telegram feed file")
        if not text.strip():
            raise ParserError(f"telegram feed file is empty: {feed_path}")
        payload = parse_json_text(text, str(feed_path))
        jobs = parse_telegram_feed_payload(payload)
        sys.stdout.write(emit_jobs(jobs))
        return 0
    except (ParserError, ValueError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
