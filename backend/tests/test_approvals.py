from sqlalchemy import func, select

from app.models import Action, Approval, Event, Vacancy


def _pending(client):
    return client.get("/api/v1/approvals?status=pending").json()["items"]


def test_pending_approvals_list_and_detail(client):
    items = _pending(client)
    assert len(items) == 3
    assert {item["status"] for item in items} == {"pending"}

    detail = client.get("/api/v1/approvals/1").json()
    assert detail["vacancy_title"].startswith("Senior Fullstack")
    assert detail["contact"]["email"] == "anna.smagulova@kolesa.group"
    assert len(detail["artifacts"]) == 3
    assert detail["artifact_version"] == 1


def test_artifact_edit_increments_version_and_rejects_conflict(client):
    response = client.post(
        "/api/v1/approvals/1/artifacts/1/edit",
        json={"content": "Обновлённый текст письма", "artifact_version": 1},
    )
    assert response.status_code == 200
    assert response.json()["version"] == 2
    assert response.json()["content"] == "Обновлённый текст письма"

    approval = client.get("/api/v1/approvals/1").json()
    assert approval["artifact_version"] == 2

    conflict = client.post(
        "/api/v1/approvals/1/artifacts/1/edit",
        json={"content": "Ещё текст", "artifact_version": 1},
    )
    assert conflict.status_code == 409

    wrong_artifact = client.post(
        "/api/v1/approvals/1/artifacts/999/edit",
        json={"content": "Текст", "artifact_version": 2},
    )
    assert wrong_artifact.status_code == 404


def test_approve_is_idempotent_and_creates_one_action(client, dev_app):
    version = client.get("/api/v1/approvals/1").json()["artifact_version"]
    payload = {
        "decision": "approve",
        "artifact_version": version,
        "comment": "Отправить",
        "idempotency_key": "approve-1",
    }
    first = client.post("/api/v1/approvals/1/decision", json=payload)
    assert first.status_code == 200
    body = first.json()
    assert body["status"] == "approved"
    assert body["action_id"] is not None
    assert body["channel"] == "email"

    approval = client.get("/api/v1/approvals/1").json()
    assert approval["status"] == "approved"
    vacancy = client.get("/api/v1/vacancies/1").json()
    assert vacancy["status"] == "sent"

    second = client.post("/api/v1/approvals/1/decision", json=payload)
    assert second.status_code == 200
    assert second.json()["action_id"] == body["action_id"]

    with dev_app.state.session_factory() as session:
        actions = session.scalar(
            select(func.count()).select_from(Action).where(Action.vacancy_id == 1)
        )
        assert actions == 1
        assert session.scalar(select(func.count()).select_from(Approval).where(Approval.vacancy_id == 1)) == 1

    conflict = client.post(
        "/api/v1/approvals/1/decision",
        json={**payload, "idempotency_key": "another-key"},
    )
    assert conflict.status_code == 409


def test_decision_rejects_stale_artifact_version(client):
    response = client.post(
        "/api/v1/approvals/2/decision",
        json={
            "decision": "approve",
            "artifact_version": 99,
            "idempotency_key": "stale-2",
        },
    )
    assert response.status_code == 409


def test_skip_marks_approval_and_vacancy(client):
    response = client.post(
        "/api/v1/approvals/2/decision",
        json={
            "decision": "skip",
            "artifact_version": 1,
            "comment": "Не подходит по локации",
            "idempotency_key": "skip-2",
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "skipped"
    assert client.get("/api/v1/vacancies/2").json()["status"] == "skipped"
    assert len(_pending(client)) == 2


def test_regenerate_and_edit_decision(client):
    regen = client.post(
        "/api/v1/approvals/3/decision",
        json={
            "decision": "regenerate",
            "artifact_version": 1,
            "idempotency_key": "regen-3",
        },
    )
    assert regen.status_code == 200
    assert regen.json()["status"] == "pending"
    assert regen.json()["artifact_version"] == 2

    detail = client.get("/api/v1/approvals/3").json()
    artifact = detail["artifacts"][0]
    assert artifact["version"] == 2

    missing_content = client.post(
        "/api/v1/approvals/3/decision",
        json={
            "decision": "edit",
            "artifact_version": 2,
            "idempotency_key": "edit-missing",
            "artifact_id": artifact["id"],
        },
    )
    assert missing_content.status_code == 422

    edited = client.post(
        "/api/v1/approvals/3/decision",
        json={
            "decision": "edit",
            "artifact_version": 2,
            "idempotency_key": "edit-3",
            "artifact_id": artifact["id"],
            "content": "Отредактированные ответы формы",
        },
    )
    assert edited.status_code == 200
    assert edited.json()["status"] == "pending"
    assert edited.json()["artifact_version"] == 3

    updated = client.get("/api/v1/approvals/3").json()
    assert updated["artifacts"][0]["content"] == "Отредактированные ответы формы"
    assert updated["artifacts"][0]["version"] == 3

    events = client.get("/api/v1/vacancies/3/events").json()["items"]
    types = [event["type"] for event in events]
    assert "approval.regenerated" in types
    assert "artifact.edited" in types


def test_missing_approval_returns_404(client):
    response = client.post(
        "/api/v1/approvals/999/decision",
        json={
            "decision": "approve",
            "artifact_version": 1,
            "idempotency_key": "missing",
        },
    )
    assert response.status_code == 404
