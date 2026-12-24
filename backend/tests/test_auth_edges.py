import hashlib
import hmac
import json
import logging
import time
from contextlib import contextmanager
from urllib.parse import urlencode

from fastapi.testclient import TestClient

from app.observability import JsonFormatter
from conftest import ALLOWED_USER_ID, BOT_TOKEN, make_init_data, make_test_app


DEFAULT_USER = {"id": ALLOWED_USER_ID, "first_name": "Test", "username": "tester"}


def _signed_init_data(
    *,
    bot_token: str = BOT_TOKEN,
    user: object = DEFAULT_USER,
    auth_date: int | None = None,
    extra: dict[str, str] | None = None,
    include_user: bool = True,
    include_hash: bool = True,
) -> str:
    params = {
        "auth_date": str(int(time.time() if auth_date is None else auth_date)),
        "query_id": "AAHdF6IQAAAAAN0XohDhrOrc",
    }
    if include_user:
        params["user"] = json.dumps(user, separators=(",", ":"))
    if extra:
        params.update(extra)
    if include_hash:
        data_check_string = "\n".join(
            f"{key}={value}" for key, value in sorted(params.items())
        )
        secret_key = hmac.new(
            b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256
        ).digest()
        params["hash"] = hmac.new(
            secret_key, data_check_string.encode("utf-8"), hashlib.sha256
        ).hexdigest()
    return urlencode(params)


class _JsonCaptureHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.setFormatter(JsonFormatter())
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(self.format(record))


@contextmanager
def _capture_json_logs():
    root = logging.getLogger()
    handler = _JsonCaptureHandler()
    root.addHandler(handler)
    try:
        yield handler
    finally:
        root.removeHandler(handler)


def test_auth_rejects_user_payload_not_object(strict_app):
    with TestClient(strict_app, raise_server_exceptions=False) as client:
        for bad_user in (["not", "an", "object"], "not-an-object", 42, None):
            payload = _signed_init_data(user=bad_user)
            response = client.get(
                "/api/v1/summary",
                headers={"X-Telegram-Init-Data": payload},
            )
            assert response.status_code == 401, (bad_user, response.text)


def test_auth_rejects_boolean_user_id(strict_client):
    for user_id in (True, False):
        payload = _signed_init_data(
            user={"id": user_id, "first_name": "Bool", "username": "bool_user"}
        )
        response = strict_client.get(
            "/api/v1/summary",
            headers={"X-Telegram-Init-Data": payload},
        )
        assert response.status_code == 401, (user_id, response.text)


def test_auth_rejects_non_positive_user_id(strict_client):
    for user_id in (0, -1, -42):
        payload = _signed_init_data(
            user={"id": user_id, "first_name": "NonPositive", "username": "nonpos"}
        )
        response = strict_client.get(
            "/api/v1/summary",
            headers={"X-Telegram-Init-Data": payload},
        )
        assert response.status_code == 401, (user_id, response.text)


def test_auth_accepts_extra_signed_fields(strict_client):
    valid = _signed_init_data(
        extra={
            "signature": "fake-signature-value",
            "chat_type": "private",
            "chat_instance": "123456",
        }
    )
    accepted = strict_client.get(
        "/api/v1/summary",
        headers={"X-Telegram-Init-Data": valid},
    )
    assert accepted.status_code == 200, accepted.text

    tampered = valid.replace("chat_type=private", "chat_type=group")
    assert tampered != valid
    rejected = strict_client.get(
        "/api/v1/summary",
        headers={"X-Telegram-Init-Data": tampered},
    )
    assert rejected.status_code == 401, rejected.text


def test_auth_rejects_future_auth_date_over_60s(strict_client):
    now = int(time.time())
    too_far_future = _signed_init_data(auth_date=now + 120)
    rejected = strict_client.get(
        "/api/v1/summary",
        headers={"X-Telegram-Init-Data": too_far_future},
    )
    assert rejected.status_code == 401, rejected.text

    slightly_future = _signed_init_data(auth_date=now + 30)
    accepted = strict_client.get(
        "/api/v1/summary",
        headers={"X-Telegram-Init-Data": slightly_future},
    )
    assert accepted.status_code == 200, accepted.text


def test_auth_rejects_missing_hash_and_user(strict_client):
    missing_hash = _signed_init_data(include_hash=False)
    no_hash_response = strict_client.get(
        "/api/v1/summary",
        headers={"X-Telegram-Init-Data": missing_hash},
    )
    assert no_hash_response.status_code == 401, no_hash_response.text

    missing_user = _signed_init_data(include_user=False)
    no_user_response = strict_client.get(
        "/api/v1/summary",
        headers={"X-Telegram-Init-Data": missing_user},
    )
    assert no_user_response.status_code == 401, no_user_response.text


def test_auth_failure_does_not_log_init_data(tmp_path):
    app = make_test_app(
        tmp_path,
        db_name="auth-failure-log.db",
        bot_token=BOT_TOKEN,
        allowed_telegram_ids=str(ALLOWED_USER_ID),
        dev_mode=False,
    )
    init_data = _signed_init_data(
        user={
            "id": ALLOWED_USER_ID,
            "first_name": "PII-Marker-Name",
            "username": "marker_user",
        },
        extra={"chat_type": "private"},
    )
    tampered = init_data.replace("chat_type=private", "chat_type=group")
    assert tampered != init_data

    with TestClient(app) as client:
        with _capture_json_logs() as handler:
            response = client.get(
                "/api/v1/summary",
                headers={"X-Telegram-Init-Data": tampered},
            )

    assert response.status_code == 401
    raw_logs = "\n".join(handler.lines)
    for secret in (
        tampered,
        init_data,
        BOT_TOKEN,
        "PII-Marker-Name",
        "marker_user",
        "WebAppData",
    ):
        assert secret not in raw_logs
    assert tampered not in response.text
    assert BOT_TOKEN not in response.text


def test_strict_mode_with_empty_bot_token_returns_401(tmp_path):
    app = make_test_app(
        tmp_path,
        db_name="empty-bot-token.db",
        bot_token="",
        allowed_telegram_ids=str(ALLOWED_USER_ID),
        dev_mode=False,
    )
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get(
            "/api/v1/summary",
            headers={"X-Telegram-Init-Data": make_init_data(bot_token="")},
        )
    assert response.status_code == 401, response.text
