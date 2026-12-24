import time

import httpx
import pytest
from pydantic import ValidationError

from app.config import Settings
from conftest import (
    iter_sse_frames,
    make_test_app,
    read_connected_frame,
    wait_for_sse_event,
)


def _client(read_timeout: float = 2.0) -> httpx.Client:
    return httpx.Client(
        trust_env=False,
        timeout=httpx.Timeout(
            connect=2.0,
            read=read_timeout,
            write=2.0,
            pool=2.0,
        ),
    )


def _sse_app(tmp_path, *, db_name: str, **overrides):
    settings = {
        "sse_poll_seconds": 0.02,
        "sse_heartbeat_seconds": 0.05,
    }
    settings.update(overrides)
    return make_test_app(tmp_path, db_name=db_name, **settings)


def _stream_url(base_url: str) -> str:
    return f"{base_url}/api/v1/events/stream"


def _create_artifact_event(
    http: httpx.Client,
    base_url: str,
    approval_id: int = 3,
) -> int:
    detail_response = http.get(f"{base_url}/api/v1/approvals/{approval_id}")
    assert detail_response.status_code == 200, detail_response.text
    detail = detail_response.json()
    artifact = detail["artifacts"][0]
    artifact_id = artifact["id"]
    current_version = detail["artifact_version"]
    new_version = current_version + 1
    edited = http.post(
        f"{base_url}/api/v1/approvals/{approval_id}/artifacts/{artifact_id}/edit",
        json={
            "content": f"SSE test content version {new_version}",
            "artifact_version": current_version,
        },
    )
    assert edited.status_code == 200, edited.text
    assert edited.json()["version"] == new_version

    events_response = http.get(
        f"{base_url}/api/v1/vacancies/{detail['vacancy']['id']}/events"
    )
    assert events_response.status_code == 200, events_response.text
    matches = [
        event
        for event in events_response.json()["items"]
        if event["type"] == "artifact.edited"
        and event["payload"].get("artifact_id") == artifact_id
        and event["payload"].get("version") == new_version
        and event["payload"].get("approval_id") == approval_id
    ]
    assert len(matches) == 1, matches
    return int(matches[0]["id"])


def _collect_events_until_idle(frames, *, timeout: float = 0.6):
    deadline = time.monotonic() + timeout
    seen = []
    saw_event = False
    for frame in frames:
        seen.append(frame)
        if frame.event is not None:
            saw_event = True
        if saw_event and frame.is_heartbeat:
            break
        if time.monotonic() >= deadline:
            break
    return seen


def _assert_replays_only_newer(
    *,
    stream_url: str,
    headers: dict[str, str],
    older_id: int,
    newer_id: int,
) -> None:
    with _client(read_timeout=0.8) as stream_client:
        with stream_client.stream("GET", stream_url, headers=headers) as response:
            assert response.status_code == 200, response.read()
            frames = iter_sse_frames(response)
            connected = read_connected_frame(frames)
            assert connected["last_event_id"] == older_id
            seen = _collect_events_until_idle(frames)
            event_frames = [frame for frame in seen if frame.event is not None]
            assert [int(frame.id) for frame in event_frames] == [newer_id], seen
            assert event_frames[0].event == "artifact.edited"
            assert event_frames[0].json_data()["id"] == newer_id


def test_sse_requires_auth_in_strict_mode(strict_client):
    response = strict_client.get("/api/v1/events/stream")

    assert response.status_code == 401


def test_sse_delivers_new_event_after_connect(tmp_path, live_server):
    app = _sse_app(tmp_path, db_name="sse_delivery.db")
    base_url = live_server(app)

    with _client(read_timeout=2.5) as stream_client:
        with stream_client.stream("GET", _stream_url(base_url)) as response:
            assert response.status_code == 200
            assert response.headers["content-type"].startswith("text/event-stream")
            frames = iter_sse_frames(response)
            connected = read_connected_frame(frames)

            with _client() as http:
                decision = http.post(
                    f"{base_url}/api/v1/approvals/1/decision",
                    json={
                        "decision": "approve",
                        "artifact_version": 1,
                        "idempotency_key": "sse-delivery-1",
                    },
                )
                assert decision.status_code == 200, decision.text

            event_frame, _ = wait_for_sse_event(frames, "action.sent", timeout=2.0)
            assert int(event_frame.id) > connected["last_event_id"]
            payload = event_frame.json_data()
            assert payload["type"] == "action.sent"
            assert payload["id"] == int(event_frame.id)


def test_sse_last_event_id_replays_only_newer(tmp_path, live_server):
    app = _sse_app(tmp_path, db_name="sse_replay_header.db")
    base_url = live_server(app)
    with _client() as http:
        older_id = _create_artifact_event(http, base_url)
        newer_id = _create_artifact_event(http, base_url)
        assert newer_id > older_id

        _assert_replays_only_newer(
            stream_url=_stream_url(base_url),
            headers={"Last-Event-ID": str(older_id)},
            older_id=older_id,
            newer_id=newer_id,
        )


