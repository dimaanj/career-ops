from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..deps import CurrentUser, DbSession
from ..models import Action, Approval, Artifact, Contact, Vacancy, utcnow
from ..schemas import (
    ApprovalDetail,
    ApprovalSummary,
    ArtifactEditRequest,
    ArtifactOut,
    ContactOut,
    DecisionRequest,
    DecisionResponse,
    VacancySummary,
)
from ..services import record_event, to_approval_summary, to_vacancy_summary

router = APIRouter(tags=["approvals"])


def _get_approval_or_404(db: Session, approval_id: int) -> Approval:
    approval = db.get(Approval, approval_id)
    if approval is None:
        raise HTTPException(status_code=404, detail="Approval not found")
    return approval


def _get_vacancy(db: Session, approval: Approval) -> Vacancy:
    vacancy = db.get(Vacancy, approval.vacancy_id)
    if vacancy is None:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    return vacancy


def _approval_artifacts(db: Session, approval: Approval) -> list[Artifact]:
    return list(
        db.scalars(
            select(Artifact).where(Artifact.vacancy_id == approval.vacancy_id).order_by(Artifact.id)
        ).all()
    )


def _sync_artifact_version(db: Session, approval: Approval) -> int:
    artifacts = _approval_artifacts(db, approval)
    if artifacts:
        approval.artifact_version = max(artifact.version for artifact in artifacts)
    return approval.artifact_version


@router.get("/approvals")
def list_approvals(
    _user: CurrentUser,
    db: DbSession,
    status: str | None = Query(default=None),
) -> dict:
    stmt = select(Approval)
    if status:
        stmt = stmt.where(Approval.status == status)
    approvals = db.scalars(stmt.order_by(Approval.created_at.desc(), Approval.id.desc())).all()
    items: list[ApprovalSummary] = []
    for approval in approvals:
        vacancy = db.get(Vacancy, approval.vacancy_id)
        if vacancy is None:
            continue
        items.append(to_approval_summary(approval, vacancy))
    return {"items": [item.model_dump(mode="json") for item in items]}


@router.get("/approvals/{approval_id}", response_model=ApprovalDetail)
def get_approval(
    approval_id: int,
    _user: CurrentUser,
    db: DbSession,
) -> ApprovalDetail:
    approval = _get_approval_or_404(db, approval_id)
    vacancy = _get_vacancy(db, approval)
    contact = db.get(Contact, approval.contact_id) if approval.contact_id else None
    artifacts = _approval_artifacts(db, approval)
    summary = to_approval_summary(approval, vacancy)
    return ApprovalDetail(
        **summary.model_dump(),
        contact=ContactOut.model_validate(contact) if contact else None,
        artifacts=[ArtifactOut.model_validate(a) for a in artifacts],
        vacancy=to_vacancy_summary(vacancy),
        comment=approval.comment,
    )


# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
@router.post("/approvals/{approval_id}/artifacts/{artifact_id}/edit", response_model=ArtifactOut)
def edit_artifact(
    approval_id: int,
    artifact_id: int,
    payload: ArtifactEditRequest,
    _user: CurrentUser,
    db: DbSession,
) -> ArtifactOut:
    approval = _get_approval_or_404(db, approval_id)
    if approval.status != "pending":
        raise HTTPException(status_code=409, detail="Approval is already decided")
    artifact = db.get(Artifact, artifact_id)
    if artifact is None or artifact.vacancy_id != approval.vacancy_id:
        raise HTTPException(status_code=404, detail="Artifact not found")
    if payload.artifact_version is not None and payload.artifact_version != artifact.version:
        raise HTTPException(status_code=409, detail="Artifact version conflict")
    if not payload.content.strip():
        raise HTTPException(status_code=422, detail="Artifact content must not be empty")

    artifact.content = payload.content
    artifact.version += 1
    approval.artifact_version = _sync_artifact_version(db, approval)
    record_event(
        db,
        "artifact.edited",
        "Артефакт отредактирован пользователем",
        vacancy_id=approval.vacancy_id,
        payload={"artifact_id": artifact.id, "version": artifact.version, "approval_id": approval.id},
    )
    db.commit()
    db.refresh(artifact)
    return ArtifactOut.model_validate(artifact)


def _apply_edit_decision(
    db: Session,
    approval: Approval,
    payload: DecisionRequest,
) -> Artifact:
    if payload.artifact_id is None or payload.content is None:
        raise HTTPException(status_code=422, detail="edit decision requires artifact_id and content")
    artifact = db.get(Artifact, payload.artifact_id)
    if artifact is None or artifact.vacancy_id != approval.vacancy_id:
        raise HTTPException(status_code=404, detail="Artifact not found")
    if not payload.content.strip():
        raise HTTPException(status_code=422, detail="Artifact content must not be empty")
    artifact.content = payload.content
    artifact.version += 1
    approval.artifact_version = _sync_artifact_version(db, approval)
    record_event(
        db,
        "artifact.edited",
        "Артефакт отредактирован пользователем",
        vacancy_id=approval.vacancy_id,
        payload={"artifact_id": artifact.id, "version": artifact.version, "approval_id": approval.id},
    )
    return artifact


# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
@router.post("/approvals/{approval_id}/decision", response_model=DecisionResponse)
def decide_approval(
    approval_id: int,
    payload: DecisionRequest,
    request: Request,
    _user: CurrentUser,
    db: DbSession,
) -> DecisionResponse:
    approval = _get_approval_or_404(db, approval_id)
    key = payload.idempotency_key.strip()
    if approval.decision_key == key and approval.decision_response:
        return DecisionResponse.model_validate(approval.decision_response)

    if approval.status != "pending":
        raise HTTPException(status_code=409, detail="Approval is already decided")
    if payload.artifact_version != approval.artifact_version:
        raise HTTPException(status_code=409, detail="Artifact version conflict")

    vacancy = _get_vacancy(db, approval)
    settings = request.app.state.settings
    now = utcnow()
    old_status = vacancy.status

    if payload.decision == "approve":
        approval.status = "approved"
        approval.decided_at = now
        approval.comment = payload.comment or approval.comment
        action = Action(
            vacancy_id=approval.vacancy_id,
            contact_id=approval.contact_id,
            channel=approval.channel,
            idempotency_key=f"{approval.id}:{key}",
            status="queued",
        )
        db.add(action)
        db.flush()
        if settings.execution_mode == "simulated":
            action.status = "sent"
            action.sent_at = now
            vacancy.status = "sent"
            vacancy.updated_at = now
            vacancy.channel = approval.channel
            record_event(
                db,
                "vacancy.status_changed",
                f"Статус изменён: {old_status} → {vacancy.status}",
                vacancy_id=vacancy.id,
                payload={"from": old_status, "to": vacancy.status, "approval_id": approval.id},
            )
            record_event(
                db,
                "action.sent",
                f"Действие отправлено в симулированном режиме ({approval.channel})",
                vacancy_id=vacancy.id,
                payload={"action_id": action.id, "channel": approval.channel},
            )
            message = "Action recorded in simulated mode"
        else:
            vacancy.status = "approved"
            vacancy.updated_at = now
            vacancy.channel = approval.channel
            record_event(
                db,
                "vacancy.status_changed",
                f"Статус изменён: {old_status} → {vacancy.status}",
                vacancy_id=vacancy.id,
                payload={"from": old_status, "to": vacancy.status, "approval_id": approval.id},
            )
            record_event(
                db,
                "action.queued",
                f"Действие поставлено в очередь ({approval.channel})",
                vacancy_id=vacancy.id,
                payload={"action_id": action.id, "channel": approval.channel},
            )
            message = "Action queued"
        response = DecisionResponse(
            id=approval.id,
            status=approval.status,
            action_id=action.id,
            channel=approval.channel,
            artifact_version=approval.artifact_version,
            message=message,
        )
    elif payload.decision == "skip":
        approval.status = "skipped"
        approval.decided_at = now
        approval.comment = payload.comment or approval.comment
        vacancy.status = "skipped"
        vacancy.updated_at = now
        record_event(
            db,
            "approval.skipped",
            "Пакет отклонён пользователем",
            vacancy_id=vacancy.id,
            payload={"approval_id": approval.id, "comment": payload.comment},
        )
        record_event(
            db,
            "vacancy.status_changed",
            f"Статус изменён: {old_status} → skipped",
            vacancy_id=vacancy.id,
            payload={"from": old_status, "to": "skipped", "approval_id": approval.id},
        )
        response = DecisionResponse(
            id=approval.id,
            status=approval.status,
            action_id=None,
            channel=approval.channel,
            artifact_version=approval.artifact_version,
            message="Vacancy skipped",
        )
    elif payload.decision == "regenerate":
        artifacts = _approval_artifacts(db, approval)
        for artifact in artifacts:
            artifact.version += 1
        approval.artifact_version = _sync_artifact_version(db, approval)
        record_event(
            db,
            "approval.regenerated",
            "Артефакты перегенерированы",
            vacancy_id=vacancy.id,
            payload={"approval_id": approval.id, "artifact_version": approval.artifact_version},
        )
        response = DecisionResponse(
            id=approval.id,
            status=approval.status,
            action_id=None,
            channel=approval.channel,
            artifact_version=approval.artifact_version,
            message="Artifacts regenerated",
        )
    else:  # edit
        _apply_edit_decision(db, approval, payload)
        approval.comment = payload.comment or approval.comment
        response = DecisionResponse(
            id=approval.id,
            status=approval.status,
            action_id=None,
            channel=approval.channel,
            artifact_version=approval.artifact_version,
            message="Artifact updated",
        )

    approval.decision_key = key
    approval.decision_response = response.model_dump(mode="json")
    db.commit()
    return response
