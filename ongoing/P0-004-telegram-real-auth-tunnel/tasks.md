# Tasks: 004 — Telegram-бот, HTTPS-туннель, auth

**Input**: `ongoing/P0-004-telegram-real-auth-tunnel/`

## Phase 1 — Строгий режим и auth

- [ ] T401 Добавить `APP_ENV`, `APP_BASE_URL`, `ADMIN_CHAT_ID`, `TELEGRAM_BOT_ENABLED` в `backend/app/config.py` и `.env.example`
- [ ] T402 Запретить старт при `APP_ENV=production` и `DEV_MODE=true`; добавить тест
- [ ] T403 Добавить security headers middleware (CSP, X-Content-Type-Options, Referrer-Policy, HSTS за HTTPS)
- [ ] T404 Расширить тесты `initData`: будущая дата, пустой hash, битый user JSON, отсутствие user.id
- [ ] T405 Запретить логирование `initData` и токенов; проверить тестом

## Phase 2 — Telegram-бот

- [ ] T406 Добавить зависимость и модуль `backend/app/bot.py` с `/start`, `/app`, `/status`
- [ ] T407 Реализовать кнопку `web_app` на `APP_BASE_URL` и allowlist-проверку
- [ ] T408 Добавить fake Bot API и тесты: кнопка, отказ чужому ID, отключённый бот
- [ ] T409 Опционально: webhook endpoint с secret token и тестом
- [ ] T419 TODO: создать бота в `@BotFather`, задать `BOT_NAME`/`BOT_TOKEN`/`APP_BASE_URL` и проверить кнопку меню
- [ ] T420 TODO: решить по `TELEGRAM_NOTIFY_APPROVALS`; при включении слать уведомление в `ADMIN_CHAT_ID` без ПДн и текстов писем

## Phase 3 — HTTPS-туннель и документация

- [ ] T410 Написать `scripts/dev-tunnel.sh` (cloudflared, проверка наличия, вывод URL)
- [ ] T411 Написать `scripts/telegram_smoke.sh` (HTTPS health, страница, скрипт Telegram)
- [ ] T412 Написать `docs/TELEGRAM_SETUP.md` с BotFather, меню, туннелем и чек-листом устройств

## Phase 4 — Строгий E2E

- [ ] T413 Добавить `frontend/e2e/initData.ts` и Playwright-проект `strict-auth`
- [ ] T414 Тест: валидный подписанный `initData` открывает обзор (200)
- [ ] T415 Тесты: без `initData` и с испорченным `initData` UI показывает ошибку (401)
- [ ] T416 Тест: валидная подпись с чужим ID → 403

## Verification

- [ ] T417 `./scripts/check.sh` зелёный; dev и строгий E2E проходят
- [ ] T418 Ручной smoke на iOS/Android/Desktop отмечен в `docs/TELEGRAM_SETUP.md`
