#!/usr/bin/env python3
"""Pure stdlib helpers for KZ local parsers (jobs-json-v1)."""
from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from typing import Any, Dict, Iterable, List, Mapping, Optional, Pattern, Sequence, Tuple, Union
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

# ADR: docs/adr/0013-007-kz-canonical-url-dedup.md
TRACKING_PARAMS = frozenset({"ref", "from", "hhtmfrom", "trk", "click_id"})
TRACKING_PREFIXES = ("utm_",)

# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
DEFAULT_TITLE_POSITIVE = (
    "typescript",
    "react",
    "next",
    "node",
    "nestjs",
    "fullstack",
    "frontend",
    "backend",
)
DEFAULT_TITLE_NEGATIVE = (
    "word:intern",
    "word:interns",
    "word:internship",
    "стажировка",
    "word:sales",
    "1c",
    "bitrix",
)

MAX_PAGES_HARD_CAP = 3
DEFAULT_TIMEOUT_SECONDS = 10.0
MAX_TIMEOUT_SECONDS = 60.0
MAX_RESPONSE_BYTES = 2_000_000

# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
BLOCKED_HTML_MARKERS = (
    "attention required",
    "just a moment",
    "enable javascript",
    "g-recaptcha",
    "h-captcha",
    "cf-chl",
    "cloudflare ray id",
    "captcha",
)


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
class ParserError(Exception):
    """Raised when a source cannot be parsed safely or reliably."""


def _clean_text(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())


def _is_tracking_param(name: str) -> bool:
    lowered = name.lower()
    return lowered.startswith(TRACKING_PREFIXES) or lowered in TRACKING_PARAMS


# ADR: docs/adr/0013-007-kz-canonical-url-dedup.md
def canonicalize_url(raw_url: str, base_url: str = "") -> str:
    if not isinstance(raw_url, str):
        raise ValueError("URL must be a string")
    candidate = raw_url.strip()
    if not candidate:
        raise ValueError("URL is empty")
    if base_url:
        candidate = urljoin(base_url.strip(), candidate)
    parts = urlsplit(candidate)
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https"):
        raise ValueError(f"unsupported URL scheme: {scheme or 'missing'}")
    if parts.username is not None or parts.password is not None:
        raise ValueError("URL must not contain credentials")
    host = parts.hostname
    if not host:
        raise ValueError("URL is missing a host")
    host = host.lower()
    try:
        port = parts.port
    except ValueError as exc:
        raise ValueError(f"invalid URL port: {exc}") from exc
    default_port = (scheme == "http" and port == 80) or (scheme == "https" and port == 443)
    netloc = host if (port is None or default_port) else f"{host}:{port}"
    path = parts.path or "/"
    if path != "/":
        path = path.rstrip("/") or "/"
    query_pairs = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not _is_tracking_param(key)
    ]
    query_pairs.sort(key=lambda item: (item[0], item[1]))
    query = urlencode(query_pairs, doseq=True)
    return urlunsplit((scheme, netloc, path, query, ""))


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def normalize_job(raw: Any, source: Optional[str] = None, base_url: str = "") -> Dict[str, Any]:
    if not isinstance(raw, Mapping):
        raise ValueError("job must be a JSON object")
    title = _clean_text(raw.get("title") or raw.get("name"))
    if not title:
        raise ValueError("job missing required 'title'")
    raw_url = (
        raw.get("url")
        or raw.get("message_url")
        or raw.get("job_url")
        or raw.get("alternate_url")
    )
    if not raw_url:
        raise ValueError("job missing required 'url'")
    job: Dict[str, Any] = {"title": title, "url": canonicalize_url(raw_url, base_url=base_url)}
    for field in ("company", "location"):
        value = _clean_text(raw.get(field))
        if value:
            job[field] = value
    posted_at = _clean_text(raw.get("postedAt") or raw.get("posted_at") or raw.get("published_at"))
    if posted_at:
        job["postedAt"] = posted_at
    description = _clean_text(raw.get("description"))
    if description:
        job["description"] = description
    channel = _clean_text(raw.get("channel"))
    if channel:
        job["channel"] = channel
    message_url = raw.get("message_url")
    if message_url:
        try:
            job["message_url"] = canonicalize_url(message_url, base_url=base_url)
        except ValueError:
            if not raw.get("url"):
                raise
    resolved_source = source if isinstance(source, str) and source.strip() else _clean_text(raw.get("source"))
    if resolved_source:
        job["source"] = resolved_source
    return job


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def normalize_jobs(raw_jobs: Any, source: Optional[str] = None, base_url: str = "") -> List[Dict[str, Any]]:
    if not isinstance(raw_jobs, (list, tuple)):
        raise ParserError("jobs payload must be a list")
    jobs: List[Dict[str, Any]] = []
    for index, raw in enumerate(raw_jobs):
        try:
            jobs.append(normalize_job(raw, source=source, base_url=base_url))
        except ValueError as exc:
            raise ParserError(f"invalid job #{index + 1}: {exc}") from exc
    return jobs


