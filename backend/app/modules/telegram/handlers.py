from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Any, Protocol

APP_COMMANDS = frozenset({"start", "app"})
STATUS_COMMANDS = frozenset({"status"})
KNOWN_COMMANDS = APP_COMMANDS | STATUS_COMMANDS
REFUSAL_TEXT = "Access denied."


@dataclass(frozen=True)
class IncomingMessage:
    chat_id: int
    chat_type: str
    user_id: int
    text: str


@dataclass(frozen=True)
class OutgoingMessage:
    chat_id: int
    text: str
    reply_markup: dict[str, Any] | None = None


@dataclass(frozen=True)
class StatusSummary:
    approvals_pending: int
    sent_actions: int = 0
    last_run_status: str | None = None


class StatusProvider(Protocol):
    def get_status(self) -> StatusSummary: ...


def _parse_incoming_message(update: Mapping[str, Any]) -> IncomingMessage | None:
    message = update.get("message")
    if not isinstance(message, Mapping):
        return None
    chat = message.get("chat")
    sender = message.get("from")
    text = message.get("text")
    if (
        not isinstance(chat, Mapping)
        or not isinstance(sender, Mapping)
        or not isinstance(text, str)
    ):
        return None
    chat_id = chat.get("id")
    user_id = sender.get("id")
    chat_type = chat.get("type")
    if (
        isinstance(chat_id, bool)
        or not isinstance(chat_id, int)
        or isinstance(user_id, bool)
        or not isinstance(user_id, int)
        or not isinstance(chat_type, str)
    ):
        return None
    return IncomingMessage(
        chat_id=chat_id,
        chat_type=chat_type,
        user_id=user_id,
        text=text,
    )


def _parse_command(text: str) -> str | None:
    stripped = text.strip()
    if not stripped.startswith("/"):
        return None
    token = stripped.split(maxsplit=1)[0]
    return token[1:].split("@", 1)[0].lower()


def build_web_app_reply_markup(app_base_url: str) -> dict[str, Any]:
    return {
        "inline_keyboard": [
            [
                {
                    "text": "Open Mini App",
                    "web_app": {"url": app_base_url},
                }
            ]
        ]
    }


# ADR: docs/adr/0016-004-telegram-bot-process-port.md
class BotCommandHandler:
    def __init__(
        self,
        *,
        allowed_user_ids: Collection[int],
        app_base_url: str,
        status_provider: StatusProvider,
    ) -> None:
        self._allowed_user_ids = frozenset(allowed_user_ids)
        self._app_base_url = app_base_url
        self._status_provider = status_provider

    def handle_update(self, update: Mapping[str, Any]) -> OutgoingMessage | None:
        incoming = _parse_incoming_message(update)
        if incoming is None or incoming.chat_type != "private":
            return None
        command = _parse_command(incoming.text)
        if command not in KNOWN_COMMANDS:
            return None
        if incoming.user_id not in self._allowed_user_ids:
            return OutgoingMessage(chat_id=incoming.chat_id, text=REFUSAL_TEXT)
        if command in APP_COMMANDS:
            return OutgoingMessage(
                chat_id=incoming.chat_id,
                text="Open the Job Search Mini App:",
                reply_markup=build_web_app_reply_markup(self._app_base_url),
            )
        summary = self._status_provider.get_status()
        last_run_status = summary.last_run_status or "none"
        return OutgoingMessage(
            chat_id=incoming.chat_id,
            text=(
                "Status summary:\n"
                f"approvals_pending: {summary.approvals_pending}\n"
                f"sent_actions: {summary.sent_actions}\n"
                f"last_run_status: {last_run_status}"
            ),
        )
