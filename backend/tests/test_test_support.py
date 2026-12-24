import logging

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from starlette.routing import Mount

from app.models import (
    Action,
    Alert,
    Approval,
    Artifact,
    Channel,
    Contact,
    Event,
    Run,
    Setting,
    Source,
    Vacancy,
)
from app.test_reset import reset_database_state
from conftest import (
    iter_sse_frames,
    make_test_app,
    read_connected_frame,
    wait_for_sse_event,
)

RESET_TOKEN = "test-e2e-reset-token"
RESET_HEADERS = {"X-E2E-Token": RESET_TOKEN}


def _e2e_app(tmp_path, *, db_name: str, **overrides):
    settings = {
        "app_env": "development",
        "e2e_test_mode": True,
        "e2e_reset_token": RESET_TOKEN,
    }
    settings.update(overrides)
    return make_test_app(tmp_path, db_name=db_name, **settings)


def _http_client(read_timeout: float = 2.0) -> httpx.Client:
    return httpx.Client(
        trust_env=False,
        timeout=httpx.Timeout(
            connect=2.0,
            read=read_timeout,
            write=2.0,
            pool=2.0,
        ),
    )


def _app_with_static_mount(tmp_path, monkeypatch, *, db_name: str, **overrides):
    dist_dir = tmp_path / "frontend-dist"
    (dist_dir / "assets").mkdir(parents=True)
    (dist_dir / "index.html").write_text(
        "<!doctype html><html><body>frontend-test</body></html>",
        encoding="utf-8",
    )
    (dist_dir / "assets" / "app.js").write_text(
        "console.log('frontend-test');",
        encoding="utf-8",
    )
    monkeypatch.setattr("app.main.FRONTEND_DIST_DIR", dist_dir)
    app = make_test_app(tmp_path, db_name=db_name, **overrides)
    assert any(
        isinstance(route, Mount) and route.name == "frontend"
        for route in app.router.routes
    ), "static frontend mount was not registered"
    return app


def _count_rows(app, model) -> int:
    with app.state.session_factory() as session:
        return int(session.scalar(select(func.count()).select_from(model)) or 0)


def test_api_routes_preserve_405_with_allow_header_when_static_mount_exists(
    tmp_path, monkeypatch
):
    app = _app_with_static_mount(
        tmp_path,
        monkeypatch,
        db_name="route_405.db",
    )

    with TestClient(app) as client:
        wrong_decision_method = client.get("/api/v1/approvals/1/decision")
        wrong_approval_method = client.delete("/api/v1/approvals/1")

    assert wrong_decision_method.status_code == 405
    assert wrong_decision_method.headers["allow"] == "POST"
    assert wrong_approval_method.status_code == 405
    assert wrong_approval_method.headers["allow"] == "GET"


def test_api_routes_preserve_trailing_slash_redirects_when_static_mount_exists(
    tmp_path, monkeypatch
):
    app = _app_with_static_mount(
        tmp_path,
        monkeypatch,
        db_name="route_redirect.db",
    )

    with TestClient(app) as client:
        decision_redirect = client.post(
            "/api/v1/approvals/1/decision/",
            json={
                "decision": "approve",
                "artifact_version": 1,
                "idempotency_key": "redirect-decision",
            },
            follow_redirects=False,
        )
        vacancies_redirect = client.get(
            "/api/v1/vacancies/",
            follow_redirects=False,
        )

    assert decision_redirect.status_code == 307
    assert decision_redirect.headers["location"].endswith(
        "/api/v1/approvals/1/decision"
    )
    assert vacancies_redirect.status_code == 307
    assert vacancies_redirect.headers["location"].endswith("/api/v1/vacancies")


def test_unknown_api_paths_return_json_404_while_static_and_api_remain_intact(
    tmp_path, monkeypatch
):
    app = _app_with_static_mount(
        tmp_path,
        monkeypatch,
        db_name="route_unknown.db",
    )

    with TestClient(app) as client:
        get_unknown = client.get("/api/v1/does-not-exist")
        post_unknown = client.post("/api/v1/does-not-exist", json={})
        frontend_root = client.get("/")
        frontend_asset = client.get("/assets/app.js")
        api_summary = client.get("/api/v1/summary")

    assert get_unknown.status_code == 404
    assert get_unknown.json() == {"detail": "Not Found"}
    assert post_unknown.status_code == 404
    assert post_unknown.json() == {"detail": "Not Found"}
    assert frontend_root.status_code == 200
    assert "frontend-test" in frontend_root.text
    assert frontend_asset.status_code == 200
    assert "frontend-test" in frontend_asset.text
    assert api_summary.status_code == 200


