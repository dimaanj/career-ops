import json
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select

from app.alerts import (
    AlertNotifier,
    AlertService,
    raise_backup_failed_alert,
    raise_migration_failed_alert,
)
from app.config import Settings
from app.models import Alert, Event
from app.observability import JsonFormatter


class FakeClock:
    def __init__(self, start: datetime) -> None:
        self.current = start

    def __call__(self) -> datetime:
        return self.current

    def advance(self, **kwargs) -> None:
        self.current += timedelta(**kwargs)


class FakeNotifier:
    def __init__(self, result: bool = True) -> None:
        self.result = result
        self.sent: list[Alert] = []

    def send(self, alert: Alert) -> bool:
        self.sent.append(alert)
        return self.result


class _FakeResponse:
    def __init__(self, status_code: int = 200) -> None:
        self.status_code = status_code


class _FakeClient:
    def __init__(self, calls: list, *, status_code: int = 200, exc=None) -> None:
        self.calls = calls
        self.status_code = status_code
        self.exc = exc

    def __enter__(self):
        return self

    def __exit__(self, *args) -> bool:
        return False

    def post(self, url: str, json=None):
        self.calls.append((url, json))
        if self.exc is not None:
            raise self.exc
        return _FakeResponse(self.status_code)


def _alert(**overrides) -> Alert:
    values = {
        "id": 1,
        "type": "source_error",
        "severity": "error",
        "dedupe_key": "source:hh:error",
        "message": "boom",
        "payload": {"source": "hh"},
        "created_at": datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc),
    }
    values.update(overrides)
    return Alert(**values)


def test_repeated_rule_within_cooldown_creates_and_delivers_one_alert(dev_app):
    clock = FakeClock(datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc))
    notifier = FakeNotifier(result=True)
    service = AlertService(
        dev_app.state.session_factory, notifier=notifier, clock=clock
    )

    first = service.raise_alert(
        "source_error",
        "error",
        "Источник недоступен",
        "source:test:error",
        {"source": "test"},
    )
    assert first is not None
    assert first.delivered_at is not None
    assert len(notifier.sent) == 1

    clock.advance(minutes=14)
    assert (
        service.raise_alert(
            "source_error",
            "error",
            "Повтор",
            "source:test:error",
            {"source": "test"},
        )
        is None
    )
    clock.advance(seconds=59)
    assert (
        service.raise_alert(
            "source_error",
            "error",
            "Повтор",
            "source:test:error",
            {"source": "test"},
        )
        is None
    )
    assert len(notifier.sent) == 1
    with dev_app.state.session_factory() as db:
        count = db.scalar(
            select(func.count())
            .select_from(Alert)
            .where(Alert.dedupe_key == "source:test:error")
        )
    assert count == 1

    clock.advance(seconds=1)
    second = service.raise_alert(
        "source_error",
        "error",
        "Повтор после cooldown",
        "source:test:error",
        {"source": "test"},
    )
    assert second is not None
    assert second.id != first.id
    assert second.delivered_at is not None
    assert len(notifier.sent) == 2
    with dev_app.state.session_factory() as db:
        count = db.scalar(
            select(func.count())
            .select_from(Alert)
            .where(Alert.dedupe_key == "source:test:error")
        )
    assert count == 2


def test_fake_notifier_returning_false_leaves_alert_undelivered(dev_app):
    clock = FakeClock(datetime(2026, 1, 2, 9, 0, tzinfo=timezone.utc))
    notifier = FakeNotifier(result=False)
    service = AlertService(
        dev_app.state.session_factory, notifier=notifier, clock=clock
    )

    alert = service.raise_alert(
        "backup.failed",
        "error",
        "Бэкап не удался",
        "backup.failed:fake-false",
    )
    assert alert is not None
    assert alert.delivered_at is None
    assert len(notifier.sent) == 1
    assert (
        service.raise_alert(
            "backup.failed",
            "error",
            "Повтор",
            "backup.failed:fake-false",
        )
        is None
    )
    assert len(notifier.sent) == 1