def test_sse_query_last_event_id_fallback(tmp_path, live_server):
    app = _sse_app(tmp_path, db_name="sse_replay_query.db")
    base_url = live_server(app)
    with _client() as http:
        older_id = _create_artifact_event(http, base_url)
        newer_id = _create_artifact_event(http, base_url)
        assert newer_id > older_id

        _assert_replays_only_newer(
            stream_url=f"{_stream_url(base_url)}?last_event_id={older_id}",
            headers={},
            older_id=older_id,
            newer_id=newer_id,
        )


def test_sse_header_last_event_id_takes_precedence_over_query(tmp_path, live_server):
    app = _sse_app(tmp_path, db_name="sse_replay_precedence.db")
    base_url = live_server(app)
    with _client() as http:
        older_id = _create_artifact_event(http, base_url)
        newer_id = _create_artifact_event(http, base_url)
        assert newer_id > older_id

        _assert_replays_only_newer(
            stream_url=f"{_stream_url(base_url)}?last_event_id={newer_id}",
            headers={"Last-Event-ID": str(older_id)},
            older_id=older_id,
            newer_id=newer_id,
        )


def test_sse_clamps_future_last_event_id(tmp_path, live_server):
    app = _sse_app(tmp_path, db_name="sse_clamp.db")
    base_url = live_server(app)
    with _client() as http:
        current_event_id = _create_artifact_event(http, base_url)
        with _client(read_timeout=2.5) as stream_client:
            with stream_client.stream(
                "GET",
                _stream_url(base_url),
                headers={"Last-Event-ID": "999999"},
            ) as response:
                assert response.status_code == 200
                frames = iter_sse_frames(response)
                connected = read_connected_frame(frames)
                assert connected["last_event_id"] == current_event_id

                newer_id = _create_artifact_event(http, base_url)
                assert newer_id > current_event_id
                event_frame, seen = wait_for_sse_event(
                    frames, "artifact.edited", timeout=2.0
                )
                assert int(event_frame.id) == newer_id
                older_frames = [
                    frame
                    for frame in seen
                    if frame.event is not None and int(frame.id) <= current_event_id
                ]
                assert older_frames == []


def test_sse_invalid_last_event_id_ignored(tmp_path, live_server):
    app = _sse_app(tmp_path, db_name="sse_invalid.db")
    base_url = live_server(app)
    with _client() as http:
        current_event_id = _create_artifact_event(http, base_url)
        for invalid_value in ("abc", "-5"):
            with _client(read_timeout=2.5) as stream_client:
                with stream_client.stream(
                    "GET",
                    _stream_url(base_url),
                    headers={"Last-Event-ID": invalid_value},
                ) as response:
                    assert response.status_code == 200
                    frames = iter_sse_frames(response)
                    connected = read_connected_frame(frames)
                    assert connected["last_event_id"] == current_event_id

                    newer_id = _create_artifact_event(http, base_url)
                    assert newer_id > current_event_id
                    event_frame, seen = wait_for_sse_event(
                        frames, "artifact.edited", timeout=2.0
                    )
                    assert int(event_frame.id) == newer_id
                    older_frames = [
                        frame
                        for frame in seen
                        if frame.event is not None
                        and int(frame.id) <= current_event_id
                    ]
                    assert older_frames == []
                    current_event_id = newer_id


@pytest.mark.parametrize("via_query", [False, True], ids=["header", "query"])
def test_sse_huge_numeric_last_event_id_is_clamped(tmp_path, live_server, via_query):
    app = _sse_app(tmp_path, db_name="sse_huge_id.db")
    base_url = live_server(app)
    huge_id = "9" * 5000

    with _client() as http:
        current_event_id = _create_artifact_event(http, base_url)
        stream_url = _stream_url(base_url)
        headers = {}
        if via_query:
            stream_url = f"{stream_url}?last_event_id={huge_id}"
        else:
            headers["Last-Event-ID"] = huge_id

        with _client(read_timeout=2.5) as stream_client:
            with stream_client.stream("GET", stream_url, headers=headers) as response:
                assert response.status_code == 200
                frames = iter_sse_frames(response)
                connected = read_connected_frame(frames)
                assert connected["last_event_id"] == current_event_id

                newer_id = _create_artifact_event(http, base_url)
                event_frame, seen = wait_for_sse_event(
                    frames, "artifact.edited", timeout=2.0
                )
                assert int(event_frame.id) == newer_id
                older_frames = [
                    frame
                    for frame in seen
                    if frame.event is not None and int(frame.id) <= current_event_id
                ]
                assert older_frames == []


def test_settings_reject_non_positive_sse_intervals():
    base = {
        "database_url": "sqlite:///:memory:",
        "bot_token": "test-token",
        "dev_mode": True,
    }

    with pytest.raises(ValidationError):
        Settings(**base, sse_poll_seconds=0)
    with pytest.raises(ValidationError):
        Settings(**base, sse_poll_seconds=-0.5)
    with pytest.raises(ValidationError):
        Settings(**base, sse_heartbeat_seconds=0)
    with pytest.raises(ValidationError):
        Settings(**base, sse_heartbeat_seconds=-1.5)