@pytest.mark.parametrize(
    "settings",
    [
        {"e2e_test_mode": False},
        {"app_env": "production", "dev_mode": False, "e2e_test_mode": True},
    ],
    ids=["disabled", "production"],
)
def test_disabled_reset_returns_404_with_static_mount(tmp_path, monkeypatch, settings):
    app = _app_with_static_mount(
        tmp_path,
        monkeypatch,
        db_name="reset_static_mount.db",
        e2e_reset_token=RESET_TOKEN,
        **settings,
    )

    with TestClient(app) as client:
        response = client.post("/api/v1/test/reset", headers=RESET_HEADERS)

    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


def test_reset_returns_404_when_e2e_mode_disabled(tmp_path):
    app = make_test_app(
        tmp_path,
        db_name="reset_disabled.db",
        e2e_reset_token=RESET_TOKEN,
    )

    with TestClient(app) as client:
        with_token = client.post("/api/v1/test/reset", headers=RESET_HEADERS)
        without_token = client.post("/api/v1/test/reset")

    assert with_token.status_code == 404
    assert without_token.status_code == 404


def test_reset_returns_404_in_production_even_when_mode_enabled(tmp_path):
    app = make_test_app(
        tmp_path,
        db_name="reset_production.db",
        app_env="production",
        dev_mode=False,
        e2e_test_mode=True,
        e2e_reset_token=RESET_TOKEN,
    )

    with TestClient(app) as client:
        with_token = client.post("/api/v1/test/reset", headers=RESET_HEADERS)
        without_token = client.post("/api/v1/test/reset")

    assert with_token.status_code == 404
    assert without_token.status_code == 404


def test_reset_returns_403_without_or_wrong_token(tmp_path):
    app = _e2e_app(tmp_path, db_name="reset_token.db")

    with TestClient(app) as client:
        approved = client.post(
            "/api/v1/approvals/1/decision",
            json={
                "decision": "approve",
                "artifact_version": 1,
                "idempotency_key": "before-reset-403",
            },
        )
        assert approved.status_code == 200, approved.text
        pending_before = client.get("/api/v1/approvals?status=pending").json()["items"]
        assert len(pending_before) == 2

        missing = client.post("/api/v1/test/reset")
        empty = client.post("/api/v1/test/reset", headers={"X-E2E-Token": ""})
        wrong = client.post(
            "/api/v1/test/reset",
            headers={"X-E2E-Token": f"{RESET_TOKEN}-wrong"},
        )

        assert missing.status_code == 403
        assert empty.status_code == 403
        assert wrong.status_code == 403

        pending_after = client.get("/api/v1/approvals?status=pending").json()["items"]
        assert len(pending_after) == 2
        assert client.get("/api/v1/approvals/1").json()["status"] == "approved"


def test_reset_rejects_empty_configured_token(tmp_path):
    app = make_test_app(
        tmp_path,
        db_name="reset_empty_token.db",
        e2e_test_mode=True,
        e2e_reset_token="",
    )

    with TestClient(app) as client:
        without_token = client.post("/api/v1/test/reset")
        empty = client.post("/api/v1/test/reset", headers={"X-E2E-Token": ""})

    assert without_token.status_code == 403
    assert empty.status_code == 403


