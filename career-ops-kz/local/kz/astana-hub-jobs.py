#!/usr/bin/env python3
"""Astana Hub local parser: --input HTML fixture or bounded public fetch."""
from __future__ import annotations

import argparse
import re
import sys
from typing import Any, Dict, List, Optional, Sequence

from kz_http import fetch_text, read_text_file, validate_limits
from kz_jobs import (
    DEFAULT_TIMEOUT_SECONDS,
    ParserError,
    build_paged_url,
    emit_jobs,
    parse_vacancy_cards,
    prepare_jobs,
)

# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
DEFAULT_BASE_URL = "https://astanahub.com/ru/vacancy"
SOURCE = "astanahub"
LINK_PATTERN = re.compile(r"/(?:[a-z]{2}/)?vacancy/[^/?#]+")
ACCEPT = "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8"


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Fetch Astana Hub vacancies as jobs-json-v1")
    parser.add_argument("--input", dest="input_path", help="offline HTML fixture path")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="vacancies page URL")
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
        raw_jobs: List[Dict[str, Any]] = []
        if args.input_path:
            html = read_text_file(args.input_path)
            raw_jobs = parse_vacancy_cards(
                html,
                source=SOURCE,
                link_pattern=LINK_PATTERN,
            )
        else:
            for page in range(1, args.max_pages + 1):
                page_url = build_paged_url(args.base_url, page)
                html = fetch_text(page_url, args.timeout, ACCEPT)
                try:
                    page_jobs = parse_vacancy_cards(
                        html,
                        source=SOURCE,
                        link_pattern=LINK_PATTERN,
                    )
                except ParserError as exc:
                    if page > 1 and "no vacancy links" in str(exc):
                        break
                    raise
                raw_jobs.extend(page_jobs)
        jobs = prepare_jobs(raw_jobs, source=SOURCE, base_url=args.base_url)
        sys.stdout.write(emit_jobs(jobs))
        return 0
    except (ParserError, ValueError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
