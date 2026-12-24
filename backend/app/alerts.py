from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from .models import Alert, Channel, Event, Source, utcnow

# ADR: docs/adr/0004-002-core-alert-dedupe-delivery.md
ALERT_COOLDOWN = timedelta(minutes=15)
ACTION_FAILURE_WINDOW = timedelta(minutes=15)
ACTION_FAILURE_THRESHOLD = 3
AUTH_FAILURE_WINDOW = timedelta(minutes=5)
AUTH_FAILURE_THRESHOLD = 20


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


# ADR: docs/adr/0004-002-core-alert-dedupe-delivery.md
class AlertNotifier:
    """Deliver alerts through optional Telegram and webhook channels.

    Both channels are disabled by default. Missing configuration or delivery errors
    never raise out of ``send``; failures are logged without tokens or URLs.
    """

    def __init__(
        self,
        settings: Any,
        client_factory: Callable[[], Any] | None = None,
        timeout: float = 5.0,
    ) -> None:
        self.settings = settings
        self._client_factory = client_factory
        self.timeout = timeout
        self.logger = logging.getLogger("app.alerts")

    @property
    def telegram_enabled(self) -> bool:
        return bool(
            getattr(self.settings, "telegram_bot_enabled", False)
            and getattr(self.settings, "bot_token", "")
            and getattr(self.settings, "admin_chat_id", "")
        )

    @property
    def webhook_enabled(self) -> bool:
        return bool(getattr(self.settings, "alert_webhook_url", ""))

    def _make_client(self) -> Any:
        if self._client_factory is not None:
            return self._client_factory()
        return httpx.Client(timeout=self.timeout)

    def _log_failure(self, channel: str, error_type: str) -> None:
        self.logger.warning(
            "alert delivery failed",
            extra={
                "event": "alert.delivery_failed",
                "delivery_channel": channel,
                "error_type": error_type,
            },
        )

    def send(self, alert: Alert) -> bool:
        delivered = False
        text = f"[{alert.severity.upper()}] {alert.type}: {alert.message}"

        if self.telegram_enabled:
            try:
                with self._make_client() as client:
                    response = client.post(
                        f"https://api.telegram.org/bot{self.settings.bot_token}/sendMessage",
                        json={"chat_id": self.settings.admin_chat_id, "text": text},
                    )
                if 200 <= int(response.status_code) < 300:
                    delivered = True
                else:
                    self._log_failure("telegram", f"http_{int(response.status_code)}")
            except Exception as exc:
                # Exception strings can contain the bot URL/token; log only the class.
                self._log_failure("telegram", type(exc).__name__)

        if self.webhook_enabled:
            try:
                payload = {
                    "type": alert.type,
                    "severity": alert.severity,
                    "dedupe_key": alert.dedupe_key,
                    "message": alert.message,
                    "payload": alert.payload or {},
                    "created_at": (
                        _as_utc(alert.created_at).isoformat()
                        if alert.created_at is not None
                        else None
                    ),
                }
                with self._make_client() as client:
                    response = client.post(self.settings.alert_webhook_url, json=payload)
                if 200 <= int(response.status_code) < 300:
                    delivered = True
                else:
                    self._log_failure("webhook", f"http_{int(response.status_code)}")
            except Exception as exc:
                self._log_failure("webhook", type(exc).__name__)

        return delivered

    # Alias for callers that prefer a notification-oriented method name.
    def notify(self, alert: Alert) -> bool:
        return self.send(alert)


