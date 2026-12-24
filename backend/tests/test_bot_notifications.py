import asyncio
import json
import logging

from sqlalchemy import select

from app.config import Settings
from app.models import Contact, Event, Vacancy
from conftest import make_test_app


ADMIN_CHAT_ID = "999"
APP_BASE_URL = "https://app.example.test"


class FakeBotApi:
    def __init__(self) -> None:
        self.sent: list[dict] = []

    async def send_message(self, chat_id, text, *, reply_markup=None):
        self.sent.append(
            {"chat_id": chat_id, "text": text, "reply_markup": reply_markup}
        )

    async def get_updates(self, *, offset, timeout):
        return []


def _watcher(
    session_factory,
    api,
    *,
    enabled: bool = True,
    admin_chat_id: str = ADMIN_CHAT_ID,
    app_base_url: str = APP_BASE_URL,
):
    from app.modules.telegram import ApprovalNotificationWatcher

    return ApprovalNotificationWatcher(
        session_factory,
        api,
        enabled=enabled,
        admin_chat_id=admin_chat_id,
        app_base_url=app_base_url,
    )


def _insert_event(
    session_factory,
    *,
    event_type: str,
    message: str,
    payload: dict | None = None,
) -> int:
    with session_factory() as db:
        event = Event(
            type=event_type,
            message=message,
            payload=payload or {},
        )
        db.add(event)
        db.commit()
        return event.id


def _events(caplog) -> list[str | None]:
    return [getattr(record, "event", None) for record in caplog.records]


def _assert_web_app_button(sent: dict, *, expected_url: str = APP_BASE_URL) -> None:
    markup = sent["reply_markup"]
    assert isinstance(markup, dict), markup
    rows = markup.get("inline_keyboard")
    assert isinstance(rows, list) and rows, markup
    buttons = [button for row in rows for button in row]
    assert len(buttons) == 1, buttons
    assert buttons[0].get("web_app") == {"url": expected_url}


def test_notifications_disabled_by_default_sends_nothing(tmp_path, caplog):
    assert Settings().telegram_notify_approvals is False

    app = make_test_app(tmp_path, db_name="notify-disabled.db", seed_demo=False)
    api = FakeBotApi()
    watcher = _watcher(app.state.session_factory, api, enabled=False)
    watcher.initialize()
    _insert_event(
        app.state.session_factory,
        event_type="approval.created",
        message="PII secret message",
        payload={"approval_id": 1},
    )

    with caplog.at_level(logging.INFO):
        asyncio.run(watcher.poll_once())

    assert api.sent == []
    assert "bot.notification_skipped" in _events(caplog)


def test_notifications_enabled_sends_pii_free_message_to_admin_chat(
    tmp_path, caplog
):
    app = make_test_app(tmp_path, db_name="notify-enabled.db")
    api = FakeBotApi()
    watcher = _watcher(app.state.session_factory, api, enabled=True)
    watcher.initialize()

    secret_email = "secret.contact@example.test"
    secret_name = "Secret Contact Name"
    secret_company = "Secret Company LLC"
    _insert_event(
        app.state.session_factory,
        event_type="approval.created",
        message=f"Approval for {secret_email} {secret_name} at {secret_company}",
        payload={
            "approval_id": 1,
            "email": secret_email,
            "contact_name": secret_name,
            "company": secret_company,
        },
    )

    with caplog.at_level(logging.INFO):
        asyncio.run(watcher.poll_once())

    assert len(api.sent) == 1
    sent = api.sent[0]
    assert sent["chat_id"] == int(ADMIN_CHAT_ID)
    assert "approval.created" in sent["text"]
    _assert_web_app_button(sent)

    serialized = json.dumps(sent, ensure_ascii=False)
    assert secret_email not in serialized
    assert secret_name not in serialized
    assert secret_company not in serialized

    with app.state.session_factory() as db:
        contacts = db.scalars(select(Contact)).all()
        vacancies = db.scalars(select(Vacancy)).all()
    for contact in contacts:
        for value in (
            contact.name,
            contact.email,
            contact.telegram,
            contact.linkedin_url,
        ):
            if value:
                assert value not in sent["text"]
    for vacancy in vacancies:
        for value in (vacancy.title, vacancy.company, vacancy.url):
            assert value not in sent["text"]
    assert "bot.notification_sent" in _events(caplog)
    log_text = caplog.text + "\n".join(
        str(record.__dict__) for record in caplog.records
    )
    assert secret_email not in log_text
    assert secret_name not in log_text


def test_notifications_do_not_resend_and_skip_old_events(tmp_path):
    app = make_test_app(tmp_path, db_name="notify-dedup.db", seed_demo=False)
    session_factory = app.state.session_factory
    api = FakeBotApi()

    _insert_event(
        session_factory,
        event_type="approval.created",
        message="OLD-EVENT-MARKER",
        payload={"approval_id": 1},
    )
    watcher = _watcher(session_factory, api, enabled=True)
    watcher.initialize()

    _insert_event(
        session_factory,
        event_type="vacancy.discovered",
        message="OTHER-EVENT-MARKER",
        payload={"vacancy_id": 1},
    )
    asyncio.run(watcher.poll_once())
    assert api.sent == []

    _insert_event(
        session_factory,
        event_type="approval.created",
        message="NEW-EVENT-MARKER",
        payload={"approval_id": 2},
    )
    asyncio.run(watcher.poll_once())
    assert len(api.sent) == 1

    asyncio.run(watcher.poll_once())
    assert len(api.sent) == 1

    serialized = json.dumps(api.sent, ensure_ascii=False)
    assert "OLD-EVENT-MARKER" not in serialized
    assert "OTHER-EVENT-MARKER" not in serialized
    assert "NEW-EVENT-MARKER" not in serialized


def test_notifications_skip_without_admin_chat_id(tmp_path, caplog):
    app = make_test_app(tmp_path, db_name="notify-no-admin.db", seed_demo=False)
    api = FakeBotApi()
    watcher = _watcher(
        app.state.session_factory,
        api,
        enabled=True,
        admin_chat_id="",
    )
    watcher.initialize()
    _insert_event(
        app.state.session_factory,
        event_type="approval.created",
        message="SHOULD-NOT-SEND",
        payload={"approval_id": 1},
    )

    with caplog.at_level(logging.INFO):
        asyncio.run(watcher.poll_once())

    assert api.sent == []
    assert "bot.notification_skipped" in _events(caplog)
