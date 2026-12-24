# Tasks: 002 — Alembic, rate limiting, логи, алерты

**Input**: `ongoing/P0-002-db-observability/`

## Phase 1 — Alembic

- [ ] T201 Добавить `alembic` в `backend/pyproject.toml`, создать `alembic.ini`, `alembic/env.py`
- [ ] T202 Создать начальную ревизию `0001_initial` под текущие модели
- [ ] T203 Убрать `create_all` из production-пути `main.py`; добавить скрипт применения миграций
- [ ] T204 Обновить тестовую фикстуру: `alembic upgrade head` на временной БД
- [ ] T205 Тесты upgrade/downgrade/upgrade и `/readyz` при неприменённых миграциях

## Phase 2 — Rate limiting

- [ ] T206 Реализовать token bucket с инъекцией часов в `backend/app/rate_limit.py`
- [ ] T207 Подключить middleware/dependency с лимитами по эндпоинтам и ключу user/IP
- [ ] T208 Добавить headers `X-RateLimit-*`, `Retry-After`, `429`; исключить `/healthz`
- [ ] T209 Тесты: 31-е решение → 429, восстановление по времени, отдельный лимит auth

## Phase 3 — Логи

- [ ] T210 Реализовать `RequestIdMiddleware` и `X-Request-ID`
- [ ] T211 Реализовать JSON access-log и `JsonFormatter`, `LOG_LEVEL`, `LOG_FORMAT`
- [ ] T212 Маскирование чувствительных данных; тест отсутствия `initData`, токенов, email

## Phase 4 — Алерты

- [ ] T213 Добавить модель `Alert` и миграцию
- [ ] T214 Реализовать `AlertService` с dedupe/cooldown и правилами каналов/источников/действий/auth/бэкапа
- [ ] T215 Реализовать `AlertNotifier` (Telegram + webhook) и флаг доставки
- [ ] T216 API `GET /api/v1/alerts`, `POST /api/v1/alerts/{id}/ack`, объединение с summary
- [ ] T217 Тесты: cooldown, fake notifier, ack, отсутствие доставки при выключенном канале

## Verification

- [ ] T218 `./scripts/check.sh` зелёный, миграции и тесты проходят на чистой БД
- [ ] T219 Обновить README/env и `ORCHESTRATION.md`
