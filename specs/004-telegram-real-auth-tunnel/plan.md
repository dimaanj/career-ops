# Implementation Plan: 004 — Telegram-бот, HTTPS-туннель, auth

**Branch**: `004-telegram-real-auth-tunnel` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)
**Grill**: [grill.md](./grill.md)

## Summary

Сохранить существующую проверку `initData` и dev-режим для тестов. Добавить строгий
production-режим, security headers, отдельный процесс Telegram-бота с кнопкой Mini App,
скрипт HTTPS-туннеля, строгие E2E-тесты с реально подписанным `initData` и чек-лист
проверки на устройствах.

## Technical Context

- Backend: FastAPI middleware + dependency `get_current_user` (уже есть)
- Bot: `aiogram` 3.x или Python-обёртка над Telegram Bot API через `httpx` (рекомендуется `aiogram`)
- Tunnel: `cloudflared` (внешний бинарник), скрипт `scripts/dev-tunnel.sh`
- E2E: Playwright `page.addInitScript` подставляет `window.Telegram.WebApp.initData`
- Node helper для HMAC в тестах: `frontend/e2e/initData.ts`

## Changes

### Backend

1. `config.py`: добавить `app_env` (`development|staging|production`), `app_base_url`,
   `admin_chat_id`, `telegram_bot_enabled`, `bot_polling_timeout`.
2. `main.py`:
   - валидация `dev_mode and app_env == "production"` → `RuntimeError` на старте;
   - middleware security headers;
   - опциональный запуск бота как отдельного процесса (не внутри API).
3. `auth.py`/`deps.py`: существующая проверка; добавить тесты на будущую дату, пустой hash,
   битый JSON, отсутствие user.id; не логировать `initData`.
4. `app/bot.py`: обработчики `/start`, `/app`, `/status`; кнопка `web_app`; allowlist;
   запуск polling; fake API для тестов.
5. `app/routers/telegram.py` (опционально): webhook endpoint с проверкой
   `X-Telegram-Bot-Api-Secret-Token`.

### Frontend / E2E

1. `frontend/e2e/initData.ts`: генерация telergam initData в Node (crypto.createHmac).
2. Playwright projects:
   - `dev`: backend `DEV_MODE=true` (текущие тесты);
   - `strict-auth`: backend `DEV_MODE=false`, `BOT_TOKEN=e2e-bot-token`,
     `ALLOWED_TELEGRAM_IDS=42`, `APP_ENV=staging`; тесты с `page.addInitScript`.
3. Проверка UI при 401: баннер ошибки, без белого экрана.

### Docs / scripts

- `docs/TELEGRAM_SETUP.md` — BotFather, токен, меню, туннель, allowlist, проверка устройств.
- `scripts/dev-tunnel.sh` — проверка `cloudflared`, запуск, вывод URL.
- `scripts/telegram_smoke.sh` — health, HTML `<title>`, наличие telegram-web-app.js.

## Env

```text
APP_ENV=development
APP_BASE_URL=https://<tunnel>.trycloudflare.com
BOT_NAME=
BOT_TOKEN=
ALLOWED_TELEGRAM_IDS=
ADMIN_CHAT_ID=
TELEGRAM_BOT_ENABLED=false
TELEGRAM_NOTIFY_APPROVALS=false
DEV_MODE=true
INIT_DATA_TTL_SECONDS=3600
```

## TODO (from grill)

- Создать бота в `@BotFather`, зафиксировать `BOT_NAME`, `BOT_TOKEN`, `APP_BASE_URL`.
- Решить, включать ли `TELEGRAM_NOTIFY_APPROVALS=true`; до подтверждения — `false`.
- Выбрать туннель: по умолчанию `cloudflared`; альтернативы `ngrok`/VPS+Caddy.
- Подтвердить TTL `initData` 3600 секунд.

## Testing

- Unit: `validate_init_data` (валид, просрочен, будущее, плохой hash, нет user.id).
- Bot: fake Telegram API — `/start` кнопка, отказ чужому ID, `/status`.
- E2E: strict-auth проект (200/401/403), dev-проект остаётся.
- Manual: `docs/TELEGRAM_SETUP.md` чек-лист на iOS/Android/Desktop.

## Security

- CSP: `default-src 'self'; script-src 'self' https://telegram.org; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'self' https://web.telegram.org https://*.telegram.org`.
- `Strict-Transport-Security` включать только за HTTPS (прокси/туннель).
- Не логировать `initData`, `BOT_TOKEN`, `ADMIN_CHAT_ID`.
