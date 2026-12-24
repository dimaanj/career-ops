import asyncio
import json
import logging

import httpx
import pytest


FAKE_TOKEN = "e2e-bot-token"
BASE_URL = "https://telegram.invalid"


def _import_client():
    from app.modules.telegram import HttpTelegramBotApi, TelegramBotApiError

    return HttpTelegramBotApi, TelegramBotApiError


def test_send_message_posts_to_bot_api_with_token_path_and_payload():
    HttpTelegramBotApi, _ = _import_client()
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 1}})

    api = HttpTelegramBotApi(
        FAKE_TOKEN,
        base_url=BASE_URL,
        timeout=5.0,
        transport=httpx.MockTransport(handler),
    )
    reply_markup = {
        "inline_keyboard": [
            [{"text": "Open", "web_app": {"url": "https://app.example.test"}}]
        ]
    }

    asyncio.run(api.send_message(42, "Hello from test", reply_markup=reply_markup))

    assert len(captured) == 1
    request = captured[0]
    assert request.method == "POST"
    assert request.url.scheme == "https"
    assert request.url.host == "telegram.invalid"
    assert request.url.path == f"/bot{FAKE_TOKEN}/sendMessage"
    assert request.headers["content-type"].startswith("application/json")
    assert json.loads(request.content) == {
        "chat_id": 42,
        "text": "Hello from test",
        "reply_markup": reply_markup,
    }


def test_get_updates_passes_offset_timeout_and_allowed_updates():
    HttpTelegramBotApi, _ = _import_client()
    captured: list[httpx.Request] = []
    updates = [{"update_id": 100, "message": {"message_id": 1, "text": "/start"}}]

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json={"ok": True, "result": updates})

    api = HttpTelegramBotApi(
        FAKE_TOKEN,
        base_url=BASE_URL,
        timeout=5.0,
        transport=httpx.MockTransport(handler),
    )

    result = asyncio.run(api.get_updates(offset=100, timeout=25))

    assert result == updates
    request = captured[-1]
    assert request.method == "POST"
    assert request.url.path == f"/bot{FAKE_TOKEN}/getUpdates"
    payload = json.loads(request.content)
    assert payload["offset"] == 100
    assert payload["timeout"] == 25
    assert payload["allowed_updates"] == ["message"]

    asyncio.run(api.get_updates(offset=None, timeout=5))
    payload_without_offset = json.loads(captured[-1].content)
    assert "offset" not in payload_without_offset
    assert payload_without_offset["timeout"] == 5
    assert payload_without_offset["allowed_updates"] == ["message"]


def test_send_message_raises_on_api_ok_false_without_leaking_token(caplog):
    HttpTelegramBotApi, TelegramBotApiError = _import_client()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "ok": False,
                "error_code": 400,
                "description": "Bad Request: chat not found",
            },
        )

    api = HttpTelegramBotApi(
        FAKE_TOKEN,
        base_url=BASE_URL,
        timeout=5.0,
        transport=httpx.MockTransport(handler),
    )

    with caplog.at_level(logging.INFO):
        with pytest.raises(TelegramBotApiError) as excinfo:
            asyncio.run(api.send_message(42, "Hello"))

    exc = excinfo.value
    assert exc.error_code == 400
    assert FAKE_TOKEN not in str(exc)
    assert FAKE_TOKEN not in repr(exc)
    for record in caplog.records:
        assert FAKE_TOKEN not in record.getMessage()
        assert FAKE_TOKEN not in repr(record.__dict__)


@pytest.mark.parametrize("status_code", [401, 500])
@pytest.mark.parametrize("method", ["send_message", "get_updates"])
def test_http_error_raises_typed_error_without_token(status_code, method, caplog):
    HttpTelegramBotApi, TelegramBotApiError = _import_client()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code,
            json={"ok": False, "description": "Upstream error"},
        )

    api = HttpTelegramBotApi(
        FAKE_TOKEN,
        base_url=BASE_URL,
        timeout=5.0,
        transport=httpx.MockTransport(handler),
    )

    with caplog.at_level(logging.INFO):
        with pytest.raises(TelegramBotApiError) as excinfo:
            if method == "send_message":
                asyncio.run(api.send_message(42, "Hello"))
            else:
                asyncio.run(api.get_updates(offset=None, timeout=5))

    exc = excinfo.value
    assert exc.status_code == status_code
    assert FAKE_TOKEN not in str(exc)
    assert FAKE_TOKEN not in repr(exc)
    for record in caplog.records:
        assert FAKE_TOKEN not in record.getMessage()
        assert FAKE_TOKEN not in repr(record.__dict__)
