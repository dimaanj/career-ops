#!/usr/bin/env bash
set -euo pipefail

# ADR: docs/adr/0019-004-local-tunnel-cloudflared.md
BACKEND_URL="${BACKEND_URL:-http://127.0.0.1:8000}"
CLOUDFLARED_BIN="${CLOUDFLARED_BIN:-cloudflared}"
HEALTH_TIMEOUT_SECONDS="${HEALTH_TIMEOUT_SECONDS:-30}"

TUNNEL_PID=""
TMP_DIR=""
URL=""

cleanup() {
  if [ -n "$TUNNEL_PID" ] && kill -0 "$TUNNEL_PID" 2>/dev/null; then
    kill "$TUNNEL_PID" 2>/dev/null || true
    wait "$TUNNEL_PID" 2>/dev/null || true
  fi
  if [ -n "$TMP_DIR" ] && [ -d "$TMP_DIR" ]; then
    rm -rf "$TMP_DIR"
  fi
}

die() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

case "$HEALTH_TIMEOUT_SECONDS" in
  ''|*[!0-9]*)
    die "HEALTH_TIMEOUT_SECONDS must be a positive integer (got: $HEALTH_TIMEOUT_SECONDS)."
    ;;
esac
if [ "$HEALTH_TIMEOUT_SECONDS" -le 0 ]; then
  die "HEALTH_TIMEOUT_SECONDS must be a positive integer (got: $HEALTH_TIMEOUT_SECONDS)."
fi

case "$BACKEND_URL" in
  http://*|https://*) ;;
  *) die "BACKEND_URL must start with http:// or https:// (got: $BACKEND_URL)." ;;
esac

if ! command -v "$CLOUDFLARED_BIN" >/dev/null 2>&1; then
  printf 'ERROR: cloudflared binary not found: %s\n' "$CLOUDFLARED_BIN" >&2
  printf 'Install cloudflared: https://developers.cloudflare.com/tunnel/downloads/\n' >&2
  exit 1
fi

if ! command -v curl >/dev/null 2>&1; then
  die "curl is required to check the tunnel health endpoint."
fi

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/dev-tunnel.XXXXXX")"
TUNNEL_LOG="$TMP_DIR/cloudflared.log"

"$CLOUDFLARED_BIN" tunnel --url "$BACKEND_URL" >"$TUNNEL_LOG" 2>&1 &
TUNNEL_PID=$!

URL_PATTERN='https://[A-Za-z0-9-]+\.trycloudflare\.com'
SECONDS=0
while true; do
  URL="$(grep -Eo "$URL_PATTERN" "$TUNNEL_LOG" 2>/dev/null | head -n 1 || true)"
  if [ -n "$URL" ]; then
    break
  fi
  if ! kill -0 "$TUNNEL_PID" 2>/dev/null; then
    printf 'ERROR: cloudflared exited before it printed a trycloudflare.com URL.\n' >&2
    tail -n 20 "$TUNNEL_LOG" >&2 || true
    exit 1
  fi
  if [ "$SECONDS" -ge "$HEALTH_TIMEOUT_SECONDS" ]; then
    printf 'ERROR: timed out after %ss waiting for a trycloudflare.com URL.\n' \
      "$HEALTH_TIMEOUT_SECONDS" >&2
    tail -n 20 "$TUNNEL_LOG" >&2 || true
    exit 1
  fi
  sleep 0.2
done

HEALTH_URL="${URL}/healthz"
SECONDS=0
HEALTH_STATUS=""
while true; do
  if ! kill -0 "$TUNNEL_PID" 2>/dev/null; then
    printf 'ERROR: cloudflared exited while waiting for %s.\n' "$HEALTH_URL" >&2
    tail -n 20 "$TUNNEL_LOG" >&2 || true
    exit 1
  fi
  HEALTH_STATUS="$(
    curl --silent --output /dev/null --write-out '%{http_code}' --max-time 5 \
      "$HEALTH_URL" || true
  )"
  if [ "$HEALTH_STATUS" = "200" ]; then
    break
  fi
  if [ "$SECONDS" -ge "$HEALTH_TIMEOUT_SECONDS" ]; then
    printf 'ERROR: %s did not return HTTP 200 within %ss (last status: %s).\n' \
      "$HEALTH_URL" "$HEALTH_TIMEOUT_SECONDS" "${HEALTH_STATUS:-none}" >&2
    printf 'Start the backend first: cd backend && uv run uvicorn app.main:app --port 8000\n' >&2
    exit 1
  fi
  sleep 1
done

printf '\nHTTPS URL: %s\n' "$URL"
printf 'BotFather: open @BotFather, run /setmenubutton, then paste %s\n' "$URL"
printf 'Set this value in local backend/.env:\n'
printf 'APP_BASE_URL=%s\n' "$URL"
printf '\nQuick Tunnel limits:\n'
printf -- '- The URL changes when you restart the tunnel. Run /setmenubutton again.\n'
printf -- '- Quick Tunnel does not support SSE. The Mini App uses the polling fallback (<=15 s).\n'
printf -- '- The URL has no uptime guarantee and stops when this process stops.\n'
printf '\nKeep this process running. Press Ctrl-C to stop the tunnel.\n'

TUNNEL_STATUS=0
wait "$TUNNEL_PID" || TUNNEL_STATUS=$?
exit "$TUNNEL_STATUS"
