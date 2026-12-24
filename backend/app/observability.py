from __future__ import annotations

import json
import logging
import re
import sys
import time
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

# ADR: docs/adr/0003-002-core-structured-logging.md
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
# Backwards-friendly alias for tests/helpers that prefer an explicit name.
request_id_ctx = request_id_var

_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._:\-]{1,128}$")
_SAFE_EXTRA_FIELDS = (
    "alert_type",
    "severity",
    "dedupe_key",
    "delivery_channel",
    "reason",
)


def get_request_id() -> str | None:
    return request_id_var.get()


# ADR: docs/adr/0003-002-core-structured-logging.md
def normalize_request_id(value: str | None) -> str:
    if value:
        candidate = value.strip()
        if _SAFE_REQUEST_ID.fullmatch(candidate):
            return candidate
    return str(uuid.uuid4())


def _header_value(scope: Scope, name: bytes) -> str | None:
    for key, value in scope.get("headers", []):
        if key.lower() == name:
            try:
                return value.decode("latin-1")
            except Exception:
                return None
    return None


def _timestamp(record: logging.LogRecord) -> str:
    try:
        return datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat().replace("+00:00", "Z")
    except Exception:
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _safe_user_id(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _record_field(record: logging.LogRecord, name: str, default: Any = None) -> Any:
    try:
        return getattr(record, name, default)
    except Exception:
        return default


# ADR: docs/adr/0003-002-core-structured-logging.md
class JsonFormatter(logging.Formatter):
    """Serialize access/application logs as a fixed, privacy-safe JSON object."""

    def format(self, record: logging.LogRecord) -> str:
        try:
            try:
                message = record.getMessage()
            except Exception:
                message = str(record.msg)
            event = _record_field(record, "event") or message
            request_id = _record_field(record, "request_id") or request_id_var.get()
            data: dict[str, Any] = {
                "timestamp": _timestamp(record),
                "level": record.levelname,
                "logger": record.name,
                "event": event,
                "request_id": request_id,
                "method": _record_field(record, "method"),
                "path": _record_field(record, "path"),
                "status": _record_field(record, "status"),
                "duration_ms": _record_field(record, "duration_ms"),
                "user_id": _safe_user_id(_record_field(record, "user_id")),
            }
            error_type = _record_field(record, "error_type")
            if error_type is not None:
                data["error_type"] = error_type
            for field in _SAFE_EXTRA_FIELDS:
                value = _record_field(record, field)
                if value is not None:
                    data[field] = value
            return json.dumps(data, ensure_ascii=False, default=str, separators=(",", ":"))
        except Exception:
            fallback = {
                "timestamp": _timestamp(record),
                "level": getattr(record, "levelname", "ERROR"),
                "logger": getattr(record, "name", "app.logging"),
                "event": "log_format_error",
                "request_id": None,
                "method": None,
                "path": None,
                "status": None,
                "duration_ms": None,
                "user_id": None,
            }
            return json.dumps(fallback, ensure_ascii=False, separators=(",", ":"))


# ADR: docs/adr/0003-002-core-structured-logging.md
class TextFormatter(logging.Formatter):
    """Human-readable formatter for local development."""

    def format(self, record: logging.LogRecord) -> str:
        try:
            event = _record_field(record, "event") or record.getMessage()
            parts = [
                _timestamp(record),
                record.levelname,
                record.name,
                str(event),
            ]
            fields = (
                ("request_id", _record_field(record, "request_id") or request_id_var.get()),
                ("method", _record_field(record, "method")),
                ("path", _record_field(record, "path")),
                ("status", _record_field(record, "status")),
                ("duration_ms", _record_field(record, "duration_ms")),
                ("user_id", _safe_user_id(_record_field(record, "user_id"))),
                ("error_type", _record_field(record, "error_type")),
            )
            for key, value in fields:
                if value is not None:
                    parts.append(f"{key}={value}")
            return " ".join(parts)
        except Exception:
            return f"{getattr(record, 'levelname', 'ERROR')} {getattr(record, 'name', 'app.logging')} log_format_error"


# ADR: docs/adr/0003-002-core-structured-logging.md
def configure_logging(settings: Any) -> None:
    """Configure application logging once, switching format/level per invocating app."""

    level_name = str(getattr(settings, "log_level", "INFO") or "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    log_format = str(getattr(settings, "log_format", "json") or "json").lower()
    formatter: logging.Formatter = TextFormatter() if log_format == "text" else JsonFormatter()

    root = logging.getLogger()
    root.setLevel(level)
    handler: logging.Handler | None = None
    for existing in root.handlers:
        if getattr(existing, "_jobsearch_app_handler", False):
            handler = existing
            break
    if handler is None:
        handler = logging.StreamHandler(sys.stdout)
        setattr(handler, "_jobsearch_app_handler", True)
        root.addHandler(handler)
    handler.setLevel(level)
    handler.setFormatter(formatter)
    # Keep third-party client/migration INFO chatter out of the application log stream.
    for noisy_logger in ("httpx", "httpcore", "alembic.runtime.migration"):
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)


# ADR: docs/adr/0003-002-core-structured-logging.md
class RequestIdMiddleware:
    """Accept or generate X-Request-ID, keep it in a contextvar, and echo it back."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = normalize_request_id(_header_value(scope, b"x-request-id"))
        token = request_id_var.set(request_id)

        async def send_with_request_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = [
                    (key, value)
                    for key, value in (message.get("headers") or [])
                    if key.lower() != b"x-request-id"
                ]
                headers.append((b"x-request-id", request_id.encode("latin-1")))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            request_id_var.reset(token)


# ADR: docs/adr/0003-002-core-structured-logging.md
class AccessLogMiddleware:
    """Emit one privacy-safe structured access-log line per HTTP request."""

    def __init__(self, app: ASGIApp, logger_name: str = "app.access") -> None:
        self.app = app
        self.logger = logging.getLogger(logger_name)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = time.perf_counter()
        status_code: int | None = None
        error_type: str | None = None

        async def send_wrapper(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        except Exception as exc:  # pragma: no cover - defensive path
            error_type = type(exc).__name__
            status_code = status_code or 500
            raise
        finally:
            try:
                duration_ms = round((time.perf_counter() - started) * 1000, 2)
                state = scope.get("state")
                state = state if isinstance(state, dict) else {}
                user_id = _safe_user_id(state.get("user_id"))
                status = status_code if status_code is not None else 500
                effective_error_type = error_type
                if effective_error_type is None and status >= 400:
                    effective_error_type = f"http_{status}"
                self.logger.info(
                    "request",
                    extra={
                        "event": "request",
                        "request_id": get_request_id(),
                        "method": scope.get("method"),
                        "path": scope.get("path"),
                        "status": status,
                        "duration_ms": duration_ms,
                        "user_id": user_id,
                        "error_type": effective_error_type,
                    },
                )
            except Exception:
                # Logging must never break request handling.
                pass