# ADR: docs/adr/0013-007-kz-canonical-url-dedup.md
def dedupe_jobs(jobs: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    result: List[Dict[str, Any]] = []
    for job in jobs:
        if not isinstance(job, Mapping):
            continue
        raw_url = job.get("url")
        key: Optional[str] = None
        if isinstance(raw_url, str) and raw_url.strip():
            try:
                key = canonicalize_url(raw_url)
            except ValueError:
                key = None
        if key is None:
            company = str(job.get("company", "")).strip().lower()
            title = str(job.get("title", "")).strip().lower()
            key = f"{company}|{title}"
        if key in seen:
            continue
        seen.add(key)
        result.append(dict(job))
    return result


def _keyword_matches(title_lower: str, keyword: str) -> bool:
    term = str(keyword).strip().lower()
    if not term:
        return False
    if term.startswith("word:"):
        word = term[5:].strip()
        if not word:
            return False
        pattern = r"(?<![0-9a-zа-яё_])" + re.escape(word) + r"(?![0-9a-zа-яё_])"
        return re.search(pattern, title_lower) is not None
    return term in title_lower


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def matches_title(
    title: str,
    positive: Optional[Sequence[str]] = None,
    negative: Optional[Sequence[str]] = None,
) -> bool:
    text = title.lower() if isinstance(title, str) else ""
    positive_terms = DEFAULT_TITLE_POSITIVE if positive is None else positive
    negative_terms = DEFAULT_TITLE_NEGATIVE if negative is None else negative
    if any(_keyword_matches(text, keyword) for keyword in negative_terms):
        return False
    return any(_keyword_matches(text, keyword) for keyword in positive_terms)


def filter_jobs_by_title(
    jobs: Iterable[Mapping[str, Any]],
    positive: Optional[Sequence[str]] = None,
    negative: Optional[Sequence[str]] = None,
) -> List[Dict[str, Any]]:
    kept: List[Dict[str, Any]] = []
    for job in jobs:
        if isinstance(job, Mapping) and matches_title(
            str(job.get("title", "")), positive=positive, negative=negative
        ):
            kept.append(dict(job))
    return kept


def is_remote_job(job: Mapping[str, Any]) -> bool:
    if not isinstance(job, Mapping):
        return False
    if job.get("remote") is True:
        return True
    parts = [str(job.get(field, "")) for field in ("location", "title", "description")]
    haystack = " ".join(parts).lower()
    return any(marker in haystack for marker in ("удалён", "удален", "дистанц", "remote"))


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def prepare_jobs(
    raw_jobs: Any,
    source: Optional[str] = None,
    base_url: str = "",
    positive: Optional[Sequence[str]] = None,
    negative: Optional[Sequence[str]] = None,
    remote_only: bool = False,
) -> List[Dict[str, Any]]:
    if not isinstance(raw_jobs, (list, tuple)):
        raise ParserError("jobs payload must be a list")
    items = [item for item in raw_jobs if isinstance(item, Mapping)]
    if remote_only:
        items = [item for item in items if is_remote_job(item)]
    if positive is not None or negative is not None:
        items = filter_jobs_by_title(items, positive=positive, negative=negative)
    jobs = normalize_jobs(items, source=source, base_url=base_url)
    jobs = dedupe_jobs(jobs)
    jobs.sort(key=lambda job: job["url"])
    return jobs


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def emit_jobs(jobs: Sequence[Mapping[str, Any]]) -> str:
    if not isinstance(jobs, (list, tuple)):
        raise ParserError("jobs output must be a list")
    return json.dumps(list(jobs), ensure_ascii=False, indent=2, sort_keys=True) + "\n"


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def build_hh_page_url(base_url: str, page: int, per_page: int = 20) -> str:
    if not isinstance(base_url, str) or not base_url.strip():
        raise ValueError("base URL is empty")
    if page < 0:
        raise ValueError("page must be >= 0")
    parts = urlsplit(base_url.strip())
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        raise ValueError("base URL must be an absolute http(s) URL")
    safe_per_page = max(1, min(int(per_page), 20))
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query.update(
        {
            "area": "40",
            "host": "hh.kz",
            "per_page": str(safe_per_page),
            "page": str(int(page)),
        }
    )
    new_query = urlencode(sorted(query.items()))
    return urlunsplit((parts.scheme, parts.netloc, parts.path or "/", new_query, ""))


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def build_paged_url(base_url: str, page: int, param: str = "page") -> str:
    if not isinstance(base_url, str) or not base_url.strip():
        raise ValueError("base URL is empty")
    if page < 1:
        raise ValueError("page must be >= 1")
    parts = urlsplit(base_url.strip())
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        raise ValueError("base URL must be an absolute http(s) URL")
    query = parse_qsl(parts.query, keep_blank_values=True)
    if page > 1:
        query = [(key, value) for key, value in query if key != param]
        query.append((param, str(page)))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), ""))


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def parse_hh_payload(payload: Any, base_url: str = "https://hh.kz") -> List[Dict[str, Any]]:
    if not isinstance(payload, Mapping):
        raise ParserError("hh.kz response must be a JSON object")
    errors = payload.get("errors")
    if errors:
        first = errors[0] if isinstance(errors, list) and errors else {}
        error_type = str(first.get("type", "")) if isinstance(first, Mapping) else ""
        error_value = str(first.get("value", "")) if isinstance(first, Mapping) else ""
        detail = " ".join(part for part in (error_type, error_value) if part) or "unknown error"
        if "captcha" in detail.lower():
            raise ParserError("hh.kz returned a captcha challenge; refusing to bypass it")
        raise ParserError(f"hh.kz returned an API error: {detail}")
    items = payload.get("items")
    if not isinstance(items, list):
        raise ParserError("hh.kz response is missing required 'items' list")
    raw_jobs: List[Dict[str, Any]] = []
    for index, item in enumerate(items):
        if not isinstance(item, Mapping):
            raise ParserError(f"hh.kz item #{index + 1} is not an object")
        title = _clean_text(item.get("name"))
        url = item.get("alternate_url")
        if not isinstance(url, str) or not url.strip():
            item_id = item.get("id")
            if item_id is None or not str(item_id).strip():
                raise ParserError(f"hh.kz item #{index + 1} has no alternate_url or id")
            url = urljoin(base_url.rstrip("/") + "/", f"vacancy/{str(item_id).strip()}")
        area = item.get("area")
        location = _clean_text(area.get("name")) if isinstance(area, Mapping) else ""
        employer = item.get("employer")
        company = _clean_text(employer.get("name")) if isinstance(employer, Mapping) else ""
        snippet = item.get("snippet")
        description = ""
        if isinstance(snippet, Mapping):
            description = _clean_text(snippet.get("requirement")) or _clean_text(
                snippet.get("responsibility")
            )
        raw: Dict[str, Any] = {
            "title": title,
            "url": url,
            "company": company,
            "location": location,
        }
        published_at = _clean_text(item.get("published_at"))
        if published_at:
            raw["postedAt"] = published_at
        if description:
            raw["description"] = description
        raw_jobs.append(raw)
    return prepare_jobs(raw_jobs, source="hh.kz", base_url=base_url)


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def parse_telegram_feed_payload(payload: Any) -> List[Dict[str, Any]]:
    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, Mapping):
        if "items" in payload:
            items = payload["items"]
        elif "jobs" in payload:
            items = payload["jobs"]
        else:
            raise ParserError("telegram feed must be an array or an object with 'items'/'jobs'")
    else:
        raise ParserError("telegram feed must be an array or an object with 'items'/'jobs'")
    if not isinstance(items, list):
        raise ParserError("telegram feed 'items' must be a list")
    return prepare_jobs(items, source="telegram")


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def ensure_not_blocked_html(html: str) -> None:
    if not isinstance(html, str):
        raise ParserError("HTML input must be text")
    lowered = html.lower()
    if any(marker in lowered for marker in BLOCKED_HTML_MARKERS):
        raise ParserError("source returned a captcha/blocked page; refusing to bypass it")


