from __future__ import annotations

import math
import re
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException, Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .auth import InitDataError, validate_init_data

DEFAULT_WINDOW_SECONDS = 60.0

_DECISION_PATH = re.compile(r"^/api/v1/approvals/[^/]+/decision/?$")
_ARTIFACT_EDIT_PATH = re.compile(r"^/api/v1/approvals/[^/]+/artifacts/[^/]+/edit/?$")
_SETTINGS_PATH = re.compile(r"^/api/v1/settings/?$")
_SSE_PATH = re.compile(r"^/api/v1/events/stream/?$")


# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    retry_after: int
    reset_at: int

    @property
    def headers(self) -> dict[str, str]:
        headers = {
            "X-RateLimit-Limit": str(self.limit),
            "X-RateLimit-Remaining": str(max(0, self.remaining)),
            "X-RateLimit-Reset": str(self.reset_at),
        }
        if not self.allowed:
            headers["Retry-After"] = str(max(1, self.retry_after))
        return headers


@dataclass
class _Bucket:
    tokens: float
    updated_at: float


# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
class RateLimiter:
    """In-process token buckets plus SSE concurrency counters with injectable clock."""

    def __init__(self, clock: Callable[[], float] | None = None) -> None:
        self.clock: Callable[[], float] = clock or time.time
        self._buckets: dict[str, _Bucket] = {}
        self._connections: dict[str, int] = {}
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()
            self._connections.clear()

    def consume(
        self,
        policy: str,
        identity: str,
        limit: int,
        window_seconds: float = DEFAULT_WINDOW_SECONDS,
        cost: float = 1.0,
    ) -> RateLimitResult:
        capacity = max(1, int(limit))
        window = max(float(window_seconds), 0.001)
        cost = min(max(float(cost), 0.001), float(capacity))
        now = float(self.clock())
        key = f"{policy}:{identity}"
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                bucket = _Bucket(tokens=float(capacity), updated_at=now)
                self._buckets[key] = bucket
            elapsed = max(0.0, now - bucket.updated_at)
            refill_rate = capacity / window
            bucket.tokens = min(float(capacity), bucket.tokens + elapsed * refill_rate)
            bucket.updated_at = now
            allowed = bucket.tokens + 1e-9 >= cost
            if allowed:
                bucket.tokens = max(0.0, bucket.tokens - cost)
            remaining = int(math.floor(bucket.tokens + 1e-9))
            if remaining <= 0:
                remaining = 0
            missing_to_full = max(0.0, float(capacity) - bucket.tokens)
            reset_at = int(math.ceil(now + missing_to_full / refill_rate))
            if allowed:
                retry_after = 0
            else:
                needed = max(0.0, cost - bucket.tokens)
                retry_after = max(1, int(math.ceil(needed / refill_rate)))
            return RateLimitResult(
                allowed=allowed,
                limit=capacity,
                remaining=remaining if allowed else 0,
                retry_after=retry_after,
                reset_at=reset_at,
            )

    def acquire_connection(self, identity: str, limit: int) -> RateLimitResult:
        capacity = max(1, int(limit))
        now = float(self.clock())
        with self._lock:
            current = self._connections.get(identity, 0)
            if current >= capacity:
                return RateLimitResult(
                    allowed=False,
                    limit=capacity,
                    remaining=0,
                    retry_after=1,
                    reset_at=int(math.ceil(now + 1.0)),
                )
            self._connections[identity] = current + 1
            return RateLimitResult(
                allowed=True,
                limit=capacity,
                remaining=max(0, capacity - current - 1),
                retry_after=0,
                reset_at=int(math.ceil(now + 1.0)),
            )

    def release_connection(self, identity: str) -> None:
        with self._lock:
            current = self._connections.get(identity, 0)
            if current <= 1:
                self._connections.pop(identity, None)
            else:
                self._connections[identity] = current - 1


# A descriptive alias for callers/tests that refer to the token bucket directly.
TokenBucketRateLimiter = RateLimiter


# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
def classify_policy(method: str, path: str) -> str:
    upper_method = method.upper()
    if _SSE_PATH.match(path) and upper_method == "GET":
        return "sse"
    if _DECISION_PATH.match(path) and upper_method == "POST":
        return "decisions"
    if _ARTIFACT_EDIT_PATH.match(path) and upper_method == "POST":
        return "artifact_edit"
    if _SETTINGS_PATH.match(path):
        return "settings"
    return "default"