def test_reset_restores_seeded_state_and_clears_rate_limits(tmp_path, caplog):
    caplog.set_level(logging.INFO)
    app = _e2e_app(
        tmp_path,
        db_name="reset_state.db",
        rate_limit_settings=1,
        rate_limit_decisions=2,
    )
    with app.state.session_factory() as session:
        baseline_event_max = session.scalar(select(func.max(Event.id)))
        baseline_event_count = session.scalar(select(func.count()).select_from(Event))
        baseline_action_count = session.scalar(
            select(func.count()).select_from(Action)
        )
        baseline_alert_count = session.scalar(select(func.count()).select_from(Alert))
        baseline_contact_count = session.scalar(
            select(func.count()).select_from(Contact)
        )
        baseline_run_count = session.scalar(select(func.count()).select_from(Run))
        baseline_artifact_count = session.scalar(
            select(func.count()).select_from(Artifact)
        )
        baseline_artifact_max = session.scalar(select(func.max(Artifact.id)))
        baseline_artifact_ids = session.scalars(
            select(Artifact.id).order_by(Artifact.id)
        ).all()
    assert baseline_event_max is not None and baseline_event_max > 0
    assert baseline_event_count > 0
    assert baseline_action_count > 0
    assert baseline_alert_count is not None and baseline_alert_count > 0
    assert baseline_contact_count is not None and baseline_contact_count > 0
    assert baseline_run_count is not None and baseline_run_count > 0
    assert baseline_artifact_count == 8
    assert baseline_artifact_max == 8
    assert baseline_artifact_ids == [1, 2, 3, 4, 5, 6, 7, 8]

    with TestClient(app) as client:
        baseline_approval_one = client.get("/api/v1/approvals/1")
        assert baseline_approval_one.status_code == 200
        baseline_approval_one_artifact_ids = [
            artifact["id"] for artifact in baseline_approval_one.json()["artifacts"]
        ]
        assert len(baseline_approval_one_artifact_ids) == 3

        updated_settings = client.put(
            "/api/v1/settings",
            json={"email_daily_limit": 30},
        )
        assert updated_settings.status_code == 200, updated_settings.text
        assert updated_settings.json()["email_daily_limit"] == 30

        blocked_settings = client.get("/api/v1/settings")
        assert blocked_settings.status_code == 429
        assert blocked_settings.headers["X-RateLimit-Limit"] == "1"

        approved = client.post(
            "/api/v1/approvals/1/decision",
            json={
                "decision": "approve",
                "artifact_version": 1,
                "idempotency_key": "pre-reset-approve",
            },
        )
        assert approved.status_code == 200, approved.text
        assert approved.json()["status"] == "approved"

        skipped = client.post(
            "/api/v1/approvals/2/decision",
            json={
                "decision": "skip",
                "artifact_version": 1,
                "idempotency_key": "pre-reset-skip",
            },
        )
        assert skipped.status_code == 200, skipped.text
        assert skipped.json()["status"] == "skipped"

        blocked_decision = client.post(
            "/api/v1/approvals/3/decision",
            json={
                "decision": "skip",
                "artifact_version": 1,
                "idempotency_key": "pre-reset-blocked",
            },
        )
        assert blocked_decision.status_code == 429
        assert blocked_decision.headers["X-RateLimit-Limit"] == "2"

        pending_before = client.get("/api/v1/approvals?status=pending")
        assert pending_before.status_code == 200
        assert len(pending_before.json()["items"]) == 1
        with app.state.session_factory() as session:
            assert session.scalar(select(func.max(Event.id))) > baseline_event_max
            assert (
                session.scalar(
                    select(func.count())
                    .select_from(Action)
                    .where(Action.vacancy_id == 1)
                )
                == 1
            )

        reset = client.post("/api/v1/test/reset", headers=RESET_HEADERS)
        assert reset.status_code == 200, reset.text
        assert reset.json() == {"status": "reset"}

        pending = client.get("/api/v1/approvals?status=pending")
        assert pending.status_code == 200
        pending_items = pending.json()["items"]
        assert len(pending_items) == 3
        assert {item["id"] for item in pending_items} == {1, 2, 3}
        assert {item["status"] for item in pending_items} == {"pending"}

        approval_one = client.get("/api/v1/approvals/1")
        assert approval_one.status_code == 200
        assert approval_one.json()["status"] == "pending"
        approval_one_artifact_ids = [
            artifact["id"] for artifact in approval_one.json()["artifacts"]
        ]
        assert approval_one_artifact_ids == baseline_approval_one_artifact_ids
        assert len(approval_one_artifact_ids) == 3
        vacancy_one = client.get("/api/v1/vacancies/1")
        assert vacancy_one.status_code == 200

        with app.state.session_factory() as session:
            assert (
                session.scalar(select(func.max(Event.id))) == baseline_event_max
            )
            assert (
                session.scalar(select(func.count()).select_from(Event))
                == baseline_event_count
            )
            assert (
                session.scalar(select(func.count()).select_from(Action))
                == baseline_action_count
            )
            assert (
                session.scalar(
                    select(func.count())
                    .select_from(Action)
                    .where(Action.vacancy_id == 1)
                )
                == 0
            )
            assert session.scalar(select(func.count()).select_from(Alert)) == 0
            assert (
                session.scalar(select(func.count()).select_from(Contact))
                == baseline_contact_count
            )
            assert (
                session.scalar(select(func.count()).select_from(Run))
                == baseline_run_count
            )
            assert (
                session.scalar(select(func.count()).select_from(Artifact))
                == baseline_artifact_count
            )
            assert (
                session.scalar(select(func.max(Artifact.id)))
                == baseline_artifact_max
            )
            assert (
                session.scalars(
                    select(Artifact.id).order_by(Artifact.id)
                ).all()
                == baseline_artifact_ids
            )

        settings_after = client.get("/api/v1/settings")
        assert settings_after.status_code == 200
        assert settings_after.json()["email_daily_limit"] == 25
        assert settings_after.headers["X-RateLimit-Limit"] == "1"

        post_reset_decision = client.post(
            "/api/v1/approvals/1/decision",
            json={
                "decision": "approve",
                "artifact_version": 1,
                "idempotency_key": "post-reset-approve",
            },
        )
        assert post_reset_decision.status_code == 200, post_reset_decision.text
        assert post_reset_decision.json()["status"] == "approved"

    assert RESET_TOKEN not in caplog.text