class _Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag: str, attrs: Optional[Mapping[str, str]] = None, parent: Any = None) -> None:
        self.tag = tag
        self.attrs = dict(attrs or {})
        self.children: List[Any] = []
        self.parent = parent


class _TreeParser(HTMLParser):
    VOID_TAGS = frozenset(
        {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
    )

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _Node("document")
        self.stack = [self.root]

    def handle_starttag(self, tag: str, attrs: Sequence[Tuple[str, Optional[str]]]) -> None:
        lowered = tag.lower()
        node = _Node(lowered, {key: value or "" for key, value in attrs}, self.stack[-1])
        self.stack[-1].children.append(node)
        if lowered not in self.VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: Sequence[Tuple[str, Optional[str]]]) -> None:
        lowered = tag.lower()
        node = _Node(lowered, {key: value or "" for key, value in attrs}, self.stack[-1])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag: str) -> None:
        lowered = tag.lower()
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == lowered:
                del self.stack[index:]
                break

    def handle_data(self, data: str) -> None:
        if data:
            self.stack[-1].children.append(data)


def _node_text(node: Any) -> str:
    if isinstance(node, str):
        return node
    parts: List[str] = []
    for child in node.children:
        parts.append(_node_text(child))
    return _clean_text(" ".join(parts))