def test_sse_heartbeat_emitted_when_idle(tmp_path, live_server):
    app = _sse_app(
        tmp_path,
        db_name="sse_heartbeat.db",
        sse_poll_seconds=0.2,
        sse_heartbeat_seconds=0.05,
    )
    base_url = live_server(app)

    with _client(read_timeout=1.2) as stream_client:
        with stream_client.stream("GET", _stream_url(base_url)) as response:
            assert response.status_code == 200
            frames = iter_sse_frames(response)
            read_connected_frame(frames)
            # 15 old ticks at 0.2s would be 3s; the time-based heartbeat arrives sooner.
            deadline = time.monotonic() + 1.0
            saw_heartbeat = False
            for frame in frames:
                if frame.is_heartbeat:
                    saw_heartbeat = True
                    break
                if time.monotonic() >= deadline:
                    break

    assert saw_heartbeat, "expected ': heartbeat' while the stream was idle"


def test_sse_heartbeat_respects_configured_interval(tmp_path, live_server):
    heartbeat_seconds = 1.5
    app = _sse_app(
        tmp_path,
        db_name="sse_heartbeat_interval.db",
        sse_poll_seconds=0.05,
        sse_heartbeat_seconds=heartbeat_seconds,
    )
    base_url = live_server(app)

    with _client(read_timeout=2.8) as stream_client:
        with stream_client.stream("GET", _stream_url(base_url)) as response:
            assert response.status_code == 200
            frames = iter_sse_frames(response)
            read_connected_frame(frames)
            started = time.monotonic()
            heartbeat_elapsed = None
            for frame in frames:
                if frame.is_heartbeat:
                    heartbeat_elapsed = time.monotonic() - started
                    break
                if time.monotonic() - started >= 2.5:
                    break

    assert heartbeat_elapsed is not None, (
        "expected ': heartbeat' within 2.5s while idle "
        f"(SSE_HEARTBEAT_SECONDS={heartbeat_seconds})"
    )
    assert heartbeat_elapsed >= 1.1, (
        f"heartbeat arrived after {heartbeat_elapsed:.3f}s; "
        f"SSE_HEARTBEAT_SECONDS={heartbeat_seconds} is not respected"
    )
    assert heartbeat_elapsed <= 2.5, (
        f"heartbeat arrived after {heartbeat_elapsed:.3f}s; "
        f"SSE_HEARTBEAT_SECONDS={heartbeat_seconds} is not respected"
    )


def test_sse_poll_interval_controls_delivery_latency(tmp_path, live_server):
    app = _sse_app(
        tmp_path,
        db_name="sse_poll_latency.db",
        sse_poll_seconds=0.05,
        sse_heartbeat_seconds=30.0,
    )
    base_url = live_server(app)

    with _client(read_timeout=2.5) as stream_client:
        with stream_client.stream("GET", _stream_url(base_url)) as response:
            assert response.status_code == 200
            frames = iter_sse_frames(response)
            read_connected_frame(frames)
            started = time.monotonic()
            with _client() as http:
                decision = http.post(
                    f"{base_url}/api/v1/approvals/1/decision",
                    json={
                        "decision": "approve",
                        "artifact_version": 1,
                        "idempotency_key": "sse-poll-latency-1",
                    },
                )
                assert decision.status_code == 200, decision.text
            event_frame, _ = wait_for_sse_event(frames, "action.sent", timeout=2.0)
            elapsed = time.monotonic() - started

    assert int(event_frame.id) > 0
    assert elapsed < 0.7, (
        f"event delivery took {elapsed:.3f}s; SSE_POLL_SECONDS may be ignored"
    )


def test_sse_disconnect_releases_connection_slot(tmp_path, live_server):
    app = _sse_app(
        tmp_path,
        db_name="sse_disconnect.db",
        rate_limit_sse_connections=1,
    )
    base_url = live_server(app)
    url = _stream_url(base_url)

    with _client(read_timeout=2.5) as first_client:
        with first_client.stream("GET", url) as first:
            assert first.status_code == 200
            frames = iter_sse_frames(first)
            read_connected_frame(frames)

            with _client() as second_client:
                blocked = second_client.get(url)
            assert blocked.status_code == 429
            assert blocked.headers["X-RateLimit-Limit"] == "1"
            assert blocked.headers["X-RateLimit-Remaining"] == "0"
            assert int(blocked.headers["Retry-After"]) >= 1

    deadline = time.monotonic() + 2.0
    accepted = False
    while time.monotonic() < deadline:
        with _client(read_timeout=2.0) as third_client:
            with third_client.stream("GET", url) as third:
                if third.status_code == 200:
                    read_connected_frame(iter_sse_frames(third))
                    accepted = True
                    break
                assert third.status_code == 429
        time.sleep(0.02)

    assert accepted, "SSE connection slot was not released after disconnect"
