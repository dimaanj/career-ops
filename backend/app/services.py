from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Approval, Event, Vacancy, utcnow
from .schemas import ApprovalSummary, VacancySummary


def record_event(
    db: Session,
    event_type: str,
    message: str,
    vacancy_id: int | None = None,
    payload: dict | None = None,
) -> Event:
    event = Event(
        vacancy_id=vacancy_id,
        type=event_type,
        message=message,
        payload=payload or {},
        created_at=utcnow(),
    )
    db.add(event)
    db.flush()
    return event


def latest_approval(db: Session, vacancy_id: int) -> Approval | None:
    return db.scalar(
        select(Approval)
        .where(Approval.vacancy_id == vacancy_id)
        .order_by(Approval.created_at.desc(), Approval.id.desc())
        .limit(1)
    )


def to_vacancy_summary(vacancy: Vacancy) -> VacancySummary:
    return VacancySummary.model_validate(vacancy)


def to_approval_summary(approval: Approval, vacancy: Vacancy) -> ApprovalSummary:
    return ApprovalSummary(
        id=approval.id,
        vacancy_id=approval.vacancy_id,
        vacancy_title=vacancy.title,
        company=vacancy.company,
        channel=approval.channel,
        status=approval.status,
        artifact_version=approval.artifact_version,
        risk_flags=list(approval.risk_flags or []),
        created_at=approval.created_at,
        decided_at=approval.decided_at,
        score=vacancy.score,
    )
