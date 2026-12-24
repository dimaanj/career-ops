from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import CurrentUser, DbSession
from ..models import Channel, Setting
from ..schemas import SettingsOut, SettingsUpdate

router = APIRouter(tags=["settings"])

DEFAULTS: dict[str, object] = {
    "profile_name": "Job Seeker",
    "email_daily_limit": 20,
    "form_daily_limit": 8,
    "telegram_daily_limit": 7,
    "linkedin_daily_limit": 10,
    "suppressions": [],
}

LIMIT_TO_CHANNEL = {
    "email_daily_limit": "email",
    "form_daily_limit": "form",
    "telegram_daily_limit": "telegram",
    "linkedin_daily_limit": "linkedin",
}


def _load_settings(db: Session) -> SettingsOut:
    values = dict(DEFAULTS)
    for row in db.scalars(select(Setting)).all():
        if row.key in values:
            values[row.key] = row.value
    return SettingsOut(**values)


# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
@router.get("/settings", response_model=SettingsOut)
def get_settings(_user: CurrentUser, db: DbSession) -> SettingsOut:
    return _load_settings(db)


# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
@router.put("/settings", response_model=SettingsOut)
def update_settings(
    payload: SettingsUpdate,
    _user: CurrentUser,
    db: DbSession,
) -> SettingsOut:
    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items():
        if value is None:
            continue
        row = db.get(Setting, key)
        if row is None:
            db.add(Setting(key=key, value=value))
        else:
            row.value = value
        channel_name = LIMIT_TO_CHANNEL.get(key)
        if channel_name and isinstance(value, int):
            channel = db.scalar(select(Channel).where(Channel.name == channel_name))
            if channel is not None:
                channel.daily_limit = value
                if channel.status == "limit_reached" and channel.used_today < value:
                    channel.status = "ok"
    db.commit()
    return _load_settings(db)