def test_disabled_notifier_persists_alert_without_creating_network_client(dev_app):
    settings = Settings(
        telegram_bot_enabled=False,
        bot_token="secret-bot-token",
        admin_chat_id="777",
        alert_webhook_url="",
    )
    calls: list[str] = []

    def factory():
        calls.append("client-created")
        raise AssertionError("disabled notifier must not create an HTTP client")

    notifier = AlertNotifier(settings, client_factory=factory)
    assert notifier.telegram_enabled is False
    assert notifier.webhook_enabled is False

    clock = FakeClock(datetime(2026, 1, 3, 9, 0, tzinfo=timezone.utc))
    service = AlertService(
        dev_app.state.session_factory, notifier=notifier, clock=clock
    )
    alert = service.raise_alert(
        "backup.failed",
        "error",
        "Бэкап не удался",
        "backup.failed:disabled-notifier",
        {"reason": "disk_full"},
    )
    assert alert is not None
    assert alert.delivered_at is None
    assert calls == []
    assert notifier.send(alert) is False
    assert calls == []

    with dev_app.state.session_factory() as db:
        stored = db.get(Alert, alert.id)
        assert stored is not None
        assert stored.delivered_at is None
        assert stored.dedupe_key == "backup.failed:disabled-notifier"
        assert stored.payload == {"reason": "disk_full"}


def test_notifier_delivery_selection_uses_only_enabled_channels():
    alert = _alert()

    telegram_settings = Settings(
        telegram_bot_enabled=True,
        bot_token="secret-bot-token",
        admin_chat_id="777",
        alert_webhook_url="",
    )
    telegram_calls: list = []
    telegram_notifier = AlertNotifier(
        telegram_settings,
        client_factory=lambda: _FakeClient(telegram_calls),
    )
    assert telegram_notifier.telegram_enabled is True
    assert telegram_notifier.webhook_enabled is False
    assert telegram_notifier.send(alert) is True
    assert len(telegram_calls) == 1
    url, body = telegram_calls[0]
    assert url == "https://api.telegram.org/botsecret-bot-token/sendMessage"
    assert body == {
        "chat_id": "777",
        "text": "[ERROR] source_error: boom",
    }
    assert telegram_calls[0][0] != "https://hooks.example.invalid/alerts"

    webhook_settings = Settings(
        telegram_bot_enabled=False,
        bot_token="secret-bot-token",
        admin_chat_id="777",
        alert_webhook_url="https://hooks.example.invalid/alerts",
    )
    webhook_calls: list = []
    webhook_notifier = AlertNotifier(
        webhook_settings,
        client_factory=lambda: _FakeClient(webhook_calls),
    )
    assert webhook_notifier.telegram_enabled is False
    assert webhook_notifier.webhook_enabled is True
    assert webhook_notifier.send(alert) is True
    assert len(webhook_calls) == 1
    url, body = webhook_calls[0]
    assert url == "https://hooks.example.invalid/alerts"
    assert body == {
        "type": "source_error",
        "severity": "error",
        "dedupe_key": "source:hh:error",
        "message": "boom",
        "payload": {"source": "hh"},
        "created_at": "2026-01-01T12:00:00+00:00",
    }

    disabled_settings = Settings(
        telegram_bot_enabled=False,
        alert_webhook_url="",
    )
    disabled_calls: list = []
    disabled_notifier = AlertNotifier(
        disabled_settings,
        client_factory=lambda: _FakeClient(disabled_calls),
    )
    assert disabled_notifier.send(alert) is False
    assert disabled_calls == []

    incomplete_telegram = Settings(
        telegram_bot_enabled=True,
        bot_token="secret-bot-token",
        admin_chat_id="",
        alert_webhook_url="",
    )
    assert AlertNotifier(incomplete_telegram).telegram_enabled is False


def test_notifier_delivery_failure_is_safe_and_does_not_log_token(caplog):
    token = "super-secret-bot-token"
    settings = Settings(
        telegram_bot_enabled=True,
        bot_token=token,
        admin_chat_id="777",
        alert_webhook_url="",
    )
    calls: list = []
    error = RuntimeError(
        f"POST https://api.telegram.org/bot{token}/sendMessage failed"
    )
    notifier = AlertNotifier(
        settings,
        client_factory=lambda: _FakeClient(calls, exc=error),
    )
    alert = _alert()

    with caplog.at_level(logging.WARNING, logger="app.alerts"):
        assert notifier.send(alert) is False

    output = "\n".join(
        JsonFormatter().format(record) for record in caplog.records
    )
    assert token not in output
    assert "api.telegram.org" not in output
    records = [json.loads(line) for line in output.splitlines()]
    failures = [
        record
        for record in records
        if record.get("event") == "alert.delivery_failed"
    ]
    assert len(failures) == 1
    assert failures[0]["delivery_channel"] == "telegram"
    assert failures[0]["error_type"] == "RuntimeError"