# ADR: docs/adr/0004-002-core-alert-dedupe-delivery.md
class AlertService:
    """Persist deduplicated alerts first, then attempt optional notification."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        notifier: Any | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.session_factory = session_factory
        self.notifier = notifier
        self.clock = clock or utcnow
        self.logger = logging.getLogger("app.alerts")
        self._raise_lock = threading.Lock()
        self._auth_lock = threading.Lock()
        self._auth_failures: dict[str, list[datetime]] = {}

    def _now(self) -> datetime:
        value = self.clock()
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    def raise_alert(
        self,
        type: str,
        severity: str = "warning",
        message: str = "",
        dedupe_key: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> Alert | None:
        now = self._now()
        dedupe = dedupe_key or type
        alert_payload = dict(payload or {})

        with self._raise_lock:
            with self.session_factory() as db:
                existing = db.scalar(
                    select(Alert)
                    .where(Alert.dedupe_key == dedupe)
                    .order_by(Alert.created_at.desc(), Alert.id.desc())
                    .limit(1)
                )
                if existing is not None:
                    existing_at = _as_utc(existing.created_at)
                    if existing_at is not None and now - existing_at < ALERT_COOLDOWN:
                        return None
                alert = Alert(
                    type=type,
                    severity=severity,
                    dedupe_key=dedupe,
                    message=message,
                    payload=alert_payload,
                    created_at=now,
                )
                db.add(alert)
                db.commit()
                db.refresh(alert)
                alert_id = alert.id

        self.logger.warning(
            "alert raised",
            extra={
                "event": "alert.raised",
                "alert_type": type,
                "severity": severity,
                "dedupe_key": dedupe,
            },
        )

        delivered_at: datetime | None = None
        if self.notifier is not None:
            try:
                if hasattr(self.notifier, "send"):
                    result = self.notifier.send(alert)
                elif hasattr(self.notifier, "notify"):
                    result = self.notifier.notify(alert)
                else:
                    result = self.notifier(alert)
                if result is not False:
                    delivered_at = self._now()
            except Exception as exc:
                self.logger.warning(
                    "alert delivery failed",
                    extra={
                        "event": "alert.delivery_failed",
                        "alert_type": type,
                        "error_type": exc.__class__.__name__,
                    },
                )

        if delivered_at is not None:
            with self.session_factory() as db:
                stored = db.get(Alert, alert_id)
                if stored is not None:
                    stored.delivered_at = delivered_at
                    db.commit()
                    db.refresh(stored)
                    return stored
        return alert

    def _raise_channel_state(
        self,
        name: str,
        status: str,
        used_today: int | None = None,
        daily_limit: int | None = None,
    ) -> Alert | None:
        if status not in ("limit_reached", "error", "paused"):
            return None
        if status == "limit_reached":
            alert_type = "channel_limit"
            message = f"Канал {name} достиг дневного лимита ({used_today}/{daily_limit})"
            severity = "warning"
        else:
            alert_type = f"channel_{status}"
            message = f"Канал {name} в статусе {status}"
            severity = "error" if status == "error" else "warning"
        return self.raise_alert(
            alert_type,
            severity,
            message,
            f"channel:{name}:{status}",
            {
                "channel": name,
                "status": status,
                "used_today": used_today,
                "daily_limit": daily_limit,
            },
        )

    def raise_channel_alert(
        self,
        name: str,
        status: str,
        used_today: int | None = None,
        daily_limit: int | None = None,
    ) -> Alert | None:
        return self._raise_channel_state(name, status, used_today, daily_limit)

    def _raise_source_state(self, name: str, status: str, detail: str = "") -> Alert | None:
        if status not in ("rate_limited", "error"):
            return None
        severity = "error" if status == "error" else "warning"
        return self.raise_alert(
            f"source_{status}",
            severity,
            f"Источник {name}: {detail or status}",
            f"source:{name}:{status}",
            {"source": name, "status": status},
        )

    def raise_source_alert(self, name: str, status: str, detail: str = "") -> Alert | None:
        return self._raise_source_state(name, status, detail)

    def _count_recent_action_failures(self, db: Session, now: datetime) -> int:
        cutoff = now - ACTION_FAILURE_WINDOW
        rows = db.scalars(
            select(Event)
            .where(Event.type == "action.failed")
            .order_by(Event.created_at.desc(), Event.id.desc())
        ).all()
        count = 0
        for event in rows:
            created_at = _as_utc(event.created_at)
            if created_at is not None and created_at >= cutoff:
                count += 1
        return count

    def record_action_failure(
        self,
        vacancy_id: int | None = None,
        action_id: int | None = None,
        channel: str | None = None,
        error_type: str | None = None,
    ) -> Alert | None:
        now = self._now()
        with self.session_factory() as db:
            db.add(
                Event(
                    vacancy_id=vacancy_id,
                    type="action.failed",
                    message="Действие завершилось ошибкой",
                    payload={
                        "action_id": action_id,
                        "channel": channel,
                        "error_type": error_type,
                    },
                    created_at=now,
                )
            )
            db.commit()
            count = self._count_recent_action_failures(db, now)
        if count >= ACTION_FAILURE_THRESHOLD:
            return self.raise_alert(
                "action.failed",
                "error",
                f"Серия ошибок действий: {count} за 15 минут",
                "action.failed",
                {"count": count, "window_seconds": 900},
            )
        return None

    def record_auth_failure(self, client_ip: str) -> Alert | None:
        now = self._now()
        cutoff = now - AUTH_FAILURE_WINDOW
        with self._auth_lock:
            entries = [
                entry
                for entry in self._auth_failures.get(client_ip, [])
                if entry >= cutoff
            ]
            entries.append(now)
            self._auth_failures[client_ip] = entries
            count = len(entries)
        if count >= AUTH_FAILURE_THRESHOLD:
            return self.raise_alert(
                "auth.failure_burst",
                "warning",
                f"Всплеск ошибок авторизации: {count} за 5 минут",
                "auth.failure_burst",
                {"count": count, "window_seconds": 300},
            )
        return None

    def evaluate_rules(self) -> list[Alert]:
        now = self._now()
        with self.session_factory() as db:
            channels = [
                (channel.name, channel.status, channel.used_today, channel.daily_limit)
                for channel in db.scalars(select(Channel).order_by(Channel.id)).all()
            ]
            sources = [
                (source.name, source.status, source.detail)
                for source in db.scalars(select(Source).order_by(Source.id)).all()
            ]
            action_failures = self._count_recent_action_failures(db, now)

        raised: list[Alert] = []
        for name, status, used_today, daily_limit in channels:
            alert = self._raise_channel_state(name, status, used_today, daily_limit)
            if alert is not None:
                raised.append(alert)
        for name, status, detail in sources:
            alert = self._raise_source_state(name, status, detail)
            if alert is not None:
                raised.append(alert)
        if action_failures >= ACTION_FAILURE_THRESHOLD:
            alert = self.raise_alert(
                "action.failed",
                "error",
                f"Серия ошибок действий: {action_failures} за 15 минут",
                "action.failed",
                {"count": action_failures, "window_seconds": 900},
            )
            if alert is not None:
                raised.append(alert)
        return raised

    def raise_backup_failed(
        self,
        message: str = "Резервное копирование не удалось",
        payload: dict[str, Any] | None = None,
    ) -> Alert | None:
        return self.raise_alert("backup.failed", "error", message, "backup.failed", payload or {})

    def raise_migration_failed(
        self,
        message: str = "Миграция базы данных не удалась",
        payload: dict[str, Any] | None = None,
    ) -> Alert | None:
        return self.raise_alert("migration.failed", "error", message, "migration.failed", payload or {})


# ADR: docs/adr/0004-002-core-alert-dedupe-delivery.md
def raise_backup_failed_alert(
    alert_service: AlertService,
    message: str = "Резервное копирование не удалось",
    payload: dict[str, Any] | None = None,
) -> Alert | None:
    """Public helper for scripts/services reporting a backup failure."""

    return alert_service.raise_backup_failed(message=message, payload=payload)


# ADR: docs/adr/0004-002-core-alert-dedupe-delivery.md
def raise_migration_failed_alert(
    alert_service: AlertService,
    message: str = "Миграция базы данных не удалась",
    payload: dict[str, Any] | None = None,
) -> Alert | None:
    """Public helper for startup/deploy hooks reporting a migration failure."""

    return alert_service.raise_migration_failed(message=message, payload=payload)
