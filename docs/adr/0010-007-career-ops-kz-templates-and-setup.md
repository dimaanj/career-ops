# 0010 — Шаблоны career-ops-kz для профиля KZ и раскладка через setup

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `007-career-ops-profile-kz`
- **Спека:** `ongoing/P1-007-career-ops-profile-kz/spec.md`

## Контекст

Пользователю нужен career-ops профиль под рынок Казахстана (Fullstack
TypeScript/React/Next.js/Node.js/NestJS, вторичный Java/Spring), с вилкой
$4 000 net и блоком ЕАЭС/релокации, но реальное CV и контакты являются
персональными данными и не должны попадать в общий репозиторий (FR-703,
FR-704, FR-711, SC-704, SC-705). `career-ops/` — отдельный gitignored checkout
в корне; setup должен раскладывать в него шаблоны и локальные парсеры, не
затирая пользовательские файлы (FR-701, FR-702, FR-714).

## Решение

- В репозитории хранятся только шаблоны `career-ops-kz/templates/`:
  `profile.yml`, `cv.md`, `_profile.md` и `portals.kz.snippet.yml`. В них
  только плейсхолдеры `TODO`, пустые контактные поля и явные правила
  fact-lock; реальные имена/email/телефоны/компании не приводятся.
- `profile.yml` задаёт `target_roles.primary` (Fullstack TS/React/Next.js/
  Node.js/NestJS, Senior Frontend, Node.js/NestJS Backend), `secondary`
  (Java/Spring), архетипы, RU/EN сегменты (`kz_local` / `international_remote`),
  компенсацию ($4 000 net; ~$5 100 gross обычная компания / 2 350 000 ₸;
  ~$4 530 gross Astana Hub / 2 090 000 ₸), `location` с гражданством Беларуси
  (ЕАЭС, ст. 97 Договора о ЕАЭС) и релокацией; верхнеуровневые ключи
  ограничены известной схемой `validate-profile.mjs`.
- `cv.md` содержит правила fact-lock (не выдумывать компании, даты, метрики,
  навыки), RU/EN секции, `TODO` и секцию `## Experience` в форме, понятной
  проверкам career-ops; `_profile.md` содержит адаптивный фрейминг KZ/
  Fullstack, компенсацию, ЕАЭС/релокацию и правила fact-lock.
- `scripts/setup-career-ops.sh` раскладывает шаблоны и фиксированный манифест
  управляемых `local/kz/*.py` (`kz_jobs.py`, `kz_http.py`, `hh-kz-jobs.py`,
  `astana-hub-jobs.py`, `workbench-kz-jobs.py`, `telegram-kz-feed.py`) в
  `--career-ops-root PATH` (по умолчанию `<repo>/career-ops`). Новый
  `portals.yml` копируется из `portals.kz.snippet.yml`; в существующий
  добавляется/обновляется ровно один маркированный KZ-блок, а записи
  пользователя вне маркеров сохраняются.
- `portals.kz.snippet.yml` объявляет 4 local parser записи (`scan_method:
  local_parser`, `parser.command: python3`, `parser.format: jobs-json-v1`,
  `parser.script: local/kz/...`) и `title_filter` (positive: typescript,
  react, next, node, nestjs, fullstack, frontend, backend; negative:
  `word:intern`, `word:interns`, `word:internship`, `стажировка`,
  `word:sales`, `1c`, `bitrix`). English-негативы используют word-boundary
  синтаксис career-ops, чтобы не отбрасывать International/Internal/
  Salesforce-роли; `kz_jobs.DEFAULT_TITLE_NEGATIVE` и `_keyword_matches`
  поддерживают те же `word:`-правила. Telegram-запись выключена
  (`enabled: false`) по умолчанию. Внутри маркерного блока фильтр задан и
  per-entry (через YAML-anchor), чтобы блок оставался самодостаточным при
  вставке в пользовательский `portals.yml` с другим глобальным
  `title_filter`.
- T719/T720 (заполнение реальных локальных `career-ops/cv.md` и
  `config/profile.yml`) остаются действием пользователя; setup создаёт только
  шаблоны.

## Альтернативы

- **Хранить реальные CV/профиль в репозитории:** отклонено; нарушает
  приватность/SC-704 и конституцию.
- **Использовать provider-модули career-ops вместо local parser:** отклонено;
  требует форка/изменения внешнего checkout и выходит за рамки задачи.
- **Перезаписывать `portals.yml` целиком при каждом setup:** отклонено; теряет
  пользовательские компании и фильтры.
- **Писать фильтр только в глобальном `title_filter`:** отклонено; при
  вставке KZ-блока в существующий конфиг с другим глобальным фильтром
  KZ-записи не получали бы нужных ключевых слов.

## Последствия

- В git попадают только шаблоны и синтетические фикстуры; реальные данные
  пользователь заполняет локально.
- `validate-profile.mjs` проходит по шаблону без structural errors; setup
  идемпотентен, а пользовательские файлы не теряются без `--force`.
- Пользователю нужно заменить `TODO` в локальных `cv.md`/`profile.yml` и
  выбрать `language.output` (`ru`/`en`) под сегмент; шаблон по умолчанию `ru`.
- При обновлении career-ops локальные `local/kz/` и маркированный KZ-блок
  переживают повторный запуск setup.
- Негативные title-фильтры с `word:` не удаляют целевые International/
  Internal/Salesforce-роли, но исключают реальные Intern/Internship/Sales-
  вакансии.

## Ссылки в коде

- `career-ops-kz/templates/profile.yml` — целевые роли, сегменты, компенсация,
  ЕАЭС/релокация и плейсхолдеры профиля.
- `career-ops-kz/templates/cv.md` — fact-lock правила, RU/EN секции, TODO.
- `career-ops-kz/templates/_profile.md` — адаптивный фрейминг KZ/Fullstack.
- `career-ops-kz/templates/portals.kz.snippet.yml` — KZ-блок local parser
  записей и фильтров.
- `scripts/setup-career-ops.sh::install_user_file` — раскладка пользовательских
  файлов только при отсутствии или с `--force`.
- `scripts/setup-career-ops.sh::EXPECTED_PARSERS` — фиксированный манифест
  управляемых парсеров, раскладываемых setup.

## Связанные ADR

- `docs/adr/0011-007-kz-local-parsers-jobs-json-v1.md` — local parser
  архитектура и формат `jobs-json-v1`.
- `docs/adr/0012-007-career-ops-kz-setup-safety.md` — безопасность,
  идемпотентность и маркеры setup-скрипта.
