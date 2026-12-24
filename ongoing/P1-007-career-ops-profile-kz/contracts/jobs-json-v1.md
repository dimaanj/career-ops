# Contract: career-ops-kz local parsers and setup (007)

Base: repository root. Parsers are stdlib-only Python 3.9+ scripts copied into
`career-ops/local/kz/` by `scripts/setup-career-ops.sh`.

## jobs-json-v1 stdout

On success (exit 0), each parser prints only valid JSON to stdout:

- Array of job objects, or
- `{"jobs": [job, ...]}`, or
- `{"results": [job, ...]}`.

Job object fields:

| Field | Required | Notes |
|---|---|---|
| `title` | yes | non-empty string |
| `url` | yes | canonical http(s) URL, no fragment/tracking params |
| `company` | recommended | string |
| `location` | recommended | string |
| `postedAt` | optional | ISO date/epoch/date string accepted by career-ops |
| `description` | optional | plain text, no PII |
| `source` | optional | e.g. `hh.kz`, `astanahub`, `workbench`, `telegram` |
| `channel` / `message_url` | optional | preserved for Telegram feed when present |

Rules:

- Deduplicate within one run by canonical URL (fallback: normalized company+title when
  URL missing, but URL is required in output).
- Deterministic output order (sort by canonical URL or `postedAt`, URL; stable between runs).
- On failure print a single clear error line to stderr and exit non-zero; do not print
  partial JSON to stdout.
- Never log tokens, cookies, full personal data, or bypass captcha/login.

### Canonical URL rule

Lowercase scheme/host; drop fragment; drop tracking query params (`utm_*`, `ref`, `from`,
`hhtmFrom`, `trk`, `click_id`); sort remaining query params; remove trailing slash except
root; keep meaningful job id path/query (e.g. `hh.kz/vacancy/1001`).

## Parser CLI contract

```text
python3 local/kz/hh-kz-jobs.py [--input PATH] [--base-url URL] [--max-pages N] [--timeout S]
python3 local/kz/astana-hub-jobs.py [--input PATH] [--base-url URL] [--max-pages N] [--timeout S]
python3 local/kz/workbench-kz-jobs.py [--input PATH] [--base-url URL] [--max-pages N] [--timeout S] [--remote-only|--all]
python3 local/kz/telegram-kz-feed.py [--input PATH]
```

- `--input PATH` reads an offline fixture (JSON for hh/telegram, HTML for Astana
  Hub/Workbench); no network calls in tests.
- Without `--input`, fetch live with bounded pages (default max 1–3, hard cap in code) and
  timeout; HTTP/captcha/parse errors → stderr + exit 1.
- `telegram-kz-feed.py` default path precedence: `--input` → `$KZ_TELEGRAM_FEED` →
  `backend/data/feeds/telegram-kz.json` relative to repo root; missing/invalid → exit 1.

## Telegram feed JSON

Array of items or `{"items": [...]}` / `{"jobs": [...]}`. Item fields: `title`, `url` or
`message_url` (at least one), optional `company`, `location`, `postedAt`, `description`,
`channel`, `message_url`. Output preserves `channel`/`message_url` in job objects.

## Setup CLI

```text
scripts/setup-career-ops.sh [--career-ops-root PATH] [--force]
```

- Default root: `<repo>/career-ops`; error if root directory does not exist.
- Copies `career-ops-kz/local/kz/*.py` into `<root>/local/kz/` (managed files updated).
- Creates missing `cv.md`, `config/profile.yml`, `modes/_profile.md`, `portals.yml` from
  `career-ops-kz/templates/`; existing user files are NOT overwritten unless `--force`.
- For `portals.yml`: inserts/replaces exactly one block between
  `# >>> career-ops-kz` and `# <<< career-ops-kz`; existing user entries outside the
  block are preserved; repeated runs are idempotent.
- `--force` overwrites user files with templates and refreshes KZ block.
- Never commits/copies real CV/PII; no network calls.

## Templates

- `career-ops-kz/templates/profile.yml` — YAML with placeholders/`TODO` only: candidate
  identity placeholders, target_roles primary/secondary/archetypes, RU/EN market segments,
  compensation (`4000 USD net/month`, `~5100 USD gross/month`, `~4530 USD gross/month`
  Astana Hub), EAEU/relocation authorization, language.
- `career-ops-kz/templates/cv.md` — fact-lock rules, `TODO` placeholders, RU/EN sections,
  no real contacts.
- `career-ops-kz/templates/_profile.md` — adaptive framing for KZ/Fullstack roles.
- `career-ops-kz/templates/portals.kz.snippet.yml` — `title_filter` (positive/negative) and
  4 local parser entries (`hh-kz-jobs.py`, `astana-hub-jobs.py`, `workbench-kz-jobs.py`,
  `telegram-kz-feed.py`) with `scan_method: local_parser`, `parser.command: python3`,
  `parser.script: local/kz/...`, `parser.format: jobs-json-v1`; Telegram entry
  `enabled: false` by default.
