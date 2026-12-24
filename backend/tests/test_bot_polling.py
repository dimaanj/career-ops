import asyncio
import logging


class FakeBotApi:
    def __init__(self, batches) -> None:
        self._batches = list(batches)
        self.get_updates_calls: list[dict] = []
        self.send_attempts: list[dict] = []
        self.sent: list[dict] = []
        self.fail_send_remaining = 0

    async def get_updates(self, *, offset, timeout):
        self.get_updates_calls.append({"offset": offset, "timeout": timeout})
        if not self._batches:
            raise asyncio.CancelledError
        item = self._batches.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item

    async def send_message(self, chat_id, text, *, reply_markup=None):
        attempt = {"chat_id": chat_id, "text": text, "reply_markup": reply_markup}
        self.send_attempts.append(attempt)
        if self.fail_send_remaining > 0:
            self.fail_send_remaining -= 1
            raise RuntimeError("telegram send failed")
        self.sent.append(attempt)


class FakeHandler:
    def __init__(self, replies=None, *, raise_for_update_ids=()) -> None:
        self.replies = dict(replies or {})
        self.raise_for_update_ids = set(raise_for_update_ids)
        self.calls: list[dict] = []

    def handle_update(self, update):
        self.calls.append(update)
        update_id = update.get("update_id")
        if update_id in self.raise_for_update_ids:
            raise RuntimeError("handler failed")
        return self.replies.get(update_id)


class _NoStatusProvider:
    def get_status(self):
        raise AssertionError("status provider must not be called")


def _import_polling():
    from app.modules.telegram import OutgoingMessage, poll_once, run_polling

    return OutgoingMessage, poll_once, run_polling


def _import_telegram():
    import app.modules.telegram as telegram

    return telegram


def _outgoing(chat_id: int, text: str, reply_markup=None):
    OutgoingMessage, _, _ = _import_polling()
    return OutgoingMessage(chat_id=chat_id, text=text, reply_markup=reply_markup)


def _message_update(
    update_id: int,
    *,
    text: str = "/start",
    user_id: int = 42,
    chat_id: int = 42,
    chat_type: str = "private",
) -> dict:
    return {
        "update_id": update_id,
        "message": {
            "message_id": update_id,
            "from": {"id": user_id, "is_bot": False, "first_name": "Test"},
            "chat": {"id": chat_id, "type": chat_type},
            "date": 1_700_000_000,
            "text": text,
        },
    }


def _api_error():
    from app.modules.telegram import TelegramBotApiError

    try:
        return TelegramBotApiError(
            "temporary telegram failure",
            status_code=502,
            error_code=502,
        )
    except TypeError:
        return TelegramBotApiError("temporary telegram failure")


def _logged_events(caplog) -> list[str | None]:
    return [getattr(record, "event", None) for record in caplog.records]


def test_poll_once_dispatches_update_and_advances_offset():
    _, poll_once, _ = _import_polling()
    update = _message_update(100)
    api = FakeBotApi([[update]])
    handler = FakeHandler({100: _outgoing(42, "reply")})

    new_offset = asyncio.run(poll_once(api, handler, offset=None, timeout=25))

    assert new_offset == 101
    assert api.get_updates_calls == [{"offset": None, "timeout": 25}]
    assert handler.calls == [update]
    assert api.sent == [{"chat_id": 42, "text": "reply", "reply_markup": None}]


def test_polling_advances_offset_after_batch():
    _, _, run_polling = _import_polling()
    batch = [_message_update(10), _message_update(11)]
    api = FakeBotApi([batch])
    handler = FakeHandler(
        {
            10: _outgoing(42, "one"),
            11: _outgoing(42, "two"),
        }
    )
    sleeps: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    asyncio.run(run_polling(api, handler, timeout=25, retry_delay=7.0, sleep=fake_sleep))

    assert api.get_updates_calls == [
        {"offset": None, "timeout": 25},
        {"offset": 12, "timeout": 25},
    ]
    assert [message["text"] for message in api.sent] == ["one", "two"]
    assert sleeps == []


def test_polling_skips_non_message_and_malformed_updates(caplog):
    telegram = _import_telegram()
    _, poll_once, _ = _import_polling()
    handler = telegram.BotCommandHandler(
        allowed_user_ids=[42],
        app_base_url="https://app.example.test",
        status_provider=_NoStatusProvider(),
    )
    batch = [
        {"update_id": 10, "edited_message": {"message_id": 1, "text": "edited"}},
        {"update_id": 11, "message": {"message_id": 2}},
        {"update_id": 12, "message": "not-a-mapping"},
        _message_update(13, text="/start"),
    ]
    api = FakeBotApi([batch])

    with caplog.at_level(logging.INFO):
        new_offset = asyncio.run(poll_once(api, handler, offset=None, timeout=25))

    assert new_offset == 14
    assert len(api.sent) == 1
    assert api.sent[0]["chat_id"] == 42
    assert "web_app" in str(api.sent[0]["reply_markup"])
    assert "bot.update_failed" not in _logged_events(caplog)


def test_polling_survives_api_error_and_retries(caplog):
    _, _, run_polling = _import_polling()
    api = FakeBotApi([_api_error()])
    handler = FakeHandler()
    sleeps: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    with caplog.at_level(logging.INFO):
        asyncio.run(
            run_polling(api, handler, timeout=10, retry_delay=3.5, sleep=fake_sleep)
        )

    assert len(api.get_updates_calls) == 2
    assert sleeps == [3.5]
    events = _logged_events(caplog)
    assert "bot.polling_failed" in events


def test_polling_survives_handler_and_send_errors(caplog):
    _, _, run_polling = _import_polling()
    updates = [
        _message_update(20),
        _message_update(21),
        _message_update(22),
    ]
    api = FakeBotApi([updates])
    api.fail_send_remaining = 1
    handler = FakeHandler(
        {
            21: _outgoing(42, "will-fail-send"),
            22: _outgoing(42, "delivered"),
        },
        raise_for_update_ids={20},
    )
    sleeps: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    with caplog.at_level(logging.INFO):
        asyncio.run(
            run_polling(api, handler, timeout=10, retry_delay=1.0, sleep=fake_sleep)
        )

    assert [update["update_id"] for update in handler.calls] == [20, 21, 22]
    assert len(api.send_attempts) == 2
    assert [message["text"] for message in api.sent] == ["delivered"]
    assert api.get_updates_calls[1]["offset"] == 23
    events = _logged_events(caplog)
    assert "bot.update_failed" in events
    assert "bot.send_failed" in events
    assert sleeps == []


def test_polling_stops_cleanly_on_cancel(caplog):
    _, _, run_polling = _import_polling()
    api = FakeBotApi([asyncio.CancelledError()])
    handler = FakeHandler()
    sleeps: list[float] = []

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    with caplog.at_level(logging.INFO):
        result = asyncio.run(
            run_polling(api, handler, timeout=10, retry_delay=1.0, sleep=fake_sleep)
        )

    assert result is None
    assert len(api.get_updates_calls) == 1
    assert sleeps == []
    assert "bot.polling_failed" not in _logged_events(caplog)
