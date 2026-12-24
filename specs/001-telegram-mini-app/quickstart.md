# Quickstart: Telegram Mini App

## Backend

```bash
cd backend
uv sync --extra dev
cp .env.example .env
uv run uvicorn app.main:app --reload --port 8000
```

Проверка: `curl http://127.0.0.1:8000/healthz` → `{"status":"ok"}`.
Swagger: `http://127.0.0.1:8000/docs`.
Тесты: `uv run pytest`.

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Открыть `http://127.0.0.1:5173`. В dev-режиме без Telegram UI использует демо-пользователя,
если backend запущен с `DEV_MODE=true`.

## Telegram

1. Создать бота через `@BotFather` и получить токен.
2. Указать в `backend/.env`: `BOT_TOKEN=...`, `ALLOWED_TELEGRAM_IDS=<ваш id>`.
3. Поднять HTTPS-туннель на frontend/backend (например, `cloudflared tunnel --url http://127.0.0.1:8000`).
4. В `@BotFather` установить кнопку меню Mini App на HTTPS-URL.
5. Открыть Mini App из Telegram. Frontend передаёт `initData` в `X-Telegram-Init-Data`.

## Production build

```bash
cd frontend && npm run build
cd ../backend && uv run uvicorn app.main:app --port 8000
```

Если существует `frontend/dist`, backend раздаёт собранный frontend с `/`.
