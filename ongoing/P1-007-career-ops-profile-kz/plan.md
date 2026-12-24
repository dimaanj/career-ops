# Implementation Plan: 007 — career-ops профиль и KZ-адаптеры

**Branch**: `007-career-ops-profile-kz` | **Base**: `main` (`4fe95f3`) | **Worktree**:
`007-kz` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) |
**Grill**: [grill.md](./grill.md)

## Goal

Создать в репозитории пакет `career-ops-kz/` с шаблонами профиля/CV и local parser
скриптами для KZ-источников, а также идемпотентный `scripts/setup-career-ops.sh`,
раскладывающий их в локальный gitignored `career-ops/`. Реальные данные пользователя
остаются локально и не коммитятся.

## Architecture

- `career-ops-kz/local/kz/kz_jobs.py` — чистая библиотека без сети/CLI-зависимостей:
  нормализация URL, фильтрация вакансий, дедупликация, `jobs-json-v1` сериализация,
  разбор HTML/JSON фикстур (stdlib `html.parser`/`json`/`urllib.parse`).
- `career-ops-kz/local/kz/<source>-jobs.py` — тонкие CLI-адаптеры: читают `--input`
  (фикстура) или делают bounded HTTP fetch через stdlib `urllib.request`, вызывают
  библиотеку, печатают JSON в stdout; ошибки — в stderr + exit != 0.
- `scripts/setup-career-ops.sh` — тонкий bash-скрипт раскладки/маркера без сетевых
  вызовов; пользовательские файлы `cv.md`, `config/profile.yml`, `modes/_profile.md`,
  `portals.yml` не перезаписываются без `--force`.
- `career-ops-kz/templates/` — только шаблоны с плейсхолдерами/`TODO`, без реальных ПДн.
- Тесты `career-ops-kz/tests/` — pytest/unittest-совместимые, только stdlib + pytest,
  запускают парсеры через subprocess с `--input` фикстурами и проверяют setup на
  временном root. Сеть в тестах запрещена (никаких реальных запросов/токенов).

## Tech Stack

Python 3.9+ stdlib для `career-ops-kz/local/kz/**` и тестов; bash + coreutils для
`scripts/setup-career-ops.sh`; YAML-шаблоны career-ops; Node.js `doctor.mjs`/
`validate-portals.mjs`/`scan.mjs` из внешнего checkout `career-ops/` (только для
smoke/валидации, не модифицируется и не коммитится). Backend/FastAPI/React не меняются.

## Global Constraints

- Allowed files: `career-ops-kz/**`, `scripts/setup-career-ops.sh`,
  `ongoing/P1-007-career-ops-profile-kz/**`, новые `docs/adr/NNNN-007-*.md`
  (reserved range `0010–0019`).
- Do NOT edit `backend/**`, `frontend/**`, `.github/**`, `scripts/check.sh`,
  `README.md`, `ORCHESTRATION.md`, `docs/HOW_TO_RUN_SPECS.md`, `docs/adr/README.md`,
  `.specify/**`, `.opencode/**`, `career-ops/**`, secrets/`.env`.
- `career-ops/` — локальный gitignored checkout; реальные CV, контакты, токены и
  персональные данные не коммитить, не копировать в шаблоны/фикстуры и не поручать
  воркеру. T719–T720 — действие пользователя.
- Парсеры не обходят капчу/логин, соблюдают bounded pages/timeout, не логируют секреты.
- Никаких новых зависимостей в backend/frontend; парсеры — только stdlib.
- Совместимость с system `python3` (3.9+): `from __future__ import annotations`, без
  3.10+ -only runtime syntax.
- Не менять `career-ops/` в основном worktree; smoke-проверки выполнять на временном
  disposable root, если полный checkout недоступен — явно указать в отчёте.

## Overlap / dependency matrix

| Shared hotspot | 003 ownership | 007 touches? | Resolution |
|---|---|---|---|
| `backend/**`, `frontend/**` | 003/004/others | no | 007 disjoint |
| `scripts/check.sh`, `.github/**`, `README.md`, `ORCHESTRATION.md` | 003/006 etc. | no | 007 only calls `./scripts/check.sh`, does not edit |
| `docs/adr/**` | 003 starts at `0006` | new `docs/adr/NNNN-007-*.md` only | reserve `0010–0019`; renumber before merge if collision; do not edit README |
| `career-ops/**` | local gitignored checkout | read-only at most | setup targets temp/root at runtime; never commit |
| `career-ops-kz/**`, `scripts/setup-career-ops.sh` | none | exclusive | safe parallel implementation |

Dependencies: no dependency on P1-005 backend integrations; Telegram feed uses a file
contract (`--input`/`KZ_TELEGRAM_FEED`). No dependency on 003/004 runtime code.

## Contracts

See `ongoing/P1-007-career-ops-profile-kz/contracts/jobs-json-v1.md`.

