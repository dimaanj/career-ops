import ast
from pathlib import Path

from sqlalchemy import select

from app.models import Contact, Vacancy
from conftest import make_test_app


ALLOWED_ID = 42
APP_BASE_URL = "https://app.example.test"
TELEGRAM_MODULE_DIR = (
    Path(__file__).resolve().parents[1] / "app" / "modules" / "telegram"
)
FORBIDDEN_FRAMEWORK_MODULES = {
    "aiogram",
    "alembic",
    "fastapi",
    "httpx",
    "requests",
    "sqlalchemy",
    "starlette",
}


class _StaticStatusProvider:
    def __init__(self, summary) -> None:
        self._summary = summary
        self.calls = 0

    def get_status(self):
        self.calls += 1
        return self._summary


def _import_telegram():
    import app.modules.telegram as telegram

    return telegram


def _make_provider(
    *,
    approvals_pending: int = 3,
    sent_actions: int = 2,
    last_run_status: str | None = "success",
):
    telegram = _import_telegram()
    summary = telegram.StatusSummary(
        approvals_pending=approvals_pending,
        sent_actions=sent_actions,
        last_run_status=last_run_status,
    )
    return _StaticStatusProvider(summary)


def _make_handler(
    *,
    allowed_user_ids=(ALLOWED_ID,),
    app_base_url: str = APP_BASE_URL,
    status_provider=None,
):
    telegram = _import_telegram()
    provider = status_provider or _make_provider()
    return telegram.BotCommandHandler(
        allowed_user_ids=list(allowed_user_ids),
        app_base_url=app_base_url,
        status_provider=provider,
    )


def _message_update(
    text: str,
    *,
    user_id: int = ALLOWED_ID,
    chat_id: int | None = None,
    chat_type: str = "private",
    update_id: int = 1,
) -> dict:
    return {
        "update_id": update_id,
        "message": {
            "message_id": update_id,
            "from": {"id": user_id, "is_bot": False, "first_name": "Test"},
            "chat": {
                "id": user_id if chat_id is None else chat_id,
                "type": chat_type,
            },
            "date": 1_700_000_000,
            "text": text,
        },
    }


def _assert_web_app_button(outgoing, *, expected_url: str = APP_BASE_URL) -> None:
    markup = outgoing.reply_markup
    assert isinstance(markup, dict), markup
    rows = markup.get("inline_keyboard")
    assert isinstance(rows, list) and rows, markup
    buttons = [button for row in rows for button in row]
    assert len(buttons) == 1, buttons
    button = buttons[0]
    assert isinstance(button.get("text"), str) and button["text"].strip()
    assert button.get("web_app") == {"url": expected_url}


def test_start_returns_web_app_button_to_app_base_url():
    handler = _make_handler()

    outgoing = handler.handle_update(_message_update("/start"))

    assert outgoing is not None
    assert outgoing.chat_id == ALLOWED_ID
    assert isinstance(outgoing.text, str) and outgoing.text.strip()
    _assert_web_app_button(outgoing)


def test_app_command_same_as_start():
    handler = _make_handler()

    start_outgoing = handler.handle_update(_message_update("/start"))
    app_outgoing = handler.handle_update(_message_update("/app"))

    assert start_outgoing is not None
    assert app_outgoing is not None
    assert app_outgoing.chat_id == start_outgoing.chat_id == ALLOWED_ID
    assert app_outgoing.text == start_outgoing.text
    assert app_outgoing.reply_markup == start_outgoing.reply_markup
    _assert_web_app_button(app_outgoing)


def test_command_with_bot_username_suffix_is_recognized():
    handler = _make_handler()

    for command in ("/start@jobsearch_test_bot", "/app@jobsearch_test_bot"):
        outgoing = handler.handle_update(_message_update(command))
        assert outgoing is not None, command
        assert outgoing.chat_id == ALLOWED_ID
        _assert_web_app_button(outgoing)


