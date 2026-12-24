# P0 — Telegram-бот: имя, URL, уведомления

**Приоритет:** P0
**Блокирует:** `ongoing/P0-004-telegram-real-auth-tunnel/`

## Что сделать

- [ ] Создать бота в `@BotFather`, получить `BOT_TOKEN`.
- [ ] Зафиксировать `BOT_NAME` (username бота).
- [ ] Поднять HTTPS-туннель или указать домен, записать `APP_BASE_URL`.
- [ ] В `@BotFather` настроить кнопку меню Mini App на `APP_BASE_URL`.
- [ ] Решить: нужны ли уведомления о новых апрувах в Telegram (`TELEGRAM_NOTIFY_APPROVALS`).

## Решение по уведомлениям

- Вариант A (рекомендуется): включить уведомления владельцу в `ADMIN_CHAT_ID` о новом
  апруве и ошибке действия. Без ПДн и текстов писем.
- Вариант B: только кнопка открытия Mini App, без push-уведомлений.

По умолчанию до ответа: `TELEGRAM_NOTIFY_APPROVALS=false`.

## Куда записать

`backend/.env` (не коммитить): `BOT_TOKEN`, `BOT_NAME`, `APP_BASE_URL`, `ADMIN_CHAT_ID`,
`ALLOWED_TELEGRAM_IDS`, `TELEGRAM_NOTIFY_APPROVALS`.
