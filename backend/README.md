# Backend — Job Search Mini App API

FastAPI + SQLAlchemy + SQLite. Python 3.12+ через `uv`.

## Запуск

```bash
uv sync --extra dev
cp .env.example .env
uv run uvicorn app.main:app --reload --port 8000
```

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

## Эндпоинты

Все `/api/v1/*` требуют `X-Telegram-Init-Data` (в `DEV_MODE=true` заголовок можно не передавать).

- `GET /healthz`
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
- `GET /api/v1/events/stream`
- `GET/PUT /api/v1/settings`

Контракт и коды ошибок: `specs/001-telegram-mini-app/contracts/api.md`.

## Тесты

```bash
uv run pytest
```

Покрытие: HMAC/срок/allowlist `initData`, summary, фильтры вакансий, детали,
approvals, approve/skip/regenerate/edit, идемпотентность, конфликты версий, settings.
