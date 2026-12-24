from fastapi.testclient import TestClient

from conftest import make_init_data, make_test_app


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
EXPECTED_HSTS = "max-age=31536000; includeSubDomains"


def _assert_base_headers(headers) -> None:
    assert headers.get("content-security-policy") == EXPECTED_CSP
    assert headers.get("x-content-type-options") == "nosniff"
    assert headers.get("referrer-policy") == "no-referrer"
    assert headers.get("x-robots-tag") == "noindex, nofollow"
    assert "x-frame-options" not in headers


def _lower_headers(headers: dict[str, str]) -> dict[str, str]:
    return {key.lower(): value for key, value in headers.items()}


def test_security_headers_present_on_api_response(strict_client, auth_headers):
    response = strict_client.get("/api/v1/summary", headers=auth_headers)

    assert response.status_code == 200
    _assert_base_headers(response.headers)
    assert "strict-transport-security" not in response.headers


def test_security_headers_present_on_auth_error(strict_client):
    missing = strict_client.get("/api/v1/summary")
    assert missing.status_code == 401
    _assert_base_headers(missing.headers)
    assert "strict-transport-security" not in missing.headers

    foreign = strict_client.get(
        "/api/v1/summary",
        headers={"X-Telegram-Init-Data": make_init_data(user_id=999)},
    )
    assert foreign.status_code == 403
    _assert_base_headers(foreign.headers)
    assert "strict-transport-security" not in foreign.headers


def test_security_headers_present_on_healthz(strict_client):
    response = strict_client.get("/healthz")

    assert response.status_code == 200
    _assert_base_headers(response.headers)
    assert "strict-transport-security" not in response.headers


def test_hsts_only_over_https(tmp_path):
    app = make_test_app(tmp_path, db_name="hsts.db", migrate=False, seed_demo=False)

    with TestClient(app, base_url="http://testserver") as plain_client:
        plain = plain_client.get("/healthz")
        assert plain.status_code == 200
        assert "strict-transport-security" not in plain.headers

        proxied_https = plain_client.get(
            "/healthz",
            headers={"X-Forwarded-Proto": "https"},
        )
        assert proxied_https.headers.get("strict-transport-security") == EXPECTED_HSTS

        proxied_https_upper = plain_client.get(
            "/healthz",
            headers={"X-Forwarded-Proto": "HTTPS"},
        )
        assert proxied_https_upper.headers.get("strict-transport-security") == EXPECTED_HSTS

        proxied_http = plain_client.get(
            "/healthz",
            headers={"X-Forwarded-Proto": "http"},
        )
        assert "strict-transport-security" not in proxied_http.headers

    with TestClient(app, base_url="https://testserver") as https_client:
        direct_https = https_client.get("/healthz")
        assert direct_https.status_code == 200
        assert direct_https.headers.get("strict-transport-security") == EXPECTED_HSTS
        _assert_base_headers(direct_https.headers)


def test_security_headers_preserve_request_id(strict_client, auth_headers):
    headers = {**auth_headers, "X-Request-ID": "req-004-keep"}
    response = strict_client.get("/api/v1/summary", headers=headers)

    assert response.status_code == 200
    _assert_base_headers(response.headers)
    assert response.headers["x-request-id"] == "req-004-keep"


def test_security_headers_skip_swagger_docs(tmp_path):
    app = make_test_app(tmp_path, db_name="swagger-headers.db", migrate=False, seed_demo=False)

    with TestClient(app) as client:
        for path in ("/docs", "/redoc", "/openapi.json"):
            response = client.get(path)
            assert response.status_code == 200, path
            assert "content-security-policy" not in response.headers, path
            assert response.headers.get("x-content-type-options") == "nosniff"
            assert response.headers.get("referrer-policy") == "no-referrer"
            assert response.headers.get("x-robots-tag") == "noindex, nofollow"
            assert "x-frame-options" not in response.headers


def test_csp_has_no_unsafe_eval_and_allows_telegram_script():
    from app.security_headers import build_security_headers

    plain = _lower_headers(build_security_headers(is_https=False))
    csp = plain["content-security-policy"]
    assert csp == EXPECTED_CSP
    assert "unsafe-eval" not in csp
    assert "script-src 'self' https://telegram.org" in csp
    assert "https://web.telegram.org" in csp
    assert "x-frame-options" not in plain
    assert "strict-transport-security" not in plain

    https_headers = _lower_headers(build_security_headers(is_https=True))
    assert https_headers["strict-transport-security"] == EXPECTED_HSTS
    assert https_headers["content-security-policy"] == EXPECTED_CSP
