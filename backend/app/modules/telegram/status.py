from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models import Action, Approval, Run

from .handlers import StatusSummary


# ADR: docs/adr/0016-004-telegram-bot-process-port.md
class SqlAlchemyStatusProvider:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get_status(self) -> StatusSummary:
        with self._session_factory() as db:
            approvals_pending = db.scalar(
                select(func.count())
                .select_from(Approval)
                .where(Approval.status == "pending")
            )
            sent_actions = db.scalar(
                select(func.count())
                .select_from(Action)
                .where(Action.status == "sent")
            )
            last_run_status = db.scalar(
                select(Run.status)
                .order_by(Run.started_at.desc(), Run.id.desc())
                .limit(1)
            )
        return StatusSummary(
            approvals_pending=int(approvals_pending or 0),
            sent_actions=int(sent_actions or 0),
            last_run_status=last_run_status,
        )
