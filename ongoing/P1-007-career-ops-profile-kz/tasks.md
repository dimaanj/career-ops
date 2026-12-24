# Tasks: 007 — career-ops профиль и KZ-адаптеры

**Input**: `ongoing/P1-007-career-ops-profile-kz/`
**Plan**: [plan.md](./plan.md)
**Branch**: `007-career-ops-profile-kz` | **Worktree**: `007-kz` | **Base**: `main` (`4fe95f3`)

## Phase 1 — Шаблоны и setup

- [x] T701 Создать `career-ops-kz/templates/profile.yml`: Fullstack (TS/React/Next.js/Node.js/NestJS) primary, Java/Spring secondary, архетипы, RU/EN сегменты, компенсация ($4 000 net; ~$5 100 gross обычная / ~$4 530 gross Astana Hub), блок ЕАЭС/релокации, только плейсхолдеры/TODO. FR-703, SC-705.
- [x] T702 Создать `career-ops-kz/templates/cv.md`: fact-lock правила, TODO-плейсхолдеры, RU/EN секции, без реальных контактов/ПДн. FR-704, FR-711, SC-705.
- [x] T703 Создать `career-ops-kz/templates/_profile.md`: адаптивный фрейминг KZ/Fullstack, RU/EN, без выдуманных фактов. FR-701, FR-703.
- [x] T704 Создать `career-ops-kz/templates/portals.kz.snippet.yml`: фильтры title_filter + 4 local parser записи (`hh-kz`, `astana-hub`, `workbench-kz`, `telegram-kz-feed`) с `format: jobs-json-v1`; Telegram `enabled: false` по умолчанию. FR-705, FR-706.
- [x] T705 Написать `scripts/setup-career-ops.sh`: `--career-ops-root PATH`, `--force`, копирование `local/kz/*.py`, создание отсутствующих файлов, маркер `# >>> career-ops-kz`/`# <<< career-ops-kz` в `portals.yml`, идемпотентность, понятные ошибки. FR-702, FR-714, SC-701.
- [x] T706 Написать `career-ops-kz/README.md`: заполнение профиля/TODO, setup/--force, проверки, обновление career-ops, privacy, smoke-чек-лист, примечание T719/T720. FR-712.

## Phase 2 — KZ local parsers и TDD-тесты

- [x] T707 Реализовать `career-ops-kz/local/kz/kz_jobs.py` (pure stdlib): canonical URL, normalize/dedupe jobs, title/remote filters, jobs-json-v1 emit, parse helpers; и `hh-kz-jobs.py` (`area=40`, `host=hh.kz`, bounded pages, `--input`, captcha/HTTP error → stderr/exit 1). FR-706, FR-708, FR-709, FR-713.
- [x] T708 Реализовать `astana-hub-jobs.py`: HTML fixture/live public `/ru/vacancy/`, bounded pages, `--input`, ошибка на неожиданной структуре. FR-706, FR-708, FR-713.
- [x] T709 Реализовать `workbench-kz-jobs.py`: HTML fixture/live, remote-only фильтр (default on, `--all` off), `--input`, bounded pages. FR-706, FR-708, FR-713.
- [x] T710 Реализовать `telegram-kz-feed.py`: чтение нормализованного JSON-фида (`--input`/`KZ_TELEGRAM_FEED`/default path), валидация, canonical URL/дедуп, сохранение channel/message_url; отсутствие/битый файл → exit 1. FR-706, FR-709, FR-713.
- [x] T712 Написать тесты `career-ops-kz/tests/`: `test_kz_jobs.py`, `test_parsers.py` (subprocess с `--input`, schema, dedupe, errors, no network), `test_setup_script.py` (creation, idempotency, preserve without `--force`, `--force`, marker once, missing root), template tests; фикстуры `fixtures/*` синтетические без ПДн. RED до реализации, GREEN после. FR-707, FR-709, FR-713, FR-714, SC-702, SC-703, SC-704.
- [x] T711 Решение grill: Taylor.kz/Staffing.kz/Young&Junior вне первой волны (P2 follow-up); зафиксировать в grill/README, не реализовывать в 007.

## Phase 3 — Валидация, ADR и документация

- [x] T713 Проверить setup на временном disposable career-ops root; если полный checkout доступен — `node doctor.mjs --cli opencode` на disposable/тестовом root без реальных ПДн; не менять реальный пользовательский `career-ops/`. FR-710, SC-701.
- [x] T714 Проверить `node validate-portals.mjs --file <временный root>/portals.yml` (если career-ops checkout доступен) и ограниченный smoke-сценарий/тест дедупликации без сети; иначе зафиксировать offline-эквивалент и причину. FR-710, SC-702, SC-703.
- [x] T715 Проверить privacy: `git status --short` и тесты не содержат реального CV/контактов/токенов; `career-ops/` не в индексе; фикстуры синтетические. FR-711, SC-704.
- [x] T716 Дополнить README чек-листом smoke/заполнения реальных данных и ограничениями (T719–T720 — пользователь; Taylor/2-way sync — follow-up). FR-712.
- [x] T717 Прогнать `python3 -m pytest career-ops-kz/tests` (или документированный venv-fallback, если у системного python3 нет pytest) — зелёный. SC-706.
- [x] T718 Прогнать `./scripts/check.sh` (с бутстрапом зависимостей worktree при необходимости) и `git diff --check` — зелёные; ADR-заметки `docs/adr/0010-0019-007-*.md` и `ADR:`-ссылки добавлены, `docs/adr/README.md` не изменён. FR-715, SC-706.

## User Actions (не поручать воркеру)

- [ ] T719 Заполнить локальный `career-ops/cv.md` и `career-ops/config/profile.yml` фактами из реального CV (`cv-fullstack-2026-12-en.md`/`cv-fullstack-2026-12-ru.md`) и вилкой $4 000 net; не коммитить ПДн.
- [ ] T720 Проверить, что ни один сгенерированный CV/оффер не содержит выдуманных фактов и ПДн в git.

## Review / Acceptance

- [ ] T721 Свежий read-only REVIEW: spec/constitution/`architecture-guidelines`/`security-audit`/`test-quality-review`, ADR и mutation check; P0/P1 закрыты implementer-воркером.
- [ ] T722 `pr-diff-reviewer` (fresh read-only): только allowed files, нет новых зависимостей/секретов/PII, `git diff --check`; коммит/push/PR — только после отдельного подтверждения пользователя.