def test_alerts_api_active_filter_ack_and_404(client, dev_app):
    alert = dev_app.state.alert_service.raise_alert(
        "manual.notice",
        "warning",
        "Ручной алерт",
        "manual:api-test",
        {"channel": "email", "detail": "x"},
    )
    assert alert is not None

    active = client.get("/api/v1/alerts?active=true")
    assert active.status_code == 200
    active_items = active.json()["items"]
    assert any(item["id"] == alert.id for item in active_items)
    item = next(item for item in active_items if item["id"] == alert.id)
    assert {
        "id",
        "type",
        "severity",
        "dedupe_key",
        "message",
        "payload",
        "created_at",
        "delivered_at",
        "ack_at",
    } <= set(item)
    assert item["type"] == "manual.notice"
    assert item["severity"] == "warning"
    assert item["dedupe_key"] == "manual:api-test"
    assert item["message"] == "Ручной алерт"
    assert item["payload"] == {"channel": "email", "detail": "x"}
    assert item["delivered_at"] is None
    assert item["ack_at"] is None

    acked = client.post(f"/api/v1/alerts/{alert.id}/ack")
    assert acked.status_code == 200
    acked_body = acked.json()
    assert acked_body["id"] == alert.id
    assert acked_body["ack_at"] is not None

    active_after = client.get("/api/v1/alerts?active=true").json()["items"]
    assert all(item["id"] != alert.id for item in active_after)
    acked_items = client.get("/api/v1/alerts?active=false").json()["items"]
    assert any(
        item["id"] == alert.id and item["ack_at"] is not None
        for item in acked_items
    )
    all_items = client.get("/api/v1/alerts").json()["items"]
    assert any(item["id"] == alert.id for item in all_items)

    again = client.post(f"/api/v1/alerts/{alert.id}/ack")
    assert again.status_code == 200
    assert again.json()["ack_at"] == acked_body["ack_at"]

    missing = client.post("/api/v1/alerts/999999/ack")
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Alert not found"


def test_alerts_api_requires_auth(strict_client):
    assert strict_client.get("/api/v1/alerts").status_code == 401
    assert strict_client.post("/api/v1/alerts/1/ack").status_code == 401


def test_summary_preserves_derived_alerts_and_merges_active_alerts_without_duplicates(
    client, dev_app
):
    derived_shapes = [
        {
            "type": "channel_limit",
            "channel": "telegram",
            "message": "Канал telegram достиг дневного лимита (7/7)",
        },
        {
            "type": "channel_paused",
            "channel": "linkedin",
            "message": "Канал linkedin в статусе paused",
        },
        {
            "type": "source_rate_limited",
            "channel": None,
            "message": "Источник telegram: FloodWait 30 секунд",
        },
    ]
    initial = client.get("/api/v1/summary")
    assert initial.status_code == 200
    alerts = initial.json()["alerts"]
    for shape in derived_shapes:
        assert shape in alerts
    shapes = [(item["type"], item["channel"], item["message"]) for item in alerts]
    assert len(shapes) == len(set(shapes))

    with dev_app.state.session_factory() as db:
        persisted_keys = {
            item.dedupe_key for item in db.scalars(select(Alert)).all()
        }
    assert {
        "channel:telegram:limit_reached",
        "channel:linkedin:paused",
        "source:telegram:rate_limited",
    } <= persisted_keys

    service = dev_app.state.alert_service
    manual = service.raise_alert(
        "backup.failed",
        "error",
        "Резервная копия не создана",
        "backup.failed:summary-test",
        {"path": "/tmp/backup"},
    )
    assert manual is not None
    duplicate_shape = service.raise_alert(
        "channel_limit",
        "warning",
        "Канал telegram достиг дневного лимита (7/7)",
        "manual:duplicate-summary-shape",
        {"channel": "telegram"},
    )
    assert duplicate_shape is not None

    merged = client.get("/api/v1/summary").json()["alerts"]
    backup_items = [
        item for item in merged if item["type"] == "backup.failed"
    ]
    assert backup_items == [
        {
            "type": "backup.failed",
            "channel": None,
            "message": "Резервная копия не создана",
        }
    ]
    telegram_limit_shape = {
        "type": "channel_limit",
        "channel": "telegram",
        "message": "Канал telegram достиг дневного лимита (7/7)",
    }
    assert merged.count(telegram_limit_shape) == 1
    assert len(merged) == len(
        {(item["type"], item["channel"], item["message"]) for item in merged}
    )

    active_items = client.get("/api/v1/alerts?active=true").json()["items"]
    assert any(item["id"] == manual.id for item in active_items)
    assert any(item["id"] == duplicate_shape.id for item in active_items)

    acked = client.post(f"/api/v1/alerts/{manual.id}/ack")
    assert acked.status_code == 200
    after_ack = client.get("/api/v1/summary").json()["alerts"]
    assert all(item["type"] != "backup.failed" for item in after_ack)
    for shape in derived_shapes:
        assert shape in after_ack


