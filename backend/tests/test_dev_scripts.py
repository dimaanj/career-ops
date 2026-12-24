import json
import os
import subprocess
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


REPO_ROOT = Path(__file__).resolve().parents[2]
DEV_TUNNEL_SCRIPT = REPO_ROOT / "scripts" / "dev-tunnel.sh"
SMOKE_SCRIPT = REPO_ROOT / "scripts" / "telegram_smoke.sh"

EXPECTED_CSP = (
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

CLOUDFLARED_STUB = """#!/usr/bin/env bash
printf '%s\\n' "$*" > "${FAKE_CLOUDFLARED_ARGS:?}"
printf 'INF |  |  https://fake-tunnel-004.trycloudflare.com  |\\n' >&2
sleep 2
exit 0
"""

CURL_STUB = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "${FAKE_CURL_LOG:?}"
target=""
for arg in "$@"; do
  case "$arg" in
    http://*|https://*) target="$arg" ;;
  esac
done
if [ -n "${target}" ]; then
  printf '%s\\n' "${target}" >> "${FAKE_CURL_URLS:?}"
fi
for arg in "$@"; do
  case "$arg" in
    *%{http_code}*) printf '200'; exit 0 ;;
  esac
done
printf '{"status":"ok"}\\n'
exit 0
"""


def _write_executable(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    path.chmod(0o755)
    return path


def _run_script(script: Path, *, env: dict[str, str], args=(), timeout: float = 20.0):
    assert script.exists(), f"expected script to exist: {script}"
    assert os.access(script, os.X_OK), f"expected executable script: {script}"
    return subprocess.run(
        [str(script), *args],
        env=env,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _clean_env(*keys: str) -> dict[str, str]:
    env = os.environ.copy()
    for key in keys:
        env.pop(key, None)
    return env


def test_dev_tunnel_script_requires_cloudflared(tmp_path):
    env = _clean_env("CLOUDFLARED_BIN", "BACKEND_URL", "HEALTH_TIMEOUT_SECONDS")
    env["CLOUDFLARED_BIN"] = str(tmp_path / "missing-bin" / "cloudflared")
    env["BACKEND_URL"] = "http://127.0.0.1:8123"
    env["HEALTH_TIMEOUT_SECONDS"] = "2"

    result = _run_script(DEV_TUNNEL_SCRIPT, env=env, timeout=10.0)
    output = result.stdout + result.stderr

    assert result.returncode != 0
    assert "https://developers.cloudflare.com/tunnel/downloads/" in output
    assert "cloudflared" in output.lower()


def test_dev_tunnel_script_prints_url_and_checks_health(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    _write_executable(bin_dir / "cloudflared", CLOUDFLARED_STUB)
    _write_executable(bin_dir / "curl", CURL_STUB)

    args_log = tmp_path / "cloudflared.args"
    curl_log = tmp_path / "curl.log"
    curl_urls = tmp_path / "curl.urls"
    env = _clean_env(
        "CLOUDFLARED_BIN",
        "BACKEND_URL",
        "HEALTH_TIMEOUT_SECONDS",
        "FAKE_CLOUDFLARED_ARGS",
        "FAKE_CURL_LOG",
        "FAKE_CURL_URLS",
    )
    env["PATH"] = f"{bin_dir}:{env['PATH']}"
    env["CLOUDFLARED_BIN"] = "cloudflared"
    env["BACKEND_URL"] = "http://127.0.0.1:8123"
    env["HEALTH_TIMEOUT_SECONDS"] = "5"
    env["FAKE_CLOUDFLARED_ARGS"] = str(args_log)
    env["FAKE_CURL_LOG"] = str(curl_log)
    env["FAKE_CURL_URLS"] = str(curl_urls)

    result = _run_script(DEV_TUNNEL_SCRIPT, env=env, timeout=20.0)
    output = result.stdout + result.stderr

    assert result.returncode == 0, output
    assert "https://fake-tunnel-004.trycloudflare.com" in output
    assert "/setmenubutton" in output
    assert "APP_BASE_URL" in output
    assert args_log.exists()
    cloudflared_args = args_log.read_text(encoding="utf-8")
    assert "tunnel" in cloudflared_args
    assert "--url" in cloudflared_args
    assert "http://127.0.0.1:8123" in cloudflared_args
    assert curl_log.exists()
    assert (
        "https://fake-tunnel-004.trycloudflare.com/healthz"
        in curl_log.read_text(encoding="utf-8")
    )


class _StubState:
    def __init__(
        self,
        *,
        include_telegram_script: bool = True,
        strict_status: int = 401,
    ) -> None:
        self.include_telegram_script = include_telegram_script
        self.strict_status = strict_status
        self.paths: list[str] = []


def _make_stub_handler(state: _StubState):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _respond(self, *, include_body: bool) -> None:
            path = urlparse(self.path).path
            state.paths.append(path)
            if path == "/healthz":
                status = 200
                body = b'{"status":"ok"}'
                content_type = "application/json"
            elif path == "/":
                script_tag = (
                    '<script src="https://telegram.org/js/telegram-web-app.js"></script>'
                    if state.include_telegram_script
                    else ""
                )
                status = 200
                body = (
                    "<!doctype html><html><head>"
                    "<title>Job Search Mini App</title>"
                    f"{script_tag}"
                    "</head><body><div id=\"root\"></div></body></html>"
                ).encode("utf-8")
                content_type = "text/html; charset=utf-8"
            elif path == "/api/v1/summary":
                status = state.strict_status
                payload = (
                    {"detail": "Missing initData"}
                    if status == 401
                    else {"counts": {}}
                )
                body = json.dumps(payload).encode("utf-8")
                content_type = "application/json"
            else:
                status = 404
                body = b"not found"
                content_type = "text/plain"

            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Content-Security-Policy", EXPECTED_CSP)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Robots-Tag", "noindex, nofollow")
            self.end_headers()
            if include_body:
                self.wfile.write(body)

        def do_GET(self):
            self._respond(include_body=True)

        def do_HEAD(self):
            self._respond(include_body=False)

    return Handler


@contextmanager
def _stub_server(state: _StubState):
    server = ThreadingHTTPServer(("127.0.0.1", 0), _make_stub_handler(state))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5.0)


def test_smoke_script_passes_against_strict_stub():
    state = _StubState()
    with _stub_server(state) as base_url:
        env = _clean_env("BASE_URL", "EXPECT_STRICT_AUTH")
        env["EXPECT_STRICT_AUTH"] = "true"
        result = _run_script(SMOKE_SCRIPT, env=env, args=(base_url,))

    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    assert "/healthz" in state.paths
    assert "/" in state.paths
    assert "/api/v1/summary" in state.paths


def test_smoke_script_fails_when_telegram_script_missing():
    state = _StubState(include_telegram_script=False)
    with _stub_server(state) as base_url:
        env = _clean_env("BASE_URL", "EXPECT_STRICT_AUTH")
        env["BASE_URL"] = base_url
        env["EXPECT_STRICT_AUTH"] = "true"
        result = _run_script(SMOKE_SCRIPT, env=env)

    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "telegram-web-app.js" in output


def test_smoke_script_fails_on_non_401_strict_api():
    state = _StubState(strict_status=200)
    with _stub_server(state) as base_url:
        env = _clean_env("BASE_URL", "EXPECT_STRICT_AUTH")
        env["BASE_URL"] = base_url
        env["EXPECT_STRICT_AUTH"] = "true"
        result = _run_script(SMOKE_SCRIPT, env=env)

    output = result.stdout + result.stderr
    assert result.returncode != 0
    assert "401" in output
