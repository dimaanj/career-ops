from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..deps import CurrentUser, DbSession
from ..models import VACANCY_STATUSES, Alert, Approval, Channel, Run, Source, Vacancy
from ..schemas import AlertOut, LastRunOut, SummaryOut

router = APIRouter(tags=["summary"])


# ADR: docs/adr/0005-002-core-summary-alert-merge.md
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
    derived_keys: set[str] = set()
    for channel in db.scalars(select(Channel).order_by(Channel.id)).all():
        if channel.status == "limit_reached":
            derived_keys.add(f"channel:{channel.name}:limit_reached")
            alerts.append(
                AlertOut(
                    type="channel_limit",
                    channel=channel.name,
                    message=f"Канал {channel.name} достиг дневного лимита ({channel.used_today}/{channel.daily_limit})",
                )
            )
        elif channel.status in ("paused", "error"):
            derived_keys.add(f"channel:{channel.name}:{channel.status}")
            alerts.append(
                AlertOut(
                    type=f"channel_{channel.status}",
                    channel=channel.name,
                    message=f"Канал {channel.name} в статусе {channel.status}",
                )
            )
    for source in db.scalars(select(Source).order_by(Source.id)).all():
        if source.status != "ok":
            derived_keys.add(f"source:{source.name}:{source.status}")
            alerts.append(
                AlertOut(
                    type=f"source_{source.status}",
                    message=f"Источник {source.name}: {source.detail or source.status}",
                )
            )

    seen_keys = set(derived_keys)
    seen_shapes = {(alert.type, alert.channel, alert.message) for alert in alerts}
    active_alerts = db.scalars(
        select(Alert)
        .where(Alert.ack_at.is_(None))
        .order_by(Alert.created_at.desc(), Alert.id.desc())
    ).all()
    for persisted in active_alerts:
        if persisted.dedupe_key in seen_keys:
            continue
        payload = persisted.payload if isinstance(persisted.payload, dict) else {}
        channel_name = payload.get("channel")
        if not isinstance(channel_name, str):
            channel_name = None
        merged = AlertOut(
            type=persisted.type,
            channel=channel_name,
            message=persisted.message,
        )
        shape = (merged.type, merged.channel, merged.message)
        if shape in seen_shapes:
            continue
        seen_keys.add(persisted.dedupe_key)
        seen_shapes.add(shape)
        alerts.append(merged)

    return SummaryOut(
        counts=counts,
        approvals_pending=int(approvals_pending),
        last_run=last_run,
        alerts=alerts,
    )
