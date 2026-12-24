# Backend — Job Search Mini App API

FastAPI + SQLAlchemy + SQLite. Python 3.12+ через `uv`.

## Запуск

```bash
uv sync --extra dev
cp .env.example .env
uv run alembic upgrade head   # или из корня репозитория: ./scripts/db_migrate.sh
uv run uvicorn app.main:app --reload --port 8000
```

Схема БД управляется только Alembic: `create_app()` не вызывает
`Base.metadata.create_all`. Миграции нужно применять до старта API
(`alembic upgrade head`), иначе `/readyz` вернёт `503`, а запросы к БД будут
падать из-за отсутствующих таблиц. Для dev-БД можно откатить последнюю
ревизию через `uv run alembic downgrade -1`.

API рассчитан на один процесс uvicorn (без `--workers > 1`). Состояние
rate limiter хранится в памяти процесса и не разделяется между воркерами;
для нескольких процессов позже потребуется общий стор (например, Redis).

## Переменные окружения

| Переменная | Назначение | По умолчанию |
|---|---|---|
| `BOT_TOKEN` | Токен бота для проверки `initData` | пусто |
| `ALLOWED_TELEGRAM_IDS` | Разрешённые Telegram ID через запятую | пусто |
| `DEV_MODE` | Разрешить dev-пользователя без `initData` | `false` |
| `DEV_USER_ID` | ID dev-пользователя | `1` |
| `INIT_DATA_TTL_SECONDS` | Срок жизни `initData` | `3600` |
| `DATABASE_URL` | SQLite URL | `sqlite:///./data/app.db` |
| `CORS_ORIGINS` | Разрешённые origins | localhost:5173 и др. |
| `SEED_DEMO` | Создать демо-данные при первом старте | `true` |
| `EXECUTION_MODE` | `simulated` — апрув не отправляет реально | `simulated` |
| `APP_ENV` | Окружение приложения; при `production` test reset отключён | `development` |
| `SSE_POLL_SECONDS` | Интервал опроса БД в SSE-потоке, секунд (`> 0`) | `1.0` |
| `SSE_HEARTBEAT_SECONDS` | Интервал heartbeat `: heartbeat` при простое, секунд (`> 0`) | `15.0` |
| `E2E_TEST_MODE` | Включить test-only `POST /api/v1/test/reset`; вне E2E — `false` | `false` |
| `E2E_RESET_TOKEN` | Токен для `X-E2E-Token` на test reset; пусто — reset всегда `403` | пусто |
| `LOG_FORMAT` | Формат логов: `json` (production) или `text` (dev) | `json` |
| `LOG_LEVEL` | Уровень логирования | `INFO` |
| `RATE_LIMIT_DEFAULT` | Лимит запросов/мин на остальные `/api/v1/*` | `120` |
| `RATE_LIMIT_DECISIONS` | Лимит решений апрувов, запросов/мин | `30` |
| `RATE_LIMIT_ARTIFACT_EDIT` | Лимит правок артефактов, запросов/мин | `60` |
| `RATE_LIMIT_SETTINGS` | Лимит запросов к `/api/v1/settings`, запросов/мин | `10` |
| `RATE_LIMIT_AUTH_FAIL` | Лимит неудачных 401/403 с одного IP, запросов/мин | `20` |
| `RATE_LIMIT_SSE_CONNECTIONS` | Одновременных SSE-подключений на пользователя | `5` |
| `TELEGRAM_BOT_ENABLED` | Включить доставку алертов в Telegram | `false` |
| `ADMIN_CHAT_ID` | Telegram chat id владельца для алертов | пусто |
| `ALERT_WEBHOOK_URL` | Webhook для алертов; пусто — выключен | пусто |

## Эндпоинты

Все `/api/v1/*` требуют `X-Telegram-Init-Data` (в `DEV_MODE=true` заголовок можно не передавать).

- `GET /healthz`
- `GET /readyz` — проверка `SELECT 1` и соответствия ревизии Alembic `head` (без авторизации; `503`, если БД недоступна или миграции не применены)
- `GET /api/v1/summary`
- `GET /api/v1/vacancies?status=&source=&q=&limit=&offset=`
- `GET /api/v1/vacancies/{id}`
- `GET /api/v1/vacancies/{id}/events`
- `GET /api/v1/approvals?status=pending`
- `GET /api/v1/approvals/{id}`
- `POST /api/v1/approvals/{id}/artifacts/{artifact_id}/edit`
- `POST /api/v1/approvals/{id}/decision`
- `GET /api/v1/runs`
- `GET /api/v1/sources`
- `GET /api/v1/channels`
- `GET /api/v1/events/stream` — SSE: `Last-Event-ID`/`last_event_id`, `stream.connected`,
  heartbeat; лимит одновременных соединений — `RATE_LIMIT_SSE_CONNECTIONS`
