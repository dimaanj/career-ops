# TODO и приоритеты

Полная доска: [`ongoing/README.md`](ongoing/README.md). Спеки лежат в `ongoing/` с
приоритетом в имени папки (`P0-`, `P1-`, `P2-`), действия пользователя — в
`ongoing/user-actions/` с приоритетом в имени файла.

## P0 — сделать сейчас

- [ ] **Telegram-бот:** создать в `@BotFather`, указать `BOT_NAME`/`APP_BASE_URL`, решить по
  уведомлениям (`TELEGRAM_NOTIFY_APPROVALS`). → [`P0-telegram-bot-and-notifications.md`](ongoing/user-actions/P0-telegram-bot-and-notifications.md)
- [ ] **Gmail:** создать отдельный ящик и OAuth, `GMAIL_FROM`. До этого `EMAIL_LIVE=false`.
  → [`P0-gmail-mailbox.md`](ongoing/user-actions/P0-gmail-mailbox.md)
- [ ] **Telegram-агент:** отдельный номер/аккаунт, `TG_API_ID`/`TG_API_HASH`/сессия. До этого
  `TELEGRAM_LIVE=false`. → [`P0-telegram-agent-account.md`](ongoing/user-actions/P0-telegram-agent-account.md)
- [ ] **Hunter.io:** выбрать free (25/мес) или платный тариф; по умолчанию `HUNTER_PLAN=free`.
  → [`P0-hunter-tariff.md`](ongoing/user-actions/P0-hunter-tariff.md)

## P1 — следующий круг

- [ ] **VPS и домен:** подготовить хост/домен или выбрать туннель; решить по offsite-бэкапу.
  → [`P1-vps-domain.md`](ongoing/user-actions/P1-vps-domain.md)
- [ ] **KZ-источники:** список Telegram-каналов, решение по Taylor.kz/Staffing.kz.
  → [`P1-kz-job-sources.md`](ongoing/user-actions/P1-kz-job-sources.md)
- [ ] **hh.kz:** ручной отклик или авто-отклик через OAuth.
  → [`P1-hh-apply-mode.md`](ongoing/user-actions/P1-hh-apply-mode.md)

## P2 — можно отложить

- [ ] **RU-версия CV:** нужна ли отдельно от EN-версии.
  → [`P2-ru-cv-version.md`](ongoing/user-actions/P2-ru-cv-version.md)
- [ ] **Остальные решения:** `cloudflared` vs `ngrok`/VPS, TTL `initData`, шифрование токенов,
  блокирующий аудит, E2E shards, SSE-лимит, синхронизация с career-ops.
  → [`P2-other-decisions.md`](ongoing/user-actions/P2-other-decisions.md)

## Спеки (реализует агент)

Порядок: **P0-002 → P0-003 → P0-004 → P1-005 → P1-006 → P1-007**.

| Приоритет | Спека | Что |
|---|---|---|
| P0 | `ongoing/P0-002-db-observability/` | Alembic, rate limiting, логи, алерты |
| P0 | `ongoing/P0-003-sse-e2e-isolation/` | SSE-тесты, reset endpoint, CI shards |
| P0 | `ongoing/P0-004-telegram-real-auth-tunnel/` | строгий auth, бот, HTTPS-туннель |
| P1 | `ongoing/P1-005-integrations-outreach/` | hh.kz, Telethon, Hunter, Gmail, формы |
| P1 | `ongoing/P1-006-production-quality/` | Docker/Caddy, бэкапы, lint/coverage |
| P1 | `ongoing/P1-007-career-ops-profile-kz/` | career-ops профиль и KZ-адаптеры |

## Зафиксировано

- CV: `/Users/Dzmitry_Tamashevich/work/smn/career-docs/2026-12-interview-prep/01-cv/cv-fullstack-2026-12-en.md`
- Стек: TypeScript/React/Next.js + Node.js/NestJS; вторично Java/Spring (2019–2021).
- Цель: $4 000 net/мес. Просить ~$5 100 gross (~2 350 000 ₸) в обычной компании или
  ~$4 530 gross (~2 090 000 ₸) в резиденте Astana Hub.