- **jobs-json-v1 output**: JSON array (or `{"jobs":[...]}`/`{"results":[...]}`) of jobs
  with required `title`, `url`; recommended `company`, `location`, `postedAt`,
  `description`; canonical `url`; no duplicates in one run.
- **Parser CLI**: `python3 <script> --input PATH` offline fixture; optional
  `--base-url`, `--max-pages N`, `--timeout SECONDS`, `--remote-only`/`--all` where
  relevant; errors on stderr + non-zero exit; valid JSON only on success.
- **Telegram feed JSON**: array or `{"items":[...]}`/`{"jobs":[...]}`; fields `title`,
  `url` or `message_url`, optional `company`, `location`, `postedAt`, `description`,
  `channel`; canonical URL dedup.
- **Setup CLI**: `scripts/setup-career-ops.sh [--career-ops-root PATH] [--force]`;
  copies `local/kz/*.py`; creates missing `cv.md`, `config/profile.yml`,
  `modes/_profile.md`, `portals.yml`; inserts/replaces KZ block between
  `# >>> career-ops-kz` and `# <<< career-ops-kz`; idempotent without `--force`.
- **Templates**: `templates/cv.md`, `templates/profile.yml`, `templates/_profile.md`,
  `templates/portals.kz.snippet.yml` (setup uses snippet for new `portals.yml` and marker
  block for existing ones).

## Files

```text
career-ops-kz/
├── README.md
├── templates/
│   ├── cv.md
│   ├── profile.yml
│   ├── _profile.md
│   └── portals.kz.snippet.yml
├── local/kz/
│   ├── kz_jobs.py
│   ├── hh-kz-jobs.py
│   ├── astana-hub-jobs.py
│   ├── workbench-kz-jobs.py
│   └── telegram-kz-feed.py
└── tests/
    ├── test_kz_jobs.py
    ├── test_parsers.py
    ├── test_setup_script.py
    └── fixtures/
        ├── hh_api_page.json
        ├── astanahub_vacancies.html
        ├── workbench_vacancies.html
        └── telegram_kz_feed.json
scripts/setup-career-ops.sh
docs/adr/0010-007-career-ops-kz-templates-and-setup.md      # example; numbers 0010–0019
docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md
docs/adr/0012-007-career-ops-kz-setup-safety.md
```

ADR notes are required for non-trivial decisions (local-parser vs provider, jobs-json-v1
contract/canonical URL dedup, setup safety/idempotency/privacy); add `# ADR: docs/adr/...`
comments in code above affected helpers/scripts/constants.

## Tasks and TDD order

### Task 007-contracts-and-tests (RED)

**FR/SC:** FR-701, FR-703..FR-709, FR-713, FR-714, SC-701..SC-706.

1. Create `ongoing/.../contracts/jobs-json-v1.md` already present (review/update if
   implementation reveals exact CLI detail; do not weaken contract).
2. Write failing tests first:
   - `test_kz_jobs.py`: canonicalize URL strips `utm_*`/fragment/lowercases host/sorts
     query; dedupe keeps first canonical URL; output schema jobs-json-v1; title filter
     positive/negative; Python 3.9-compatible imports.
   - `test_parsers.py`: each parser (`hh-kz-jobs.py`, `astana-hub-jobs.py`,
     `workbench-kz-jobs.py`, `telegram-kz-feed.py`) run via `subprocess` with
     `--input` fixture → exit 0, valid JSON, required fields; duplicate fixture yields one
     job; bad JSON/empty/captcha fixture/missing feed → exit != 0 with stderr message and
     no invalid stdout; WorkBench remote filter behavior.
   - `test_setup_script.py`: temp root setup creates files + copies parsers; second run is
     byte-identical/idempotent; existing user `cv.md`/`profile.yml` preserved without
     `--force`; `--force` overwrites; existing `portals.yml` with user entries gets exactly
     one marked KZ block; missing root errors clearly.
   - Template tests: `profile.yml` contains required roles/compensation/EAEU/segments and
     no real PII/example identity; `cv.md` has fact-lock/TODO rules; portals snippet has
     four local parsers with `format: jobs-json-v1`.
3. Run RED command and record expected failures (missing files/scripts/behavior):
   `python3 -m pytest career-ops-kz/tests -q`.
   If system `python3` has no pytest module, use repo venv fallback and record both:
   `cd backend && uv sync --extra dev` then
   `backend/.venv/bin/python -m pytest ../career-ops-kz/tests -q` (do not weaken tests).

### Task 007-templates-setup (GREEN)

**FR/SC:** FR-701..FR-704, FR-712, FR-714, SC-701, SC-704, SC-705.

