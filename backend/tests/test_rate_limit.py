from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.models import Action
from app.rate_limit import RateLimiter, classify_policy
from conftest import make_test_app


class FakeClock:
    def __init__(self, value: float = 10_000.0) -> None:
        self.value = value

    def __call__(self) -> float:
        return self.value

    def advance(self, seconds: float) -> None:
        self.value += seconds


def _install_clock(app, clock: FakeClock):
    limiter = app.state.rate_limiter
    limiter.clock = clock
    limiter.reset()
    return limiter


def test_decision_rate_limit_31st_request_returns_429_without_creating_action(
    client, dev_app
):
    clock = FakeClock()
    _install_clock(dev_app, clock)
    payload = {
        "decision": "approve",
        "artifact_version": 1,
        "comment": "Отправить",
        "idempotency_key": "rate-limit-1",
    }

    for attempt in range(30):
        response = client.post("/api/v1/approvals/1/decision", json=payload)
        assert response.status_code == 200, (attempt, response.text)
        assert response.headers["X-RateLimit-Limit"] == "30"
        assert response.headers["X-RateLimit-Remaining"] == str(29 - attempt)

    blocked = client.post("/api/v1/approvals/1/decision", json=payload)
    assert blocked.status_code == 429
    assert blocked.json() == {"detail": "Rate limit exceeded"}
    assert int(blocked.headers["Retry-After"]) >= 1
    assert blocked.headers["X-RateLimit-Limit"] == "30"
    assert blocked.headers["X-RateLimit-Remaining"] == "0"
    assert int(blocked.headers["X-RateLimit-Reset"]) >= 10_000

    with dev_app.state.session_factory() as session:
        actions = session.scalar(
            select(func.count()).select_from(Action).where(Action.vacancy_id == 1)
        )
    assert actions == 1
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200


def test_decision_rate_limit_recovers_after_injected_clock_advances(client, dev_app):
    clock = FakeClock(20_000.0)
    _install_clock(dev_app, clock)
    payload = {
        "decision": "approve",
        "artifact_version": 1,
        "idempotency_key": "recover-1",
    }
    for _ in range(30):
        assert client.post("/api/v1/approvals/1/decision", json=payload).status_code == 200

    blocked = client.post("/api/v1/approvals/1/decision", json=payload)
    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"] == "2"

    clock.advance(60)
    recovered = client.post(
        "/api/v1/approvals/2/decision",
        json={
            "decision": "approve",
            "artifact_version": 1,
            "idempotency_key": "recover-2",
        },
    )
    assert recovered.status_code == 200
    assert recovered.json()["status"] == "approved"
    assert recovered.headers["X-RateLimit-Limit"] == "30"
    assert recovered.headers["X-RateLimit-Remaining"] == "29"


def test_healthz_stays_200_when_other_limits_are_exhausted(tmp_path):
    app = make_test_app(tmp_path, db_name="healthz.db", rate_limit_default=1)
    clock = FakeClock(30_000.0)
    _install_clock(app, clock)

    with TestClient(app) as client:
        assert client.get("/api/v1/summary").status_code == 200
        exhausted = client.get("/api/v1/vacancies")
        assert exhausted.status_code == 429
        assert exhausted.headers["X-RateLimit-Limit"] == "1"
        assert client.get("/healthz").status_code == 200
        assert client.get("/readyz").status_code == 200


def test_auth_failure_limit_returns_429_after_twenty_failures_from_one_ip(
    strict_client, strict_app, auth_headers
):
    clock = FakeClock(40_000.0)
    _install_clock(strict_app, clock)

    for attempt in range(20):
        response = strict_client.get("/api/v1/summary")
        assert response.status_code == 401, (attempt, response.text)

    blocked = strict_client.get("/api/v1/summary")
    assert blocked.status_code == 429
    assert blocked.json()["detail"] == "Too many authentication failures"
    assert int(blocked.headers["Retry-After"]) >= 1
    assert blocked.headers["X-RateLimit-Limit"] == "20"
    assert blocked.headers["X-RateLimit-Remaining"] == "0"
    assert "X-RateLimit-Reset" in blocked.headers

    # A request with valid initData still passes: auth failures are counted separately.
    assert strict_client.get("/api/v1/summary", headers=auth_headers).status_code == 200