def _iter_nodes(node: Any) -> Iterable[_Node]:
    if not isinstance(node, _Node):
        return
    yield node
    for child in node.children:
        if isinstance(child, _Node):
            yield from _iter_nodes(child)


def _has_class(node: _Node, needles: Sequence[str]) -> bool:
    classes = str(node.attrs.get("class", "")).lower()
    return any(needle in classes for needle in needles)


def _find_card(anchor: _Node) -> _Node:
    node = anchor.parent
    while isinstance(node, _Node) and node.tag != "document":
        if node.tag in ("article", "li") or _has_class(node, ("card", "vacancy", "job", "item")):
            return node
        node = node.parent
    return anchor.parent if isinstance(anchor.parent, _Node) else anchor


def _find_text_by_class(node: _Node, needles: Sequence[str]) -> str:
    for candidate in _iter_nodes(node):
        if candidate is node:
            continue
        if _has_class(candidate, needles):
            text = _node_text(candidate)
            if text:
                return text
    return ""


def _find_posted_at(card: _Node) -> str:
    for candidate in _iter_nodes(card):
        if candidate.tag == "time":
            value = _clean_text(candidate.attrs.get("datetime"))
            if value:
                return value
        for key in ("data-posted-at", "data-date"):
            value = _clean_text(candidate.attrs.get(key))
            if value:
                return value
    return ""


def _parse_remote_flag(value: str) -> bool:
    return str(value).strip().lower() in ("true", "1", "yes")


def _link_matches_link_pattern(href: str, link_pattern: Pattern[str]) -> bool:
    if not href:
        return False
    parts = urlsplit(href.strip())
    if parts.scheme and parts.scheme.lower() not in ("http", "https"):
        return False
    return link_pattern.search(parts.path) is not None


# ADR: docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
def parse_vacancy_cards(
    html: str,
    source: str,
    link_pattern: Union[Pattern[str], str],
) -> List[Dict[str, Any]]:
    ensure_not_blocked_html(html)
    pattern = re.compile(link_pattern) if isinstance(link_pattern, str) else link_pattern
    parser = _TreeParser()
    parser.feed(html)
    parser.close()
    raw_jobs: List[Dict[str, Any]] = []
    for node in _iter_nodes(parser.root):
        if node.tag != "a":
            continue
        href = node.attrs.get("href", "")
        if not _link_matches_link_pattern(href, pattern):
            continue
        card = _find_card(node)
        title = (
            _node_text(node)
            or _clean_text(node.attrs.get("title"))
            or _clean_text(node.attrs.get("aria-label"))
        )
        if not title:
            title = _find_text_by_class(card, ("title", "heading", "name"))
        if not title:
            continue
        company = (
            _clean_text(card.attrs.get("data-company"))
            or _clean_text(node.attrs.get("data-company"))
            or _find_text_by_class(card, ("company", "employer"))
        )
        location = (
            _clean_text(card.attrs.get("data-location"))
            or _clean_text(node.attrs.get("data-location"))
            or _find_text_by_class(card, ("location", "city", "region", "geo"))
        )
        posted_at = _find_posted_at(card)
        remote = _parse_remote_flag(card.attrs.get("data-remote", "")) or is_remote_job(
            {"title": title, "location": location}
        )
        raw: Dict[str, Any] = {
            "title": title,
            "url": href,
            "company": company,
            "location": location,
            "remote": remote,
        }
        if posted_at:
            raw["postedAt"] = posted_at
        raw_jobs.append(raw)
    if not raw_jobs:
        raise ParserError(f"{source}: no vacancy links found in HTML (unexpected structure or blocked page)")
    return raw_jobs
