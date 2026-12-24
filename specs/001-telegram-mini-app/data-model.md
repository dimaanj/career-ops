# Data Model: Telegram Mini App

## Entities

### Vacancy

| Field | Type | Notes |
|---|---|---|
| id | integer PK | |
| title | string | |
| company | string | |
| source | string | `hh.kz`, `telegram`, `remoteok`, ... |
| url | string | |
| description | text | |
| score | integer | 0-100 |
| status | string | see state machine |
| salary | string | optional |
| location | string | optional |
| channel | string | preferred outreach channel |
| created_at / updated_at | datetime | UTC |

### Contact

`id`, `vacancy_id`, `name`, `role`, `email`, `telegram`, `linkedin_url`, `source`,
`confidence` (0-1), `verified` (bool).

### Artifact

`id`, `vacancy_id`, `contact_id` (nullable), `type` (`cover_letter`, `email`, `telegram_dm`,
`cv_diff`, `form_answers`), `content`, `version`, `created_at`.

### Approval

`id`, `vacancy_id`, `contact_id` (nullable), `channel`, `status` (`pending`, `approved`,
`skipped`), `artifact_version`, `risk_flags` (JSON list), `decision_key` (nullable),
`decision_response` (JSON, nullable), `created_at`, `decided_at`, `comment`.

### Action

`id`, `vacancy_id`, `contact_id` (nullable), `channel`, `idempotency_key` (unique),
`status` (`queued`, `sent`, `failed`), `sent_at`, `error`.

### Event

`id`, `vacancy_id` (nullable), `type`, `message`, `payload` (JSON), `created_at`.

### Run, Source, Channel

- `Run`: `id`, `status`, `started_at`, `finished_at`, `summary`.
- `Source`: `id`, `name`, `status`, `last_sync_at`, `detail`.
- `Channel`: `id`, `name`, `status`, `daily_limit`, `used_today`.

### Setting

`key` PK, `value` JSON. Defaults: `profile_name`, limits, `suppressions`.

## Vacancy State Machine

```text
found → matched → enriched → draft_ready → approved → sending → sent
                                                  ↘ failed
sent → replied | interview | rejected | no_response
found | matched | enriched | draft_ready → skipped | archived
```

MVP uses `approved → sent` directly in simulated mode. `draft_ready` vacancies have a
pending approval package.

## Approval Transitions

- `pending` + `approve` → `approved` (creates Action, Vacancy becomes `sent` in simulated mode).
- `pending` + `skip` → `skipped` (Vacancy becomes `skipped`).
- `pending` + `regenerate` → `pending` (artifact versions increment).
- `pending` + `edit` → `pending` (artifact content and version update).
- Decided approval + new key → `409 Conflict`.
- Same `idempotency_key` → cached response, `200 OK`.
