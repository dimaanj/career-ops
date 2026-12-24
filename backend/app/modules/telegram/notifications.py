import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models import Event

from .handlers import build_web_app_reply_markup
from .port import TelegramBotApi

logger = logging.getLogger("app.modules.telegram.notifications")


# ADR: docs/adr/0017-004-bot-approval-notifications.md
class ApprovalNotificationWatcher:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        api: TelegramBotApi,
        *,
        enabled: bool,
        admin_chat_id: str,
        app_base_url: str,
    ) -> None:
        self._session_factory = session_factory
        self._api = api
        self._enabled = enabled
        self._admin_chat_id = admin_chat_id
        self._app_base_url = app_base_url
        self._cursor: int | None = None

    def initialize(self) -> None:
        with self._session_factory() as db:
            max_event_id = db.scalar(select(func.max(Event.id)))
        self._cursor = int(max_event_id or 0)

    async def poll_once(self) -> int:
        if not self._enabled or not self._admin_chat_id.strip():
            reason = "disabled" if not self._enabled else "admin_chat_missing"
            return self._skip(reason)
        try:
            admin_chat_id = int(self._admin_chat_id.strip())
        except ValueError:
            return self._skip("invalid_admin_chat_id")
        if self._cursor is None:
            self.initialize()
        cursor = self._cursor or 0
        with self._session_factory() as db:
            rows = db.execute(
                select(Event.id, Event.type)
                .where(Event.id > cursor)
                .order_by(Event.id.asc())
            ).all()
        sent_count = 0
        for event_id, event_type in rows:
            if event_type == "approval.created":
                try:
                    await self._api.send_message(
                        admin_chat_id,
                        "New event: approval.created",
                        reply_markup=build_web_app_reply_markup(self._app_base_url),
                    )
                except Exception as exc:
                    logger.warning(
                        "Approval notification failed",
                        extra={
                            "event": "bot.notification_failed",
                            "error_type": type(exc).__name__,
                        },
                    )
                else:
                    sent_count += 1
                    logger.info(
                        "Approval notification sent",
                        extra={"event": "bot.notification_sent"},
                    )
            self._cursor = event_id
        return sent_count

    def _skip(self, reason: str) -> int:
        logger.info(
            "Approval notification skipped",
            extra={"event": "bot.notification_skipped", "reason": reason},
        )
        return 0
