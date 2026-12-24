# Tasks: 004 — Alembic, rate limiting, логи, алерты

**Input**: `specs/004-db-observability/`

## Phase 1 — Alembic

- [ ] T401 Добавить `alembic` в `backend/pyproject.toml`, создать `alembic.ini`, `alembic/env.py`
- [ ] T402 Создать начальную ревизию `0001_initial` под текущие модели
- [ ] T403 Убрать `create_all` из production-пути `main.py`; добавить скрипт применения миграций
- [ ] T404 Обновить тестовую фикстуру: `alembic upgrade head` на временной БД
- [ ] T405 Тесты upgrade/downgrade/upgrade и `/readyz` при неприменённых миграциях

## Phase 2 — Rate limiting

- [ ] T406 Реализовать token bucket с инъекцией часов в `backend/app/rate_limit.py`
- [ ] T407 Подключить middleware/dependency с лимитами по эндпоинтам и ключу user/IP
- [ ] T408 Добавить headers `X-RateLimit-*`, `Retry-After`, `429`; исключить `/healthz`
- [ ] T409 Тесты: 31-е решение → 429, восстановление по времени, отдельный лимит auth

## Phase 3 — Логи

- [ ] T410 Реализовать `RequestIdMiddleware` и `X-Request-ID`
- [ ] T411 Реализовать JSON access-log и `JsonFormatter`, `LOG_LEVEL`, `LOG_FORMAT`
- [ ] T412 Маскирование чувствительных данных; тест отсутствия `initData`, токенов, email

## Phase 4 — Алерты

- [ ] T413 Добавить модель `Alert` и миграцию
- [ ] T414 Реализовать `AlertService` с dedupe/cooldown и правилами каналов/источников/действий/auth/бэкапа
- [ ] T415 Реализовать `AlertNotifier` (Telegram + webhook) и флаг доставки
- [ ] T416 API `GET /api/v1/alerts`, `POST /api/v1/alerts/{id}/ack`, объединение с summary
- [ ] T417 Тесты: cooldown, fake notifier, ack, отсутствие доставки при выключенном канале

## Verification

- [ ] T418 `./scripts/check.sh` зелёный, миграции и тесты проходят на чистой БД
- [ ] T419 Обновить README/env и `ORCHESTRATION.md`