def test_reset_rolls_back_when_reseed_fails(tmp_path, monkeypatch):
    app = _e2e_app(tmp_path, db_name="reset_rollback.db")
    models = (
        Action,
        Alert,
        Approval,
        Artifact,
        Channel,
        Contact,
        Event,
        Run,
        Setting,
        Source,
        Vacancy,
    )

    with TestClient(app) as client:
        approved = client.post(
            "/api/v1/approvals/1/decision",
            json={
                "decision": "approve",
                "artifact_version": 1,
                "idempotency_key": "rollback-before-failure",
            },
        )
        assert approved.status_code == 200, approved.text

    before = {model.__tablename__: _count_rows(app, model) for model in models}
    with app.state.session_factory() as session:
        approval_one = session.get(Approval, 1)
        assert approval_one is not None
        assert approval_one.status == "approved"

    def failing_seed(_db):
        raise RuntimeError("reseed failed")

    monkeypatch.setattr("app.test_reset.seed_demo", failing_seed)
    with pytest.raises(RuntimeError, match="reseed failed"):
        reset_database_state(app.state.session_factory, app.state.rate_limiter)

    after = {model.__tablename__: _count_rows(app, model) for model in models}
    assert after == before
    with app.state.session_factory() as session:
        approval_one = session.get(Approval, 1)
        assert approval_one is not None
        assert approval_one.status == "approved"
        assert (
            session.scalar(
                select(func.count())
                .select_from(Action)
                .where(Action.vacancy_id == 1)
            )
            == 1
        )


def test_reset_keeps_sse_reconnect_working(tmp_path, live_server):
    app = _e2e_app(
        tmp_path,
        db_name="reset_sse.db",
        sse_poll_seconds=0.02,
        sse_heartbeat_seconds=0.05,
    )
    base_url = live_server(app)
    stream_url = f"{base_url}/api/v1/events/stream"

    with app.state.session_factory() as session:
        baseline_event_max = session.scalar(select(func.max(Event.id)))
    assert baseline_event_max is not None and baseline_event_max > 0

    with _http_client() as http:
        decision = http.post(
            f"{base_url}/api/v1/approvals/1/decision",
            json={
                "decision": "approve",
                "artifact_version": 1,
                "idempotency_key": "before-reset-sse",
            },
        )
        assert decision.status_code == 200, decision.text
        with app.state.session_factory() as session:
            mutated_event_max = session.scalar(select(func.max(Event.id)))
        assert mutated_event_max is not None and mutated_event_max > baseline_event_max

        reset = http.post(
            f"{base_url}/api/v1/test/reset",
            headers=RESET_HEADERS,
        )
        assert reset.status_code == 200, reset.text
        assert reset.json() == {"status": "reset"}
        with app.state.session_factory() as session:
            assert session.scalar(select(func.max(Event.id))) == baseline_event_max

        with _http_client(read_timeout=2.5) as stream_client:
            with stream_client.stream("GET", stream_url) as response:
                assert response.status_code == 200
                frames = iter_sse_frames(response)
                connected = read_connected_frame(frames)
                assert connected["last_event_id"] == baseline_event_max

                after_reset_decision = http.post(
                    f"{base_url}/api/v1/approvals/1/decision",
                    json={
                        "decision": "approve",
                        "artifact_version": 1,
                        "idempotency_key": "after-reset-sse",
                    },
                )
                assert after_reset_decision.status_code == 200, after_reset_decision.text

                event_frame, _ = wait_for_sse_event(
                    frames,
                    "action.sent",
                    timeout=2.0,
                )
                assert int(event_frame.id) > baseline_event_max
                assert event_frame.json_data()["type"] == "action.sent"