def test_channel_and_source_rule_alerts(dev_app):
    clock = FakeClock(datetime(2026, 1, 4, 9, 0, tzinfo=timezone.utc))
    notifier = FakeNotifier(result=True)
    service = AlertService(
        dev_app.state.session_factory, notifier=notifier, clock=clock
    )

    limit_alert = service.raise_channel_alert(
        "whatsapp", "limit_reached", used_today=5, daily_limit=5
    )
    assert limit_alert is not None
    assert limit_alert.type == "channel_limit"
    assert limit_alert.severity == "warning"
    assert limit_alert.dedupe_key == "channel:whatsapp:limit_reached"
    assert limit_alert.message == "Канал whatsapp достиг дневного лимита (5/5)"
    assert limit_alert.payload == {
        "channel": "whatsapp",
        "status": "limit_reached",
        "used_today": 5,
        "daily_limit": 5,
    }
    assert (
        service.raise_channel_alert(
            "whatsapp", "limit_reached", used_today=5, daily_limit=5
        )
        is None
    )

    channel_error = service.raise_channel_alert("sms", "error")
    assert channel_error is not None
    assert channel_error.type == "channel_error"
    assert channel_error.severity == "error"
    assert channel_error.dedupe_key == "channel:sms:error"
    assert channel_error.message == "Канал sms в статусе error"

    channel_paused = service.raise_channel_alert("linkedin-test", "paused")
    assert channel_paused is not None
    assert channel_paused.type == "channel_paused"
    assert channel_paused.severity == "warning"
    assert channel_paused.dedupe_key == "channel:linkedin-test:paused"
    assert channel_paused.message == "Канал linkedin-test в статусе paused"

    assert service.raise_channel_alert("email", "ok") is None
    assert service.raise_channel_alert("unexpected", "other") is None

    source_limited = service.raise_source_alert(
        "telegram-test", "rate_limited", "FloodWait 30 секунд"
    )
    assert source_limited is not None
    assert source_limited.type == "source_rate_limited"
    assert source_limited.severity == "warning"
    assert source_limited.dedupe_key == "source:telegram-test:rate_limited"
    assert (
        source_limited.message
        == "Источник telegram-test: FloodWait 30 секунд"
    )
    assert source_limited.payload == {
        "source": "telegram-test",
        "status": "rate_limited",
    }

    source_error = service.raise_source_alert("hh-test", "error", "timeout")
    assert source_error is not None
    assert source_error.type == "source_error"
    assert source_error.severity == "error"
    assert source_error.dedupe_key == "source:hh-test:error"
    assert source_error.message == "Источник hh-test: timeout"

    assert service.raise_source_alert("hh-test", "ok") is None
    assert len(notifier.sent) == 5


def test_evaluate_rules_raises_for_seeded_channel_and_source_states(dev_app):
    with dev_app.state.session_factory() as db:
        db.execute(delete(Alert))
        db.commit()

    service = AlertService(dev_app.state.session_factory)
    raised = service.evaluate_rules()
    by_key = {alert.dedupe_key: alert for alert in raised}
    assert set(by_key) == {
        "channel:telegram:limit_reached",
        "channel:linkedin:paused",
        "source:telegram:rate_limited",
    }
    assert by_key["channel:telegram:limit_reached"].type == "channel_limit"
    assert by_key["channel:telegram:limit_reached"].severity == "warning"
    assert by_key["channel:linkedin:paused"].type == "channel_paused"
    assert by_key["channel:linkedin:paused"].severity == "warning"
    assert (
        by_key["source:telegram:rate_limited"].type
        == "source_rate_limited"
    )
    assert by_key["source:telegram:rate_limited"].severity == "warning"

    assert service.evaluate_rules() == []
    with dev_app.state.session_factory() as db:
        count = db.scalar(select(func.count()).select_from(Alert))
    assert count == 3


