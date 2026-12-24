#!/usr/bin/env bash
set -euo pipefail

# ADR: docs/adr/0019-004-local-tunnel-cloudflared.md
BASE_URL="${1:-${BASE_URL:-http://127.0.0.1:8000}}"
BASE_URL="${BASE_URL%/}"
EXPECT_STRICT_AUTH="${EXPECT_STRICT_AUTH:-true}"

TMP_DIR=""
HTTP_STATUS=""
BODY_FILE=""
HEADER_FILE=""

cleanup() {
  if [ -n "$TMP_DIR" ] && [ -d "$TMP_DIR" ]; then
    rm -rf "$TMP_DIR"
  fi
}

fail() {
  printf 'FAIL: %s\n' "$*" >&2
  exit 1
}

pass() {
  printf 'OK: %s\n' "$*"
}

fetch() {
  local url="$1"
  local name="$2"
  HTTP_STATUS="$(
    curl --silent --show-error \
      --output "$TMP_DIR/$name.body" \
      --dump-header "$TMP_DIR/$name.headers" \
      --write-out '%{http_code}' \
      --max-time 10 \
      "$url" || true
  )"
  HTTP_STATUS="${HTTP_STATUS:-000}"
  BODY_FILE="$TMP_DIR/$name.body"
  HEADER_FILE="$TMP_DIR/$name.headers"
}

trap cleanup EXIT

if ! command -v curl >/dev/null 2>&1; then
  fail "curl is required to run the smoke checks."
fi

case "$BASE_URL" in
  http://*|https://*) ;;
  *) fail "BASE_URL must start with http:// or https:// (got: ${BASE_URL})." ;;
esac

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/telegram-smoke.XXXXXX")"

fetch "${BASE_URL}/healthz" healthz
if [ "$HTTP_STATUS" != "200" ]; then
  fail "/healthz returned HTTP ${HTTP_STATUS}, expected 200."
fi
if ! grep -Eq '"status"[[:space:]]*:[[:space:]]*"ok"' "$BODY_FILE"; then
  fail '/healthz response does not contain JSON {"status":"ok"}.'
fi
pass "/healthz returned HTTP 200 with JSON status ok."

fetch "${BASE_URL}/" index
if [ "$HTTP_STATUS" != "200" ]; then
  fail "/ returned HTTP ${HTTP_STATUS}, expected 200."
fi
if ! grep -Fq '<title>Job Search Mini App</title>' "$BODY_FILE"; then
  fail '/ does not contain <title>Job Search Mini App</title>.'
fi
pass "/ returned HTTP 200 with the Mini App title."
if ! grep -Fq 'telegram-web-app.js' "$BODY_FILE"; then
  fail '/ does not load telegram-web-app.js.'
fi
pass "/ loads telegram-web-app.js."

CSP_HEADER="$(grep -Fi 'content-security-policy:' "$HEADER_FILE" | head -n 1 || true)"
if [ -z "$CSP_HEADER" ]; then
  fail '/ is missing the Content-Security-Policy header.'
fi
if ! printf '%s' "$CSP_HEADER" | grep -Fq 'https://telegram.org'; then
  fail 'Content-Security-Policy does not allow https://telegram.org.'
fi
if printf '%s' "$CSP_HEADER" | grep -Fiq 'unsafe-eval'; then
  fail 'Content-Security-Policy must not contain unsafe-eval.'
fi
pass "Content-Security-Policy allows https://telegram.org and has no unsafe-eval."

if ! grep -Fiq 'x-content-type-options: nosniff' "$HEADER_FILE"; then
  fail '/ is missing X-Content-Type-Options: nosniff.'
fi
pass "/ sends X-Content-Type-Options: nosniff."

if ! grep -Eiq '^[[:space:]]*referrer-policy:[[:space:]]*[^[:space:]]' "$HEADER_FILE"; then
  fail '/ is missing the Referrer-Policy header.'
fi
pass "/ sends the Referrer-Policy header."

case "$BASE_URL" in
  https://*)
    if ! grep -Eiq '^[[:space:]]*strict-transport-security:[[:space:]]*max-age=' "$HEADER_FILE"; then
      fail '/ over https is missing Strict-Transport-Security (HSTS) with max-age.'
    fi
    pass "/ over https sends HSTS."
    ;;
esac

STRICT_MODE="$(printf '%s' "$EXPECT_STRICT_AUTH" | tr '[:upper:]' '[:lower:]')"
case "$STRICT_MODE" in
  true|1|yes)
    fetch "${BASE_URL}/api/v1/summary" summary
    if [ "$HTTP_STATUS" != "401" ]; then
      fail "/api/v1/summary without initData returned HTTP ${HTTP_STATUS}, expected 401."
    fi
    pass "/api/v1/summary without initData returned HTTP 401 (strict auth)."
    ;;
  false|0|no)
    pass "Strict auth check skipped (EXPECT_STRICT_AUTH=${EXPECT_STRICT_AUTH})."
    ;;
  *)
    fail "EXPECT_STRICT_AUTH must be true or false (got: ${EXPECT_STRICT_AUTH})."
    ;;
esac

printf '\nSmoke checks passed for %s.\n' "$BASE_URL"
printf 'Next: complete the manual iOS/Android/Desktop checklist in docs/TELEGRAM_SETUP.md (T418, pending user).\n'
