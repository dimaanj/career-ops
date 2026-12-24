import asyncio
import logging
from collections.abc import Awaitable, Callable, Mapping
from typing import Any, Protocol

from .handlers import OutgoingMessage
from .port import TelegramBotApi

logger = logging.getLogger("app.modules.telegram.polling")


class UpdateHandler(Protocol):
    def handle_update(self, update: Mapping[str, Any]) -> OutgoingMessage | None: ...


def _log_failure(event: str, message: str, exc: Exception) -> None:
    logger.warning(
        message,
        extra={"event": event, "error_type": type(exc).__name__},
    )


def _advance_offset(current: int | None, update_id: int) -> int | None:
    candidate = update_id + 1
    if current is None or candidate > current:
        return candidate
    return current


# ADR: docs/adr/0016-004-telegram-bot-process-port.md
async def poll_once(
    api: TelegramBotApi,
    handler: UpdateHandler,
    *,
    offset: int | None,
    timeout: int,
) -> int | None:
    updates = await api.get_updates(offset=offset, timeout=timeout)
    new_offset = offset
    for update in updates:
        if not isinstance(update, Mapping):
            continue
        update_id = update.get("update_id")
        if isinstance(update_id, int) and not isinstance(update_id, bool):
            new_offset = _advance_offset(new_offset, update_id)
        if not isinstance(update.get("message"), Mapping):
            continue
        try:
            outgoing = handler.handle_update(update)
        except Exception as exc:
            _log_failure("bot.update_failed", "Bot update failed", exc)
            continue
        if outgoing is None:
            continue
        try:
            await api.send_message(
                outgoing.chat_id,
                outgoing.text,
                reply_markup=outgoing.reply_markup,
            )
        except Exception as exc:
            _log_failure("bot.send_failed", "Bot send failed", exc)
    return new_offset


# ADR: docs/adr/0016-004-telegram-bot-process-port.md
async def run_polling(
    api: TelegramBotApi,
    handler: UpdateHandler,
    *,
    timeout: int,
    retry_delay: float = 5.0,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    notification_poll: Callable[[], Awaitable[object]] | None = None,
) -> None:
    offset: int | None = None
    try:
        while True:
            try:
                offset = await poll_once(
                    api,
                    handler,
                    offset=offset,
                    timeout=timeout,
                )
            except Exception as exc:
                _log_failure("bot.polling_failed", "Bot polling failed", exc)
                await sleep(retry_delay)
            if notification_poll is not None:
                try:
                    await notification_poll()
                except Exception as exc:
                    _log_failure(
                        "bot.notification_failed",
                        "Bot notification poll failed",
                        exc,
                    )
    except asyncio.CancelledError:
        return
