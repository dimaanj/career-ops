# Tasks: 002 — Alembic, rate limiting, логи, алерты

**Input**: `ongoing/P0-002-db-observability/`

## Phase 1 — Alembic

- [x] T201 Добавить `alembic` в `backend/pyproject.toml`, создать `alembic.ini`, `alembic/env.py`
- [x] T202 Создать начальную ревизию `0001_initial` под текущие модели
- [x] T203 Убрать `create_all` из production-пути `main.py`; добавить `scripts/db_migrate.sh`
- [x] T204 Обновить тестовую фикстуру: `alembic upgrade head` на временной БД
- [x] T205 Тесты upgrade/downgrade/upgrade и `/readyz` при неприменённых миграциях

## Phase 2 — Rate limiting

- [x] T206 Реализовать token bucket с инъекцией часов в `backend/app/rate_limit.py`
- [x] T207 Подключить middleware/dependency с лимитами по эндпоинтам и ключу user/IP
- [x] T208 Добавить headers `X-RateLimit-*`, `Retry-After`, `429`; исключить `/healthz`
- [x] T209 Тесты: 31-е решение → 429, восстановление по времени, отдельный лимит auth

## Phase 3 — Логи

- [x] T210 Реализовать `RequestIdMiddleware` и `X-Request-ID`
- [x] T211 Реализовать JSON access-log и `JsonFormatter`, `LOG_LEVEL`, `LOG_FORMAT`
- [x] T212 Маскирование чувствительных данных; тест отсутствия `initData`, токенов, email

## Phase 4 — Алерты

- [x] T213 Добавить модель `Alert` и миграцию
- [x] T214 Реализовать `AlertService` с dedupe/cooldown и правилами каналов/источников/действий/auth/бэкапа
- [x] T215 Реализовать `AlertNotifier` (Telegram + webhook) и флаг доставки
- [x] T216 API `GET /api/v1/alerts`, `POST /api/v1/alerts/{id}/ack`, объединение с summary
- [x] T217 Тесты: cooldown, fake notifier, ack, отсутствие доставки при выключенном канале

## Verification

- [x] T218 `./scripts/check.sh` зелёный, миграции и тесты проходят на чистой БД
- [x] T219 Обновить README/env и `ORCHESTRATION.md`
- [x] T220 Обновить `frontend/playwright.config.ts`: применять `alembic upgrade head` до старта uvicorn и проверить регрессию 4 E2E-сценариев

## Review P2 follow-ups (не блокируют 002)

- [ ] P2-1: требовать явный `event` в логах или задокументировать fallback без PII.
- [ ] P2-2: считать доставку алерта успешной только при явном `True`.
- [ ] P2-3: подключить helper'ы action/backup/migration failure к реальным путям
  исполнения в задачах deploy/executor.
- [ ] P2-4: добавить TTL/eviction для in-memory карт и trusted-proxy IP.
- [ ] P2-5: усилить тесты побочных эффектов 429 и реального SSE lifecycle.
- [ ] P2-6: убрать или обосновать тестовые алиасы в observability/rate_limit/alerts.
- [ ] P2-7: задокументировать backup/stamp для старой БД, `/readyz` и `/alerts` в
  контракте API, вынести доставку алертов в фон.
