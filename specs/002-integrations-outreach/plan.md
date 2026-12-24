# Implementation Plan: 002 — Интеграции

**Branch**: `002-integrations-outreach` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)
**Grill**: [grill.md](./grill.md)

## Summary

Добавить слой интеграций с едиными адаптерами и явными live-флагами. Внешние вызовы
выполняются фоновыми worker-процессами после одобрения пакета. Все провайдеры имеют
мок-режим, классификацию ошибок, ретраи и аудит.

## Technical Context

- **Language**: Python 3.12, Node.js 24 (Playwright для форм)
- **Dependencies**: `httpx`, `respx` (dev), `google-api-python-client` + `google-auth-oauthlib`, `telethon`, `playwright`
- **Storage**: SQLite + Alembic (см. 004); локальные артефакты в `backend/data/artifacts/`
- **Config**: env + `.env.example`; live-флаги по каналам
- **Workers**: отдельный процесс `python -m app.worker` (или отдельные runner-функции в MVP)

## Architecture

```text
API (approve) → actions(status=queued) → worker loop
  ├─ HhKzSourceAdapter.search() → vacancies/events
  ├─ HunterProvider.enrich() → contacts/events
  ├─ GmailChannel.send() → actions(outreach_threads)
  ├─ GmailReplyProvider.sync() → vacancy status
  ├─ FormFiller.fill() → form_submissions + screenshot
  └─ TelegramSourceAdapter.monitor() / TelethonChannel.send()
```

Интерфейсы:

```python
class SourceAdapter(Protocol):
    name: str
    def sync(self, ctx: SyncContext) -> SyncResult: ...

class ContactProvider(Protocol):
    def find_contacts(self, domain: str, company: str) -> list[ContactCandidate]: ...

class OutreachChannel(Protocol):
    name: str
    def send(self, action: Action, payload: dict) -> SendResult: ...

class FormFiller(Protocol):
    ats: str
    def fill(self, action: Action, artifacts: list[Artifact]) -> FormResult: ...
```

## Env / Config

```text
HH_API_BASE=https://api.hh.ru
HH_HOST=hh.kz
HH_AREA=40
HH_USER_AGENT=jobsearch-agent/0.1 (you@example.com)
HH_ACCESS_TOKEN=
HH_REFRESH_TOKEN=
HH_RESUME_ID=
HH_APPLY_LIVE=false

HUNTER_API_KEY=
HUNTER_PLAN=free
HUNTER_MIN_CONFIDENCE=0.85
HUNTER_CACHE_TTL_DAYS=30

GMAIL_CLIENT_ID=
GMAIL_CLIENT_SECRET=
GMAIL_REFRESH_TOKEN=
GMAIL_FROM=
EMAIL_LIVE=false
EMAIL_DAILY_LIMIT=20

TG_API_ID=
TG_API_HASH=
TG_SESSION=
TG_CHANNELS=
TELEGRAM_LIVE=false
TELEGRAM_DAILY_LIMIT=7

FORMS_LIVE=false
FORMS_SUBMIT_MODE=manual
```

## Data changes

Добавить таблицы из `data-model.md` фичи 002; миграции ведутся через Alembic (004), поэтому
в `models.py` изменения идут вместе с ревизией. Расширить `actions`: `provider`,
`provider_message_id`, `attempts`, `next_retry_at`, `error_code`.

## Phases

1. **Каркас интеграций**: протоколы, режимы, live-флаги, таблицы, worker loop, тесты.
2. **hh.kz read-only**: поиск, нормализация, дедупликация, cursor, mock-тесты.
3. **Hunter.io**: домен, поиск контактов, верификация, кэш, квоты, risk flags.
4. **Gmail**: OAuth, dry-run, live send, thread tracking, reply sync, follow-up.
5. **Формы**: ATS-адаптеры, fill до Submit, скриншоты, needs_input/needs_manual, локальная тестовая форма.
6. **Telethon**: мониторинг каналов и DM по явному контакту, FloodWait, cursor.
7. **hh.kz apply**: OAuth, отклик, live-флаг; отдельный пилот на 1–2 вакансиях.

## Testing

- Unit: дедупликация, фильтры, маппинг ответов API, классификация ошибок.
- Contract: respx-моки hh.kz/Hunter/Gmail; fake Telethon.
- Integration: approve → worker → dry-run/live(mock) → action/outreach_thread/events.
- E2E: локальная тестовая форма Playwright (отдельный стенд), без реального ATS.
- Live smoke: ручные скрипты с `*_LIVE=true`, отдельный чек-лист, не в CI.

## Open TODOs (from grill)

- Создать отдельный Gmail-ящик и получить OAuth; до этого `EMAIL_LIVE=false`.
- Получить отдельный номер/аккаунт Telegram, `TG_API_ID`/`TG_API_HASH`/сессию; до этого
  `TELEGRAM_LIVE=false`.
- Решить по тарифу Hunter.io; по умолчанию `HUNTER_PLAN=free` (25 поисков/мес).

## Risks

- Блокировки/капча hh.kz и Telegram FloodWait → лимиты, backoff, отдельные аккаунты.
- Ошибки отправки с неопределённым результатом → `failed_unknown`, ручная проверка.
- Утечка токенов → env/Keychain, маскирование, .gitignore.
- Хрупкость селекторов форм → приоритет label/name/aria, скриншоты, ручной Submit.
