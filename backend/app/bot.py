import asyncio
import logging
from collections.abc import Awaitable, Callable

from .config import (
    Settings,
    get_settings,
    validate_bot_config,
    validate_runtime_settings,
)
from .database import make_engine, make_session_factory
from .modules.telegram import (
    ApprovalNotificationWatcher,
    BotCommandHandler,
    HttpTelegramBotApi,
    SqlAlchemyStatusProvider,
    TelegramBotApi,
    run_polling,
)
from .observability import configure_logging

logger = logging.getLogger("app.bot")


# ADR: docs/adr/0016-004-telegram-bot-process-port.md
# ADR: docs/adr/0017-004-bot-approval-notifications.md
def run_bot(
    settings: Settings,
    *,
    api_factory: Callable[[Settings], TelegramBotApi] | None = None,
) -> int:
    configure_logging(settings)
    try:
        validate_runtime_settings(settings)
        if not settings.telegram_bot_enabled:
            logger.info(
                "Telegram bot disabled",
                extra={"event": "bot.disabled"},
            )
            return 0
        validate_bot_config(settings)
    except RuntimeError as exc:
        logger.error(
            "Telegram bot configuration invalid",
            extra={"event": "bot.config_invalid", "reason": str(exc)},
        )
        return 1

    engine = make_engine(settings.database_url)
    session_factory = make_session_factory(engine)
    try:
        status_provider = SqlAlchemyStatusProvider(session_factory)
        handler = BotCommandHandler(
            allowed_user_ids=settings.allowed_ids,
            app_base_url=settings.app_base_url,
            status_provider=status_provider,
        )
        api = (
            api_factory(settings)
            if api_factory is not None
            else HttpTelegramBotApi(
                settings.bot_token,
                timeout=float(settings.bot_polling_timeout_seconds + 5),
            )
        )
        notification_poll: Callable[[], Awaitable[object]] | None = None
        if settings.telegram_notify_approvals:
            watcher = ApprovalNotificationWatcher(
                session_factory,
                api,
                enabled=True,
                admin_chat_id=settings.admin_chat_id,
                app_base_url=settings.app_base_url,
            )
            watcher.initialize()
            notification_poll = watcher.poll_once
        asyncio.run(
            run_polling(
                api,
                handler,
                timeout=settings.bot_polling_timeout_seconds,
                notification_poll=notification_poll,
            )
        )
    finally:
        engine.dispose()
    return 0


def main() -> int:
    return run_bot(get_settings())


if __name__ == "__main__":
    raise SystemExit(main())
