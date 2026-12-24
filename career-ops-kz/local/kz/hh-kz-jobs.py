#!/usr/bin/env python3
"""hh.kz local parser: --input fixture or bounded public API fetch."""
from __future__ import annotations

import argparse
import sys
from typing import Any, List, Optional, Sequence

from kz_http import fetch_text, parse_json_text, read_text_file, validate_limits
from kz_jobs import (
    DEFAULT_TIMEOUT_SECONDS,
    ParserError,
    build_hh_page_url,
    dedupe_jobs,
    emit_jobs,
    parse_hh_payload,
)

# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
DEFAULT_API_URL = "https://api.hh.ru/vacancies"
HH_WEB_BASE = "https://hh.kz"
PER_PAGE = 20
SOURCE = "hh.kz"
ACCEPT = "application/json,text/html;q=0.9,*/*;q=0.8"


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch hh.kz vacancies as jobs-json-v1")
    parser.add_argument("--input", dest="input_path", help="offline JSON fixture path")
    parser.add_argument("--base-url", default=DEFAULT_API_URL, help="hh API endpoint URL")
    parser.add_argument("--max-pages", type=int, default=1, help="pages to fetch (bounded)")
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT_SECONDS,
        help="HTTP timeout in seconds (bounded)",
    )
    args = parser.parse_args(argv)
    try:
        validate_limits(args.max_pages, args.timeout)
        if args.input_path:
            payload = parse_json_text(read_text_file(args.input_path), args.input_path)
            jobs = parse_hh_payload(payload, base_url=HH_WEB_BASE)
        else:
            collected: List[Any] = []
            for page in range(args.max_pages):
                page_url = build_hh_page_url(args.base_url, page=page, per_page=PER_PAGE)
                text = fetch_text(page_url, args.timeout, ACCEPT)
                payload = parse_json_text(text, page_url)
                page_jobs = parse_hh_payload(payload, base_url=HH_WEB_BASE)
                collected.extend(page_jobs)
                raw_items = payload.get("items") if isinstance(payload, dict) else []
                total_pages = payload.get("pages") if isinstance(payload, dict) else None
                if not isinstance(raw_items, list) or len(raw_items) < PER_PAGE:
                    break
                if isinstance(total_pages, int) and page + 1 >= total_pages:
                    break
            jobs = sorted(dedupe_jobs(collected), key=lambda job: job["url"])
        sys.stdout.write(emit_jobs(jobs))
        return 0
    except (ParserError, ValueError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