def test_non_allowlisted_user_gets_refusal_without_data_or_button():
    provider = _make_provider(
        approvals_pending=987,
        sent_actions=654,
        last_run_status="SENTINEL-RUN-STATUS",
    )
    handler = _make_handler(status_provider=provider)

    for command in ("/start", "/status"):
        outgoing = handler.handle_update(_message_update(command, user_id=99))
        assert outgoing is not None, command
        assert outgoing.chat_id == 99
        assert isinstance(outgoing.text, str) and outgoing.text.strip()
        assert outgoing.reply_markup is None
        assert "987" not in outgoing.text
        assert "654" not in outgoing.text
        assert "SENTINEL-RUN-STATUS" not in outgoing.text

    assert provider.calls == 0


def test_empty_allowlist_refuses_all_users():
    provider = _make_provider(
        approvals_pending=987,
        sent_actions=654,
        last_run_status="SENTINEL-RUN-STATUS",
    )
    handler = _make_handler(allowed_user_ids=(), status_provider=provider)

    for command in ("/start", "/app", "/status"):
        outgoing = handler.handle_update(_message_update(command, user_id=ALLOWED_ID))
        assert outgoing is not None, command
        assert outgoing.chat_id == ALLOWED_ID
        assert outgoing.reply_markup is None
        assert "987" not in outgoing.text
        assert "654" not in outgoing.text
        assert "SENTINEL-RUN-STATUS" not in outgoing.text

    assert provider.calls == 0


def test_group_chat_message_is_ignored():
    provider = _make_provider()
    handler = _make_handler(status_provider=provider)

    for chat_type in ("group", "supergroup"):
        for command in ("/start", "/status"):
            update = _message_update(
                command,
                chat_id=-100123,
                chat_type=chat_type,
            )
            assert handler.handle_update(update) is None, (chat_type, command)

    assert provider.calls == 0


def test_status_returns_summary_without_pii():
    provider = _make_provider(
        approvals_pending=7,
        sent_actions=5,
        last_run_status="degraded",
    )
    handler = _make_handler(status_provider=provider)

    outgoing = handler.handle_update(_message_update("/status"))

    assert outgoing is not None
    assert outgoing.chat_id == ALLOWED_ID
    assert provider.calls == 1
    assert "7" in outgoing.text
    assert "5" in outgoing.text
    assert "degraded" in outgoing.text
    for forbidden in (
        "anna.smagulova@kolesa.group",
        "Kolesa Group",
        "Senior Fullstack Engineer",
        "e2e-bot-token",
    ):
        assert forbidden not in outgoing.text


def test_status_command_with_seeded_db_contains_counts_and_no_contact_fields(tmp_path):
    telegram = _import_telegram()
    app = make_test_app(tmp_path, db_name="bot-status-seeded.db")
    provider = telegram.SqlAlchemyStatusProvider(app.state.session_factory)
    handler = _make_handler(status_provider=provider)

    summary = provider.get_status()
    assert summary.approvals_pending == 3
    assert summary.sent_actions == 3
    assert summary.last_run_status == "success"

    outgoing = handler.handle_update(_message_update("/status"))

    assert outgoing is not None
    assert "3" in outgoing.text
    assert "success" in outgoing.text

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
                assert value not in outgoing.text
    for vacancy in vacancies:
        for value in (vacancy.title, vacancy.company, vacancy.url):
            assert value not in outgoing.text


def test_unknown_command_is_ignored():
    handler = _make_handler()

    assert handler.handle_update(_message_update("/doesnotexist")) is None


def test_non_command_text_ignored():
    handler = _make_handler()

    assert handler.handle_update(_message_update("hello there")) is None


def test_pure_bot_logic_has_no_framework_imports():
    for filename in ("handlers.py", "port.py", "polling.py"):
        path = TELEGRAM_MODULE_DIR / filename
        assert path.exists(), f"missing bot module file: {path}"
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        forbidden = imported & FORBIDDEN_FRAMEWORK_MODULES
        assert not forbidden, (
            f"{filename} imports framework/IO modules: {sorted(forbidden)}"
        )
