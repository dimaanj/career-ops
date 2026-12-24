#!/usr/bin/env python3
"""Stdlib HTTP/CLI adapter helpers shared by KZ local parsers."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from kz_jobs import (
    MAX_PAGES_HARD_CAP,
    MAX_RESPONSE_BYTES,
    MAX_TIMEOUT_SECONDS,
    ParserError,
)

# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
USER_AGENT = "career-ops-kz-local-parser/1.0"


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def read_text_file(path_text: str, label: str = "input file") -> str:
    path = Path(path_text)
    if not path.is_file():
        raise ParserError(f"{label} not found: {path}")
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ParserError(f"cannot read {label} {path}: {exc}") from exc


def parse_json_text(text: str, label: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ParserError(f"invalid JSON in {label}: {exc.msg}") from exc


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def fetch_text(url: str, timeout: float, accept: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise ParserError(
            f"HTTP {exc.code} fetching {url}; captcha/login/blocked responses are not bypassed"
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ParserError(f"network error fetching {url}: {exc}") from exc
    if len(data) > MAX_RESPONSE_BYTES:
        raise ParserError(f"response from {url} exceeded maximum allowed size")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ParserError(f"response from {url} is not valid UTF-8") from exc


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def validate_limits(max_pages: int, timeout: float) -> None:
    if max_pages < 1 or max_pages > MAX_PAGES_HARD_CAP:
        raise ParserError(f"--max-pages must be between 1 and {MAX_PAGES_HARD_CAP}")
    if not (1.0 <= timeout <= MAX_TIMEOUT_SECONDS):
        raise ParserError(f"--timeout must be between 1 and {int(MAX_TIMEOUT_SECONDS)} seconds")
