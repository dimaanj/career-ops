from typing import Any, Protocol


# ADR: docs/adr/0016-004-telegram-bot-process-port.md
class TelegramBotApiError(Exception):
    """Typed Telegram Bot API failure without token or URL in its message."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        error_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code


# ADR: docs/adr/0016-004-telegram-bot-process-port.md
class TelegramBotApi(Protocol):
    async def send_message(
        self,
        chat_id: int,
        text: str,
        *,
        reply_markup: dict[str, Any] | None = None,
    ) -> None: ...

    async def get_updates(
        self,
        *,
        offset: int | None,
        timeout: int,
    ) -> list[dict[str, Any]]: ...