def test_action_failure_series_raises_after_three_failures_within_window(dev_app):
    clock = FakeClock(datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc))
    notifier = FakeNotifier(result=True)
    service = AlertService(
        dev_app.state.session_factory, notifier=notifier, clock=clock
    )

    assert (
        service.record_action_failure(
            vacancy_id=1,
            action_id=1,
            channel="email",
            error_type="SMTPError",
        )
        is None
    )
    clock.advance(minutes=1)
    assert (
        service.record_action_failure(
            vacancy_id=1,
            action_id=2,
            channel="email",
            error_type="SMTPError",
        )
        is None
    )
    clock.advance(minutes=1)
    alert = service.record_action_failure(
        vacancy_id=1,
        action_id=3,
        channel="email",
        error_type="SMTPError",
    )
    assert alert is not None
    assert alert.type == "action.failed"
    assert alert.severity == "error"
    assert alert.dedupe_key == "action.failed"
    assert alert.message == "Серия ошибок действий: 3 за 15 минут"
    assert alert.payload == {"count": 3, "window_seconds": 900}
    assert alert.delivered_at is not None
    assert len(notifier.sent) == 1

    clock.advance(seconds=30)
    assert (
        service.record_action_failure(
            vacancy_id=1,
            action_id=4,
            channel="email",
            error_type="SMTPError",
        )
        is None
    )
    with dev_app.state.session_factory() as db:
        events = db.scalar(
            select(func.count())
            .select_from(Event)
            .where(Event.type == "action.failed")
        )
        alerts = db.scalar(
            select(func.count())
            .select_from(Alert)
            .where(Alert.dedupe_key == "action.failed")
        )
    assert events == 4
    assert alerts == 1


def test_auth_failure_burst_raises_after_twenty_failures(dev_app):
    clock = FakeClock(datetime(2026, 1, 6, 9, 0, tzinfo=timezone.utc))
    notifier = FakeNotifier(result=True)
    service = AlertService(
        dev_app.state.session_factory, notifier=notifier, clock=clock
    )

    for _ in range(19):
        assert service.record_auth_failure("203.0.113.10") is None
    alert = service.record_auth_failure("203.0.113.10")
    assert alert is not None
    assert alert.type == "auth.failure_burst"
    assert alert.severity == "warning"
    assert alert.dedupe_key == "auth.failure_burst"
    assert alert.message == "Всплеск ошибок авторизации: 20 за 5 минут"
    assert alert.payload == {"count": 20, "window_seconds": 300}
    assert alert.delivered_at is not None
    assert len(notifier.sent) == 1

    # Additional failures inside the alert cooldown do not create or send a second alert.
    assert service.record_auth_failure("203.0.113.10") is None
    assert len(notifier.sent) == 1


def test_backup_and_migration_failure_alerts_deduplicate(dev_app):
    clock = FakeClock(datetime(2026, 1, 7, 9, 0, tzinfo=timezone.utc))
    notifier = FakeNotifier(result=True)
    service = AlertService(
        dev_app.state.session_factory, notifier=notifier, clock=clock
    )

    backup = raise_backup_failed_alert(
        service,
        message="Диск заполнен",
        payload={"path": "/tmp/backup"},
    )
    assert backup is not None
    assert backup.type == "backup.failed"
    assert backup.severity == "error"
    assert backup.dedupe_key == "backup.failed"
    assert backup.message == "Диск заполнен"
    assert backup.payload == {"path": "/tmp/backup"}
    assert service.raise_backup_failed() is None

    migration = raise_migration_failed_alert(
        service,
        message="Ошибка ревизии 0002",
        payload={"revision": "0002_alerts"},
    )
    assert migration is not None
    assert migration.type == "migration.failed"
    assert migration.severity == "error"
    assert migration.dedupe_key == "migration.failed"
    assert migration.message == "Ошибка ревизии 0002"
    assert migration.payload == {"revision": "0002_alerts"}
    assert service.raise_migration_failed() is None

    with dev_app.state.session_factory() as db:
        backup_count = db.scalar(
            select(func.count())
            .select_from(Alert)
            .where(Alert.dedupe_key == "backup.failed")
        )
        migration_count = db.scalar(
            select(func.count())
            .select_from(Alert)
            .where(Alert.dedupe_key == "migration.failed")
        )
    assert backup_count == 1
    assert migration_count == 1
    assert len(notifier.sent) == 2
