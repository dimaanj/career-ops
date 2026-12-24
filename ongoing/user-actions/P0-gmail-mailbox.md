# P0 — Отдельный Gmail-ящик для агента

**Приоритет:** P0
**Блокирует:** live-отправку писем в `ongoing/P1-005-integrations-outreach/`

## Что сделать

- [ ] Создать отдельный Gmail-ящик (не личный).
- [ ] В Google Cloud создать OAuth-клиент и получить `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`.
- [ ] Пройти OAuth с scopes `gmail.send` и `gmail.readonly`, получить refresh token.
- [ ] Заполнить `GMAIL_FROM`, `GMAIL_REFRESH_TOKEN` в `backend/.env` (не коммитить).
- [ ] Решить, нужен ли отдельный домен/алиас для писем.

## Правила

- Отправка возможна только при `EMAIL_LIVE=true` и подтверждённом апруве.
- Дневной лимит: 20–25 писем; в письме — кто пишет и как отказаться.
- До настройки `EMAIL_LIVE=false`.

## Куда записать

`backend/.env`: `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, `GMAIL_REFRESH_TOKEN`,
`GMAIL_FROM`, `EMAIL_LIVE`, `EMAIL_DAILY_LIMIT`.
