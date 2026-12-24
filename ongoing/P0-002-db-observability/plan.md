# Implementation Plan: 002 — Alembic, rate limiting, логи, алерты

**Branch**: `002-db-observability` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)
**Grill**: [grill.md](./grill.md)

## Summary

Перевести схему на Alembic, добавить in-process rate limiting с заголовками, JSON-логи с
`request_id` и систему алертов с дедупликацией, доставкой и API.

## Technical Context

- Добавить зависимости: `alembic`; для тестов — `pytest`, `httpx` (уже есть).
- Новые модули: `app/observability.py` (JSON logging, request_id contextvar),
  `app/rate_limit.py`, `app/alerts.py`, `app/routers/alerts.py`.
- `alembic.ini`, `alembic/env.py`, `alembic/versions/0001_initial.py`.
- Таблица `alerts`; миграция.

## Alembic

```ini
# alembic.ini
script_location = alembic
sqlalchemy.url = sqlite:///./data/app.db
```

`env.py` берёт URL из `app.config.Settings`/`DATABASE_URL`, импортирует `Base.metadata`.
`main.py` больше не вызывает `Base.metadata.create_all`; тесты используют фикстуру,
которая делает `alembic upgrade head` на временной БД (или `Base.metadata.create_all`
только в unit-тестах, не в production-коде).

## Rate limiting

Middleware/dependency:

```text
key = f"user:{user.id}" if authenticated else f"ip:{client_ip}"
policy:
  default: 120/min
  decision: 30/min
  artifact_edit: 60/min
  settings: 10/min
  auth_fail: 20/min
  sse: 5 concurrent
```

In-memory token bucket с инъекцией `clock`; ответ 429 + `Retry-After`,
`X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`. `/healthz` исключён.
Конфиг в env: `RATE_LIMIT_DEFAULT`, `RATE_LIMIT_DECISIONS`, и т.д.

## Structured logging

```text
{"timestamp":"...","level":"INFO","logger":"app.access","event":"request",
 "request_id":"...","method":"GET","path":"/api/v1/summary","status":200,
 "duration_ms":12.4,"user_id":1}
```

- `RequestIdMiddleware`: читает/генерирует `X-Request-ID`, кладёт в contextvar, возвращает
  в ответе.
- `AccessLogMiddleware`: пишет длительность и статус, исключает тело и чувствительные
  заголовки.
- `JsonFormatter`; `LOG_FORMAT=json|text`; уровни из `LOG_LEVEL`.

## Alerts

- `Alert` model + миграция.
- `AlertService.raise_alert(type, severity, message, dedupe_key, payload)`.
- Правила в `app/alerts.py` / фоновом worker: канал `limit_reached|error|paused`, источник
  `rate_limited|error`, серия `action.failed >= 3` за 15 мин, `auth_fail >= 20` за 5 мин,
  `backup.failed`, `migration.failed`.
- Cooldown по `dedupe_key` 15 минут (проверка последнего алерта в БД).
- `AlertNotifier`: Telegram (`httpx` Bot API) и webhook; при выключенной доставке — только
  БД/лог; ошибка доставки не ломает основной запрос.
- API: `GET /api/v1/alerts?active=true`, `POST /api/v1/alerts/{id}/ack`.
- `/readyz`: `SELECT 1`, проверка `alembic_version` == head.

## Testing

- Alembic upgrade/downgrade/upgrade на временной БД; проверка таблиц.
- Rate limit: 31-й decision → 429 + Retry-After; сброс по времени; healthz всегда 200.
- Logging: capture logs, assert JSON fields и отсутствие секретов.
- Alerts: dedupe/cooldown, доставка fake notifier, API ack, summary.

## Deployment note

Entrypoint: `alembic upgrade head && uvicorn app.main:app ...`; при ошибке миграции —
exit и алерт (через хост/CI). Для локального/E2E-запуска добавить `scripts/db_migrate.sh`.
Playwright `webServer` должен применять миграции до старта uvicorn, потому что
`create_all` удаляется из production-пути.

Ограничения MVP: один процесс uvicorn без `--workers > 1`, поэтому in-memory rate limit
общий только внутри процесса. Webhook включён только при заданном `ALERT_WEBHOOK_URL`.
Текущая `backend/data/app.db` содержит демо-данные; перед изменением сделать резервную
копию.
