from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..deps import CurrentUser, DbSession
from ..models import Artifact, Contact, Event, Vacancy
from ..schemas import (
    ArtifactOut,
    ContactOut,
    EventOut,
    VacancyDetail,
    VacanciesResponse,
    VacancySummary,
)
from ..services import latest_approval, to_approval_summary, to_vacancy_summary

router = APIRouter(tags=["vacancies"])


@router.get("/vacancies", response_model=VacanciesResponse)
def list_vacancies(
    _user: CurrentUser,
    db: DbSession,
    status: str | None = Query(default=None),
    source: str | None = Query(default=None),
    q: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> VacanciesResponse:
    stmt = select(Vacancy)
    count_stmt = select(func.count()).select_from(Vacancy)
    filters = []
    if status:
        filters.append(Vacancy.status == status)
    if source:
        filters.append(Vacancy.source == source)
    if q and q.strip():
        pattern = f"%{q.strip().lower()}%"
        filters.append(or_(func.lower(Vacancy.title).like(pattern), func.lower(Vacancy.company).like(pattern)))
    if filters:
        stmt = stmt.where(*filters)
        count_stmt = count_stmt.where(*filters)

    total = int(db.scalar(count_stmt) or 0)
    rows = db.scalars(
        stmt.order_by(Vacancy.created_at.desc(), Vacancy.id.desc()).offset(offset).limit(limit)
    ).all()
    return VacanciesResponse(
        items=[to_vacancy_summary(v) for v in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


def _get_vacancy_or_404(db: Session, vacancy_id: int) -> Vacancy:
    vacancy = db.get(Vacancy, vacancy_id)
    if vacancy is None:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    return vacancy


@router.get("/vacancies/{vacancy_id}", response_model=VacancyDetail)
def get_vacancy(
    vacancy_id: int,
    _user: CurrentUser,
    db: DbSession,
) -> VacancyDetail:
    vacancy = _get_vacancy_or_404(db, vacancy_id)
    contacts = db.scalars(
        select(Contact).where(Contact.vacancy_id == vacancy.id).order_by(Contact.confidence.desc(), Contact.id)
    ).all()
    artifacts = db.scalars(
        select(Artifact).where(Artifact.vacancy_id == vacancy.id).order_by(Artifact.id)
    ).all()
    events = db.scalars(
        select(Event)
        .where(Event.vacancy_id == vacancy.id)
        .order_by(Event.created_at.desc(), Event.id.desc())
        .limit(100)
    ).all()
    approval = latest_approval(db, vacancy.id)
    summary = to_vacancy_summary(vacancy)
    return VacancyDetail(
        **summary.model_dump(),
        description=vacancy.description,
        contacts=[ContactOut.model_validate(c) for c in contacts],
        artifacts=[ArtifactOut.model_validate(a) for a in artifacts],
        approval=to_approval_summary(approval, vacancy) if approval else None,
        events=[EventOut.model_validate(e) for e in events],
    )


@router.get("/vacancies/{vacancy_id}/events")
def get_vacancy_events(
    vacancy_id: int,
    _user: CurrentUser,
    db: DbSession,
) -> dict:
    _get_vacancy_or_404(db, vacancy_id)
    events = db.scalars(
        select(Event)
        .where(Event.vacancy_id == vacancy_id)
        .order_by(Event.created_at.desc(), Event.id.desc())
        .limit(200)
    ).all()
    return {"items": [EventOut.model_validate(e) for e in events]}
