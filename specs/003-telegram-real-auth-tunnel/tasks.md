# Tasks: 003 — Telegram-бот, HTTPS-туннель, auth

**Input**: `specs/003-telegram-real-auth-tunnel/`

## Phase 1 — Строгий режим и auth

- [ ] T301 Добавить `APP_ENV`, `APP_BASE_URL`, `ADMIN_CHAT_ID`, `TELEGRAM_BOT_ENABLED` в `backend/app/config.py` и `.env.example`
- [ ] T302 Запретить старт при `APP_ENV=production` и `DEV_MODE=true`; добавить тест
- [ ] T303 Добавить security headers middleware (CSP, X-Content-Type-Options, Referrer-Policy, HSTS за HTTPS)
- [ ] T304 Расширить тесты `initData`: будущая дата, пустой hash, битый user JSON, отсутствие user.id
- [ ] T305 Запретить логирование `initData` и токенов; проверить тестом

## Phase 2 — Telegram-бот

- [ ] T306 Добавить зависимость и модуль `backend/app/bot.py` с `/start`, `/app`, `/status`
- [ ] T307 Реализовать кнопку `web_app` на `APP_BASE_URL` и allowlist-проверку
- [ ] T308 Добавить fake Bot API и тесты: кнопка, отказ чужому ID, отключённый бот
- [ ] T309 Опционально: webhook endpoint с secret token и тестом
- [ ] T319 TODO: создать бота в `@BotFather`, задать `BOT_NAME`/`BOT_TOKEN`/`APP_BASE_URL` и проверить кнопку меню
- [ ] T320 TODO: решить по `TELEGRAM_NOTIFY_APPROVALS`; при включении слать уведомление в `ADMIN_CHAT_ID` без ПДн и текстов писем

## Phase 3 — HTTPS-туннель и документация

- [ ] T310 Написать `scripts/dev-tunnel.sh` (cloudflared, проверка наличия, вывод URL)
- [ ] T311 Написать `scripts/telegram_smoke.sh` (HTTPS health, страница, скрипт Telegram)
- [ ] T312 Написать `docs/TELEGRAM_SETUP.md` с BotFather, меню, туннелем и чек-листом устройств

## Phase 4 — Строгий E2E

- [ ] T313 Добавить `frontend/e2e/initData.ts` и Playwright-проект `strict-auth`
- [ ] T314 Тест: валидный подписанный `initData` открывает обзор (200)
- [ ] T315 Тесты: без `initData` и с испорченным `initData` UI показывает ошибку (401)
- [ ] T316 Тест: валидная подпись с чужим ID → 403

## Verification

- [ ] T317 `./scripts/check.sh` зелёный; dev и строгий E2E проходят
- [ ] T318 Ручной smoke на iOS/Android/Desktop отмечен в `docs/TELEGRAM_SETUP.md`
