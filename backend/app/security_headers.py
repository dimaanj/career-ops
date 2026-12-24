from starlette.types import ASGIApp, Message, Receive, Scope, Send

CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self' https://telegram.org; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "frame-ancestors 'self' https://web.telegram.org https://*.telegram.org; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "object-src 'none'"
)
HSTS_VALUE = "max-age=31536000; includeSubDomains"
EXEMPT_CSP_PATHS = frozenset({"/docs", "/redoc", "/openapi.json"})

# ADR: docs/adr/0015-004-security-headers.md
BASE_SECURITY_HEADERS: dict[str, str] = {
    "Content-Security-Policy": CSP_POLICY,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Robots-Tag": "noindex, nofollow",
}


# ADR: docs/adr/0015-004-security-headers.md
def build_security_headers(*, is_https: bool) -> dict[str, str]:
    """Return the exact security headers for the request transport."""

    headers = dict(BASE_SECURITY_HEADERS)
    if is_https:
        headers["Strict-Transport-Security"] = HSTS_VALUE
    return headers


def _header_value(scope: Scope, name: bytes) -> str | None:
    for key, value in scope.get("headers", []):
        if key.lower() == name:
            return value.decode("latin-1")
    return None


def _is_https(scope: Scope) -> bool:
    if scope.get("scheme") == "https":
        return True
    forwarded_proto = _header_value(scope, b"x-forwarded-proto")
    return (
        forwarded_proto is not None
        and forwarded_proto.split(",", 1)[0].strip().lower() == "https"
    )


# ADR: docs/adr/0015-004-security-headers.md
class SecurityHeadersMiddleware:
    """ASGI middleware that attaches security headers to every HTTP response."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        exempt_csp_paths: frozenset[str] = EXEMPT_CSP_PATHS,
    ) -> None:
        self.app = app
        self.exempt_csp_paths = exempt_csp_paths

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = build_security_headers(is_https=_is_https(scope))
        exempt_csp = scope.get("path") in self.exempt_csp_paths
        encoded_headers = [
            (key.lower().encode("latin-1"), value.encode("latin-1"))
            for key, value in headers.items()
            if not (exempt_csp and key.lower() == "content-security-policy")
        ]
        managed_names = {key.lower().encode("latin-1") for key in headers}
        managed_names.add(b"content-security-policy")

        async def send_with_security_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                existing = [
                    (key, value)
                    for key, value in (message.get("headers") or [])
                    if key.lower() not in managed_names
                ]
                message = {
                    **message,
                    "headers": [*existing, *encoded_headers],
                }
            await send(message)

        await self.app(scope, receive, send_with_security_headers)