- Implement `templates/profile.yml` (Fullstack TS/React/Next/Node/NestJS primary,
  Java/Spring secondary, archetypes, RU/EN segments, compensation $4000 net / $5100 gross /
  $4530 Astana Hub, EAEU/relocation, placeholders only), `templates/cv.md` (fact-lock,
  TODO, RU/EN sections, no real contacts), `templates/_profile.md` (adaptive framing KZ/
  Fullstack), `templates/portals.kz.snippet.yml` (4 local parsers, filters, Telegram
  disabled by default), `scripts/setup-career-ops.sh` (idempotent + `--force` + marker,
  shellcheck-friendly `set -euo pipefail`, no user file overwrite), `README.md`.

### Task 007-local-parsers (GREEN)

**FR/SC:** FR-705..FR-709, FR-713, SC-702, SC-703.

- Implement `local/kz/kz_jobs.py` pure helpers; then parsers:
  - `hh-kz-jobs.py`: hh API JSON fixture/live (`area=40`, `host=hh.kz`, `per_page<=20`,
    `page<=max_pages`), map fields, captcha/HTTP error → stderr/exit 1.
  - `astana-hub-jobs.py`: HTML fixture/live public vacancies, bounded pages, parse links
    to `/ru/vacancy/...`, error on unexpected structure.
  - `workbench-kz-jobs.py`: HTML fixture/live list, remote-only filter (default on,
    `--all` disables) + title keywords, bounded pages.
  - `telegram-kz-feed.py`: read normalized JSON feed from `--input` or
    `$KZ_TELEGRAM_FEED`/default path; validate/dedup/preserve channel/message URL;
    missing/invalid → exit 1.
- No network calls in tests; parsers do not import backend modules; no tokens logged.

### Task 007-verify-adr (GREEN/REFACTOR)

**FR/SC:** FR-710..FR-715, SC-701..SC-706.

- Full tests: `python3 -m pytest career-ops-kz/tests` (or documented fallback) — green.
- `cd frontend && npm run typecheck && npm run build` and `./scripts/check.sh` — green
  (bootstrap worktree deps if absent; do not commit node_modules/.venv/lockfile noise).
- If career-ops checkout available read-only, validate generated `portals.yml` with
  `node validate-portals.mjs --file <temp>/portals.yml`; `doctor` smoke only on disposable
  root; never modify user's real `career-ops/` files and never copy real CV.
- Privacy check: `git status --short` has no `career-ops/`, real PII, tokens or fixtures
  with personal data.
- ADR notes `0010–0019` + `ADR:` links; `docs/adr/README.md` untouched.
- `git diff --check` clean.

### Task 007-simplify-and-review

- Implementer `code-simplifier` pass after green: remove dead code/duplication, early
  returns, no behavior change; tests stay green.
- Fresh read-only reviewer: spec compliance, `architecture-guidelines`, `security-audit`
  (PII/secrets, parser command injection/bounded fetch/no captcha bypass), `test-quality-review`
  (named breaks, edge cases, no network/mocks-only/tautologies, mutation check), ADR/code
  links. P0/P1 returned to implementer; re-review if material changes.
- Final `pr-diff-reviewer`: diff scope = allowed files only, no new deps, no commit/push,
  `git diff --check` pass.

## Review Focus

1. **PII/secrets**: no real CV/contacts/tokens in templates, tests, fixtures, docs, ADRs;
   `career-ops/` ignored; setup never prints sensitive env.
2. **Setup safety**: existing user files preserved; `--force` explicit; marker idempotent;
   paths quoted (spaces), no arbitrary script execution, root path validated.
3. **Parser safety**: bounded pages/timeout, no captcha bypass, URL canonicalization,
   deterministic output, errors don't print partial JSON; only stdlib; no backend imports.
4. **Jobs-json-v1 contract**: required fields and `format: jobs-json-v1`; script paths
   inside `local/kz/`; `portals.yml` passes `validate-portals`.
5. **Test quality**: each test names the break it catches; mutation check removes behavior
   and expects failure; fixtures synthetic; offline; no tautologies/over-mocking.

## Verification

- `python3 -m pytest career-ops-kz/tests` (or documented venv fallback) — green.
- `./scripts/check.sh` — green.
- `git diff --check` — clean.
- `git status --short` — only allowed files; no `career-ops/`, secrets, PII.
- ADR notes and links present; `docs/adr/README.md` unchanged.
- Reviewer verdict APPROVE / APPROVE_WITH_FOLLOWUPS with no P0/P1; diff-review PASS.

## Out of Scope / Open Questions for Approve plan

- T719/T720 (fill real local `career-ops/cv.md`/`config/profile.yml` from user's real CV
  and verify no fabricated facts in generated CV/offer) — user action, not worker.
- Taylor.kz/Staffing.kz/Young&Junior — deferred P2 follow-up.
- Two-way status sync with career-ops tracker — deferred P2 follow-up.
- First-wave Telegram channels: `@workitkz` + normalized JSON feed; user extends feed.