- `POST /api/v1/test/reset` — test-only сброс БД и лимитов, только при
  `E2E_TEST_MODE=true` и `APP_ENV != production`, заголовок `X-E2E-Token`
  (`200 {"status": "reset"}`, `403` неверный/пустой токен, `404` режим выключен)
- `GET/PUT /api/v1/settings`
- `GET /api/v1/alerts?active=true` — список алертов (`{"items": [...]}`), `active=true` — только с `ack_at IS NULL`
- `POST /api/v1/alerts/{id}/ack` — подтвердить алерт; `404`, если алерт не найден

Контракт и коды ошибок: `specs/001-telegram-mini-app/contracts/api.md`.

## Rate limiting и логи

- Ключ лимита — Telegram user id для аутентифицированного запроса, иначе IP клиента.
- Отдельные политики: решения (`POST /api/v1/approvals/{id}/decision`), правка
  артефактов (`POST /api/v1/approvals/{id}/artifacts/{artifact_id}/edit`),
  `/api/v1/settings`, SSE-подключения (`GET /api/v1/events/stream`), неудачные
  401/403 и общий лимит для остальных `/api/v1/*`.
- `/healthz` и `/readyz` не ограничиваются.
- При превышении: `429`, JSON `{"detail": ...}`, `Retry-After` (округлён вверх
  до секунд) и заголовки `X-RateLimit-Limit`, `X-RateLimit-Remaining`,
  `X-RateLimit-Reset`. Заголовки `X-RateLimit-*` возвращаются и на разрешённых
  ответах. Отклонённый запрос решения не создаёт action и не меняет approval.
- Каждый запрос получает/возвращает `X-Request-ID` (входящее безопасное
  значение или UUID4). Access-log пишется через `app.access` в JSON/text и
  содержит `timestamp`, `level`, `logger`, `event`, `request_id`, `method`,
  `path`, `status`, `duration_ms`, `user_id` (только Telegram ID или `null`) и
  `error_type` при ошибке. `X-Telegram-Init-Data`, токены, тела запросов, email
  и тексты сообщений в логи не попадают.

## Алерты

Алерты хранятся в таблице `alerts` (`type`, `severity`, `dedupe_key`, `message`,
`payload`, `created_at`, `delivered_at`, `ack_at`). Повторное срабатывание с тем
же `dedupe_key` в течение 15 минут не создаёт и не доставляет новый алерт.
Правила: статусы каналов (`limit_reached`/`error`/`paused`), источников
(`rate_limited`/`error`), серия `action.failed >= 3` за 15 минут, всплеск
ошибок авторизации `>= 20` за 5 минут, а также публичные хелперы
`raise_backup_failed_alert` / `raise_migration_failed_alert` (и методы
`AlertService.raise_backup_failed` / `raise_migration_failed`).

Доставка выключена по умолчанию: при `TELEGRAM_BOT_ENABLED=false` и пустом
`ALERT_WEBHOOK_URL` алерт сохраняется в БД и логируется (`alert.raised`,
`delivered_at = null`). Telegram отправляется через Bot API только при
`TELEGRAM_BOT_ENABLED=true` и заданных `BOT_TOKEN`/`ADMIN_CHAT_ID`; webhook — при
непустом `ALERT_WEBHOOK_URL`. Ошибки доставки не ломают запрос и логируются без
секретов. `GET /api/v1/summary` сохраняет прежнюю форму `alerts` (`type`,
`channel`, `message`) и объединяет активные сохранённые алерты с вычисленными
алертами каналов/источников без дублей.

## Тесты

```bash
uv run pytest
```

Тестовая фикстура поднимает временную SQLite-БД через `alembic upgrade head`
(без `Base.metadata.create_all`).

Покрытие: HMAC/срок/allowlist `initData`, summary, фильтры вакансий, детали,
approvals, approve/skip/regenerate/edit, идемпотентность, конфликты версий, settings,
SSE (`Last-Event-ID`, heartbeat, лимит соединений, disconnect) и test-only reset.
