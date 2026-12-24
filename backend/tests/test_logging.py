import json
import logging
import uuid
from contextlib import contextmanager

from fastapi.testclient import TestClient

from app.observability import JsonFormatter
from conftest import (
    ALLOWED_USER_ID,
    BOT_TOKEN,
    make_init_data,
    make_test_app,
)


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


def _request_logs(handler: _JsonCaptureHandler) -> list[dict]:
    records = [json.loads(line) for line in handler.lines]
    return [
        record
        for record in records
        if record.get("event") == "request"
    ]


def test_access_log_has_request_id_fields_and_no_secrets(tmp_path):
    app = make_test_app(
        tmp_path,
        db_name="logging.db",
        bot_token=BOT_TOKEN,
        allowed_telegram_ids=str(ALLOWED_USER_ID),
        dev_mode=False,
    )
    init_data = make_init_data()
    email = "anna.smagulova@kolesa.group"
    headers = {
        "X-Request-ID": "test-123",
        "X-Telegram-Init-Data": init_data,
        "Authorization": f"Bearer {BOT_TOKEN}-secret",
    }

    with TestClient(app) as client:
        with _capture_json_logs() as handler:
            response = client.get(
                f"/api/v1/vacancies/1?email={email}",
                headers=headers,
            )
        assert response.status_code == 200

    assert response.headers["x-request-id"] == "test-123"
    assert response.json()["contacts"][0]["email"] == email

    request_logs = [
        record
        for record in _request_logs(handler)
        if record.get("path") == "/api/v1/vacancies/1"
    ]
    assert len(request_logs) == 1
    log = request_logs[0]
    assert log["request_id"] == "test-123"
    assert log["method"] == "GET"
    assert log["path"] == "/api/v1/vacancies/1"
    assert log["status"] == 200
    assert isinstance(log["duration_ms"], (int, float))
    assert log["duration_ms"] >= 0
    assert log["user_id"] == ALLOWED_USER_ID
    assert "timestamp" in log

    raw = "\n".join(handler.lines)
    assert init_data not in raw
    assert email not in raw
    assert BOT_TOKEN not in raw
    assert f"{BOT_TOKEN}-secret" not in raw
    assert "WebAppData" not in raw


def test_generated_request_id_is_returned_and_logged(tmp_path):
    app = make_test_app(tmp_path, db_name="generated_id.db")

    with TestClient(app) as client:
        with _capture_json_logs() as handler:
            response = client.get("/api/v1/summary")
        assert response.status_code == 200

    generated = response.headers["x-request-id"]
    assert generated
    uuid.UUID(generated)

    request_logs = [
        record
        for record in _request_logs(handler)
        if record.get("path") == "/api/v1/summary"
    ]
    assert len(request_logs) == 1
    assert request_logs[0]["request_id"] == generated
    assert request_logs[0]["status"] == 200


def test_unsafe_incoming_request_id_is_replaced(tmp_path):
    app = make_test_app(tmp_path, db_name="unsafe_id.db")

    with TestClient(app) as client:
        response = client.get(
            "/api/v1/summary",
            headers={"X-Request-ID": "bad id with spaces"},
        )

    assert response.status_code == 200
    generated = response.headers["x-request-id"]
    assert generated != "bad id with spaces"
    uuid.UUID(generated)


def test_json_formatter_handles_non_serializable_values_without_crashing():
    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="app.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="request",
        args=(),
        exc_info=None,
    )
    record.event = "request"
    record.request_id = "test-123"
    record.method = "GET"
    record.path = "/api/v1/summary"
    record.status = 200
    record.duration_ms = object()
    record.user_id = object()
    record.email = "secret@example.com"

    output = formatter.format(record)
    parsed = json.loads(output)
    assert parsed["request_id"] == "test-123"
    assert parsed["event"] == "request"
    assert isinstance(parsed["duration_ms"], str)
    assert parsed["user_id"] is None
    assert "email" not in parsed
    assert "secret@example.com" not in output


def test_json_formatter_falls_back_when_string_conversion_fails():
    class Exploding:
        def __str__(self) -> str:
            raise RuntimeError("cannot serialize")

    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="app.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg=Exploding(),
        args=(),
        exc_info=None,
    )
    record.event = "request"
    record.request_id = "test-456"
    record.method = "GET"
    record.path = "/api/v1/summary"
    record.status = 200
    record.duration_ms = Exploding()
    record.user_id = 1

    output = formatter.format(record)
    parsed = json.loads(output)
    assert parsed["event"] == "log_format_error"
    assert parsed["level"] == "INFO"
