from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import CurrentUser, DbSession
from ..models import Alert, utcnow
from ..schemas import AlertRecordOut

router = APIRouter(tags=["alerts"])


# ADR: docs/adr/0004-002-core-alert-dedupe-delivery.md
@router.get("/alerts")
def list_alerts(
    _user: CurrentUser,
    db: DbSession,
    active: bool | None = Query(default=None),
) -> dict:
    stmt = select(Alert)
    if active is True:
        stmt = stmt.where(Alert.ack_at.is_(None))
    elif active is False:
        stmt = stmt.where(Alert.ack_at.is_not(None))
    alerts = db.scalars(stmt.order_by(Alert.created_at.desc(), Alert.id.desc())).all()
    return {"items": [AlertRecordOut.model_validate(alert).model_dump(mode="json") for alert in alerts]}


# ADR: docs/adr/0004-002-core-alert-dedupe-delivery.md
@router.post("/alerts/{alert_id}/ack", response_model=AlertRecordOut)
def ack_alert(
    alert_id: int,
    _user: CurrentUser,
    db: DbSession,
) -> AlertRecordOut:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    if alert.ack_at is None:
        alert.ack_at = utcnow()
        db.commit()
        db.refresh(alert)
    return AlertRecordOut.model_validate(alert)
