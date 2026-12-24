# Implementation Plan: 007 — career-ops профиль и KZ-адаптеры

**Branch**: `007-career-ops-profile-kz` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)
**Grill**: [grill.md](./grill.md)

## Summary

Создать в нашем репозитории пакет `career-ops-kz/` с шаблонами профиля, CV, `portals.yml`
и local parser скриптами для KZ-источников. Setup-скрипт идемпотентно раскладывает их в
`career-ops/` (отдельный checkout, игнорируется git). Реальные данные пользователя
остаются локально.

## Artifacts

```text
career-ops-kz/
├── README.md
├── templates/
│   ├── cv.md
│   ├── profile.yml
│   ├── _profile.md
│   └── portals.kz.snippet.yml
├── local/kz/
│   ├── hh-kz-jobs.py
│   ├── astana-hub-jobs.py
│   ├── workbench-kz-jobs.py
│   ├── telegram-kz-feed.py
│   └── taylor-kz-jobs.py          # optional
├── tests/
│   ├── test_parsers.py
│   └── fixtures/                  # sample JSON/HTML без ПДн
└── scripts/setup-career-ops.sh    # в корневом scripts/
```

## Profile template contents

`profile.yml`:

```yaml
candidate:
  full_name: "TODO: ваше имя"
  location: "TODO: город"
  citizenship: "Belarus (EAEU)"
  work_authorization_kz: "No work permit required in Kazakhstan (EAEU Treaty, Art. 97)"
  relocation: "Ready to relocate to Almaty/Astana or work remotely"
target_roles:
  primary: ["Fullstack Engineer (Java/Spring + React/TS)", "Senior Java Backend Engineer"]
  archetypes:
    - name: "Fullstack Java/React"
      level: "Middle+/Senior"
      fit: "primary"
    - name: "Backend Java/Kotlin"
      level: "Middle+/Senior"
      fit: "primary"
    - name: "Integration/Platform Engineer"
      level: "Middle+"
      fit: "secondary"
compensation:
  target_range: "TODO: KZT/RUB/USD"
```

`portals.yml` snippet:

```yaml
tracked_companies:
  - name: "hh.kz — Казахстан"
    careers_url: "https://hh.kz"
    scan_method: local_parser
    parser:
      command: python3
      script: local/kz/hh-kz-jobs.py
      format: jobs-json-v1
    enabled: true
  - name: "Astana Hub"
    careers_url: "https://astanahub.com/ru/vacancy"
    scan_method: local_parser
    parser:
      command: python3
      script: local/kz/astana-hub-jobs.py
      format: jobs-json-v1
    enabled: true
  - name: "WorkBench.kz"
    careers_url: "https://workbench.kz/"
    scan_method: local_parser
    parser:
      command: python3
      script: local/kz/workbench-kz-jobs.py
      format: jobs-json-v1
    enabled: true
  - name: "Telegram KZ feed"
    careers_url: "https://t.me/workitkz"
    scan_method: local_parser
    parser:
      command: python3
      script: local/kz/telegram-kz-feed.py
      format: jobs-json-v1
    enabled: false   # включить после настройки фида
```

`title_filter` positive: java, spring, fullstack, react, typescript, backend, full-stack;
negative: intern, стажировка, sales, 1c, bitrix.

## Parsers

- `hh-kz-jobs.py`: использует `backend/app/integrations/hh.py` (фича 002) или standalone
  `httpx`-запрос с `host=hh.kz&area=40`; печатает `jobs-json-v1`; обработка капчи — ошибка.
- `astana-hub-jobs.py`: публичная страница `astanahub.com/ru/vacancy`, ограничение
  страниц, парсинг карточек; фикстура HTML.
- `workbench-kz-jobs.py`: публичный список IT-вакансий + фильтр «удалённо».
- `telegram-kz-feed.py`: читает `backend/data/feeds/telegram-kz.json` (нормализованный
  фид из backend worker) и печатает `jobs-json-v1`.
- `taylor-kz-jobs.py` (optional): агрегатор, только если публичные страницы доступны.

## Setup script

`scripts/setup-career-ops.sh`:

- проверяет наличие `career-ops/`;
- копирует `local/kz/*` в `career-ops/local/kz/`;
- создаёт отсутствующие `cv.md`, `config/profile.yml`, `modes/_profile.md`, `portals.yml`
  из шаблонов; при существующих файлах — пропускает, `--force` перезаписывает;
- добавляет KZ snippet в `portals.yml` (идемпотентно по маркеру);
- печатает следующие шаги и команды проверки.

## Validation

```bash
cd career-ops
node doctor.mjs --cli opencode
node validate-portals.mjs
python3 -m pytest ../career-ops-kz/tests
```

## Privacy

- `career-ops/` в корневом `.gitignore`;
- в `career-ops-kz/` только шаблоны и фикстуры без ПДн;
- `cv.md`/`profile.yml` с реальными данными не коммитятся.

## Risks

- Хрупкость HTML-парсеров KZ-сайтов → фикстуры, bounded pages, явные ошибки.
- Дублирование логики с backend → parsers переиспользуют адаптеры/фиды.
- Пользовательские файлы могут быть перезаписаны → идемпотентный setup + `--force` только вручную.
