from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..deps import CurrentUser, DbSession
from ..models import Channel, Run, Source
from ..schemas import ChannelOut, RunOut, SourceOut

router = APIRouter(tags=["agent"])


@router.get("/runs")
def list_runs(_user: CurrentUser, db: DbSession) -> dict:
    runs = db.scalars(select(Run).order_by(Run.started_at.desc(), Run.id.desc()).limit(50)).all()
    return {"items": [RunOut.model_validate(r).model_dump(mode="json") for r in runs]}


@router.get("/sources")
def list_sources(_user: CurrentUser, db: DbSession) -> dict:
    sources = db.scalars(select(Source).order_by(Source.id)).all()
    return {"items": [SourceOut.model_validate(s).model_dump(mode="json") for s in sources]}


@router.get("/channels")
def list_channels(_user: CurrentUser, db: DbSession) -> dict:
    channels = db.scalars(select(Channel).order_by(Channel.id)).all()
    return {"items": [ChannelOut.model_validate(c).model_dump(mode="json") for c in channels]}
