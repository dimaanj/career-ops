# Ongoing: спеки, приоритеты и действия пользователя

Здесь лежит всё, что ещё предстоит сделать после MVP (`specs/001-telegram-mini-app`).

Приоритет стоит в имени папки или файла, поэтому сортировка по имени сразу показывает
порядок работы:

- **P0** — делать сейчас; без этого следующий этап агента заблокирован или небезопасен.
- **P1** — следующий круг после P0.
- **P2** — можно отложить, не блокирует MVP.

## Спеки (реализует агент)

| Приоритет | Спека | Что внутри | Порядок |
|---|---|---|---|
| P0 | `P0-002-db-observability/` | Alembic, rate limiting, JSON-логи, алерты | 1 |
| P0 | `P0-003-sse-e2e-isolation/` | `Last-Event-ID`, heartbeat, reset для E2E, CI shards | 2 |
| P0 | `P0-004-telegram-real-auth-tunnel/` | строгий auth, security headers, бот, HTTPS-туннель | 3 |
| P1 | `P1-005-integrations-outreach/` | hh.kz, Telethon, Hunter.io, Gmail, формы | 4 |
| P1 | `P1-006-production-quality/` | Docker/Caddy, бэкапы, ruff/mypy/ESLint/coverage | 5 |
| P1 | `P1-007-career-ops-profile-kz/` | профиль career-ops (CV/TS/React/Node) и KZ-адаптеры | 6 |

Порядок реализации: **P0-002 → P0-003 → P0-004 → P1-005 → P1-006 → P1-007**.

Каждая спека содержит `grill.md`, `spec.md`, `plan.md`, `tasks.md`.

## Действия пользователя (не агент)

Это шаги, которые нужно сделать вам, чтобы live-режимы и деплой стали возможны.

| Приоритет | Файл | Что сделать | Что разблокирует |
|---|---|---|---|
| P0 | `user-actions/P0-telegram-bot-and-notifications.md` | создать бота, указать `BOT_NAME`/`APP_BASE_URL`, решить по уведомлениям | `P0-004` |
| P0 | `user-actions/P0-gmail-mailbox.md` | создать отдельный Gmail-ящик и OAuth | `P1-005` Gmail |
| P0 | `user-actions/P0-telegram-agent-account.md` | отдельный номер и аккаунт Telegram + `api_id/hash` | `P1-005` Telethon |
| P0 | `user-actions/P0-hunter-tariff.md` | выбрать free (25/мес) или платный тариф | `P1-005` Hunter |
| P1 | `user-actions/P1-vps-domain.md` | подготовить VPS и домен для HTTPS | `P1-006` deploy |
| P1 | `user-actions/P1-kz-job-sources.md` | список KZ-каналов, решение по Taylor/Staffing | `P1-007` KZ |
| P1 | `user-actions/P1-hh-apply-mode.md` | решить: ручной отклик или авто-отклик hh.kz | `P1-005` apply |
| P2 | `user-actions/P2-ru-cv-version.md` | решить, нужна ли RU-версия CV | `P1-007` CV |
| P2 | `user-actions/P2-other-decisions.md` | остальные мелкие решения из grill-сессий | разные |

## Как читать приоритеты

- Если у задачи `P0`, её лучше закрыть до запуска соответствующего live-режима или
  деплоя. Пока действие не сделано, соответствующий флаг остаётся `false`.
- `P1` можно делать параллельно с реализацией спеку агента, но до production-запуска
  или live-интеграций.
- `P2` не блокирует разработку и MVP.

## Сводка по умолчаниям

- Gmail: `EMAIL_LIVE=false`, пока нет отдельного ящика.
- Telegram: `TELEGRAM_LIVE=false`, пока нет отдельного аккаунта.
- Hunter: `HUNTER_PLAN=free` до решения.
- Уведомления бота: `TELEGRAM_NOTIFY_APPROVALS=false` до подтверждения.
- Production: `DEV_MODE=false`, `SEED_DEMO=false`, `APP_ENV=production`.
