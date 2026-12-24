from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..deps import CurrentUser, DbSession
from ..models import VACANCY_STATUSES, Approval, Channel, Run, Source, Vacancy
from ..schemas import AlertOut, LastRunOut, SummaryOut

router = APIRouter(tags=["summary"])


@router.get("/summary", response_model=SummaryOut)
def get_summary(
    _user: CurrentUser,
    db: DbSession,
) -> SummaryOut:
    counts = {status: 0 for status in VACANCY_STATUSES}
    rows = db.execute(select(Vacancy.status, func.count()).group_by(Vacancy.status)).all()
    for status, count in rows:
        counts[status] = count

    approvals_pending = db.scalar(
        select(func.count()).select_from(Approval).where(Approval.status == "pending")
    ) or 0

    last_run_row = db.scalar(select(Run).order_by(Run.started_at.desc(), Run.id.desc()).limit(1))
    last_run = LastRunOut.model_validate(last_run_row) if last_run_row else None

    alerts: list[AlertOut] = []
    for channel in db.scalars(select(Channel).order_by(Channel.id)).all():
        if channel.status == "limit_reached":
            alerts.append(
                AlertOut(
                    type="channel_limit",
                    channel=channel.name,
                    message=f"Канал {channel.name} достиг дневного лимита ({channel.used_today}/{channel.daily_limit})",
                )
            )
        elif channel.status in ("paused", "error"):
            alerts.append(
                AlertOut(
                    type=f"channel_{channel.status}",
                    channel=channel.name,
                    message=f"Канал {channel.name} в статусе {channel.status}",
                )
            )
    for source in db.scalars(select(Source).order_by(Source.id)).all():
        if source.status != "ok":
            alerts.append(
                AlertOut(
                    type=f"source_{source.status}",
                    message=f"Источник {source.name}: {source.detail or source.status}",
                )
            )

    return SummaryOut(
        counts=counts,
        approvals_pending=int(approvals_pending),
        last_run=last_run,
        alerts=alerts,
    )
