import logging
from typing import Any

import httpx

from .port import TelegramBotApiError

logger = logging.getLogger("app.modules.telegram.client")

# Telegram Bot API URLs embed the bot token, so HTTP client request logs must stay off.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)


# ADR: docs/adr/0016-004-telegram-bot-process-port.md
class HttpTelegramBotApi:
    def __init__(
        self,
        bot_token: str,
        *,
        base_url: str = "https://api.telegram.org",
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._bot_token = bot_token
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._transport = transport

    async def send_message(
        self,
        chat_id: int,
        text: str,
        *,
        reply_markup: dict[str, Any] | None = None,
    ) -> None:
        payload: dict[str, Any] = {"chat_id": chat_id, "text": text}
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        await self._call("sendMessage", payload)

    async def get_updates(
        self,
        *,
        offset: int | None,
        timeout: int,
    ) -> list[dict[str, Any]]:
        payload: dict[str, Any] = {
            "timeout": timeout,
            "allowed_updates": ["message"],
        }
        if offset is not None:
            payload["offset"] = offset
        result = await self._call("getUpdates", payload)
        if not isinstance(result, list):
            self._log_failure("getUpdates", "InvalidResult", None)
            raise TelegramBotApiError(
                "Telegram Bot API returned an invalid result"
            )
        return [item for item in result if isinstance(item, dict)]

    async def _call(self, method: str, payload: dict[str, Any]) -> Any:
        url = f"{self._base_url}/bot{self._bot_token}/{method}"
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                transport=self._transport,
            ) as client:
                response = await client.post(url, json=payload)
        except httpx.HTTPError as exc:
            self._log_failure(method, type(exc).__name__, None)
            raise TelegramBotApiError(
                "Telegram Bot API request failed"
            ) from None

        status_code = response.status_code
        try:
            data = response.json()
        except ValueError:
            data = None
        if not isinstance(data, dict):
            self._log_failure(method, "InvalidResponse", status_code)
            raise TelegramBotApiError(
                "Telegram Bot API returned an invalid response",
                status_code=status_code,
                error_code=status_code,
            )
        error_code = data.get("error_code")
        if isinstance(error_code, bool) or not isinstance(error_code, int):
            error_code = None if response.is_success else status_code
        if not response.is_success or data.get("ok") is not True:
            self._log_failure(method, "TelegramApiError", status_code)
            raise TelegramBotApiError(
                "Telegram Bot API request failed",
                status_code=status_code,
                error_code=error_code,
            )
        return data.get("result")

    def _log_failure(
        self,
        method: str,
        error_type: str,
        status_code: int | None,
    ) -> None:
        logger.warning(
            "Telegram Bot API request failed",
            extra={
                "event": "bot.api_error",
                "method": method,
                "error_type": error_type,
                "status_code": status_code,
            },
        )
