import time

from conftest import ALLOWED_USER_ID, BOT_TOKEN, make_init_data


def test_healthz_needs_no_auth(strict_client):
    response = strict_client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_missing_init_data_is_rejected(strict_client):
    response = strict_client.get("/api/v1/summary")
    assert response.status_code == 401


def test_valid_init_data_is_accepted(strict_client, auth_headers):
    response = strict_client.get("/api/v1/summary", headers=auth_headers)
    assert response.status_code == 200
    assert "counts" in response.json()


def test_wrong_bot_token_is_rejected(strict_client):
    headers = {"X-Telegram-Init-Data": make_init_data(bot_token="other-token")}
    response = strict_client.get("/api/v1/summary", headers=headers)
    assert response.status_code == 401


def test_expired_init_data_is_rejected(strict_client):
    headers = {"X-Telegram-Init-Data": make_init_data(auth_date=int(time.time()) - 7200)}
    response = strict_client.get("/api/v1/summary", headers=headers)
    assert response.status_code == 401


def test_user_outside_allowlist_is_forbidden(strict_client):
    headers = {"X-Telegram-Init-Data": make_init_data(user_id=ALLOWED_USER_ID + 1)}
    response = strict_client.get("/api/v1/summary", headers=headers)
    assert response.status_code == 403


def test_dev_mode_allows_demo_user(client):
    response = client.get("/api/v1/summary")
    assert response.status_code == 200


def test_sse_requires_auth(strict_client):
    response = strict_client.get("/api/v1/events/stream")
    assert response.status_code == 401


def test_init_data_with_allowed_token_not_required_in_dev(client):
    headers = {"X-Telegram-Init-Data": make_init_data(bot_token=BOT_TOKEN)}
    # In dev mode invalid initData is still rejected.
    bad = client.get("/api/v1/summary", headers={"X-Telegram-Init-Data": "bad"})
    assert bad.status_code == 401
    ok = client.get("/api/v1/summary", headers=headers)
    assert ok.status_code == 200