def policy_limit(settings: Any, policy: str) -> int:
    limits = {
        "decisions": settings.rate_limit_decisions,
        "artifact_edit": settings.rate_limit_artifact_edit,
        "settings": settings.rate_limit_settings,
        "default": settings.rate_limit_default,
    }
    return int(limits.get(policy, settings.rate_limit_default))


def _header_value(scope: Scope, name: bytes) -> str | None:
    for key, value in scope.get("headers", []):
        if key.lower() == name:
            try:
                return value.decode("latin-1")
            except Exception:
                return None
    return None


def client_ip_from_scope(scope: Scope) -> str:
    client = scope.get("client")
    if client and len(client) >= 1 and client[0]:
        return str(client[0])
    return "unknown"


def client_ip_from_request(request: Request) -> str:
    if request.client and request.client.host:
        return str(request.client.host)
    return "unknown"


# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
def resolve_identity(scope: Scope, settings: Any) -> str:
    init_data = _header_value(scope, b"x-telegram-init-data")
    if init_data:
        try:
            user = validate_init_data(
                init_data,
                settings.bot_token,
                settings.init_data_ttl_seconds,
            )
        except InitDataError:
            user = None
        if user is not None:
            allowed = settings.allowed_ids
            if (allowed and user.id in allowed) or (not allowed and settings.dev_mode):
                return f"user:{user.id}"
    elif settings.dev_mode:
        return f"user:{settings.dev_user_id}"
    return f"ip:{client_ip_from_scope(scope)}"


def _with_headers(message: Message, headers: dict[str, str]) -> Message:
    if message["type"] != "http.response.start":
        return message
    existing = list(message.get("headers") or [])
    present = {key.lower() for key, _ in existing}
    for key, value in headers.items():
        encoded_key = key.lower().encode("latin-1")
        # Preserve rate-limit headers set by a more specific downstream policy
        # (for example auth_fail returning 429 before the default policy wrapper).
        if encoded_key in present:
            continue
        existing.append((encoded_key, str(value).encode("latin-1")))
    return {**message, "headers": existing}


# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
class RateLimitMiddleware:
    """Apply per-policy limits to /api/v1/* requests, excluding health probes."""

    def __init__(self, app: ASGIApp, limiter: RateLimiter, settings: Any) -> None:
        self.app = app
        self.limiter = limiter
        self.settings = settings

    def _state(self, scope: Scope) -> tuple[RateLimiter, Any]:
        app = scope.get("app")
        state = getattr(app, "state", None)
        limiter = getattr(state, "rate_limiter", None) or self.limiter
        settings = getattr(state, "settings", None) or self.settings
        return limiter, settings

    async def _reject(self, scope: Scope, receive: Receive, send: Send, result: RateLimitResult) -> None:
        response = JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded"},
            headers=result.headers,
        )
        await response(scope, receive, send)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = str(scope.get("path", ""))
        if path != "/api/v1" and not path.startswith("/api/v1/"):
            await self.app(scope, receive, send)
            return

        method = str(scope.get("method", "GET"))
        policy = classify_policy(method, path)
        limiter, settings = self._state(scope)
        identity = resolve_identity(scope, settings)

        if policy == "sse":
            result = limiter.acquire_connection(
                identity, settings.rate_limit_sse_connections
            )
            if not result.allowed:
                await self._reject(scope, receive, send, result)
                return
            try:
                async def send_with_sse_headers(message: Message) -> None:
                    await send(_with_headers(message, result.headers))

                await self.app(scope, receive, send_with_sse_headers)
            finally:
                limiter.release_connection(identity)
            return

        result = limiter.consume(
            policy,
            identity,
            policy_limit(settings, policy),
            DEFAULT_WINDOW_SECONDS,
        )
        if not result.allowed:
            await self._reject(scope, receive, send, result)
            return

        async def send_with_headers(message: Message) -> None:
            await send(_with_headers(message, result.headers))

        await self.app(scope, receive, send_with_headers)


# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
def enforce_auth_failure_limit(request: Request) -> None:
    """Count a 401/403 auth failure per client IP and reject with 429 when exhausted."""

    limiter: RateLimiter | None = getattr(request.app.state, "rate_limiter", None)
    if limiter is None:
        return
    settings = request.app.state.settings
    result = limiter.consume(
        "auth_fail",
        f"ip:{client_ip_from_request(request)}",
        int(settings.rate_limit_auth_fail),
        DEFAULT_WINDOW_SECONDS,
    )
    if not result.allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many authentication failures",
            headers=result.headers,
        )