def test_classify_policy_covers_decision_edit_settings_and_sse():
    assert classify_policy("POST", "/api/v1/approvals/1/decision") == "decisions"
    assert classify_policy("POST", "/api/v1/approvals/1/decision/") == "decisions"
    assert classify_policy("GET", "/api/v1/approvals/1/decision") == "default"
    assert (
        classify_policy("POST", "/api/v1/approvals/1/artifacts/2/edit")
        == "artifact_edit"
    )
    assert classify_policy("GET", "/api/v1/settings") == "settings"
    assert classify_policy("PUT", "/api/v1/settings") == "settings"
    assert classify_policy("GET", "/api/v1/events/stream") == "sse"
    assert classify_policy("GET", "/api/v1/summary") == "default"


def test_artifact_edit_and_settings_have_separate_limits(tmp_path):
    app = make_test_app(
        tmp_path,
        db_name="policies.db",
        rate_limit_artifact_edit=2,
        rate_limit_settings=2,
    )
    clock = FakeClock(50_000.0)
    _install_clock(app, clock)

    with TestClient(app) as client:
        for version in (1, 2):
            edited = client.post(
                "/api/v1/approvals/1/artifacts/1/edit",
                json={"content": f"Текст {version}", "artifact_version": version},
            )
            assert edited.status_code == 200, edited.text
            assert edited.headers["X-RateLimit-Limit"] == "2"

        blocked_edit = client.post(
            "/api/v1/approvals/1/artifacts/1/edit",
            json={"content": "Заблокировано", "artifact_version": 3},
        )
        assert blocked_edit.status_code == 429
        assert blocked_edit.headers["X-RateLimit-Limit"] == "2"
        assert blocked_edit.headers["X-RateLimit-Remaining"] == "0"

        detail = client.get("/api/v1/approvals/1").json()
        assert detail["artifact_version"] == 3
        artifact = next(item for item in detail["artifacts"] if item["id"] == 1)
        assert artifact["version"] == 3
        assert artifact["content"] == "Текст 2"

        for _ in range(2):
            settings = client.get("/api/v1/settings")
            assert settings.status_code == 200
            assert settings.headers["X-RateLimit-Limit"] == "2"
        blocked_settings = client.get("/api/v1/settings")
        assert blocked_settings.status_code == 429
        assert blocked_settings.headers["X-RateLimit-Limit"] == "2"

        # The decision policy has its own bucket and is still available.
        decision = client.post(
            "/api/v1/approvals/1/decision",
            json={
                "decision": "skip",
                "artifact_version": 3,
                "idempotency_key": "after-policy-limits",
            },
        )
        assert decision.status_code == 200
        assert decision.json()["status"] == "skipped"


def test_token_bucket_retry_after_rounds_up_and_headers_are_complete():
    clock = FakeClock(60_000.0)
    limiter = RateLimiter(clock=clock)
    for _ in range(30):
        assert limiter.consume("decisions", "user:1", 30).allowed

    blocked = limiter.consume("decisions", "user:1", 30)
    assert blocked.allowed is False
    assert blocked.retry_after == 2
    assert blocked.headers == {
        "X-RateLimit-Limit": "30",
        "X-RateLimit-Remaining": "0",
        "X-RateLimit-Reset": str(60_060),
        "Retry-After": "2",
    }

    clock.advance(0.5)
    still_blocked = limiter.consume("decisions", "user:1", 30)
    assert still_blocked.allowed is False
    assert still_blocked.retry_after == 2

    clock.advance(2)
    recovered = limiter.consume("decisions", "user:1", 30)
    assert recovered.allowed is True
    assert recovered.remaining == 0


def test_sse_connection_limit_rejects_over_capacity_and_releases(tmp_path):
    app = make_test_app(
        tmp_path, db_name="sse.db", rate_limit_sse_connections=1
    )
    clock = FakeClock(70_000.0)
    limiter = _install_clock(app, clock)

    first = limiter.acquire_connection("user:1", 1)
    assert first.allowed is True
    assert first.remaining == 0
    second = limiter.acquire_connection("user:1", 1)
    assert second.allowed is False
    assert second.retry_after >= 1

    with TestClient(app) as client:
        blocked = client.get("/api/v1/events/stream")
        assert blocked.status_code == 429
        assert blocked.headers["X-RateLimit-Limit"] == "1"
        assert blocked.headers["X-RateLimit-Remaining"] == "0"
        assert int(blocked.headers["Retry-After"]) >= 1

    limiter.release_connection("user:1")
    after_release = limiter.acquire_connection("user:1", 1)
    assert after_release.allowed is True
    limiter.release_connection("user:1")
