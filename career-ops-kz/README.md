# career-ops-kz — профиль career-ops и локальные KZ-парсеры

Пакет шаблонов, setup-скрипта и офлайн-тестируемых local parsers для
career-ops под профиль **Беларусь (ЕАЭС) → Казахстан / remote**: Fullstack
TypeScript/React/Next.js/Node.js/NestJS (вторичный Java/Spring), RU/EN
сегменты, вилка $4 000 net / ~$5 100 gross (обычная компания) / ~$4 530 gross
(Astana Hub).

## Состав

```text
career-ops-kz/
├── README.md
├── templates/
│   ├── cv.md                     # шаблон CV: fact-lock, TODO, RU/EN
│   ├── profile.yml               # шаблон config/profile.yml
│   ├── _profile.md               # шаблон modes/_profile.md (KZ/Fullstack)
│   └── portals.kz.snippet.yml    # KZ-блок для portals.yml (4 local parser)
├── local/kz/
│   ├── kz_jobs.py                # чистая stdlib-логика (URL/фильтры/дедуп/JSON/HTML)
│   ├── kz_http.py                # stdlib HTTP/CLI-адаптер (timeout/лимиты)
│   ├── hh-kz-jobs.py             # hh.kz API parser
│   ├── astana-hub-jobs.py        # Astana Hub HTML parser
│   ├── workbench-kz-jobs.py      # WorkBench KZ HTML parser (remote-first)
│   └── telegram-kz-feed.py       # нормализованный Telegram JSON-фид
└── tests/
    ├── conftest.py
    ├── test_kz_jobs.py
    ├── test_parsers.py
    ├── test_setup_script.py
    ├── test_templates.py
    └── fixtures/                 # только синтетические данные, без ПДн
```

Скрипт раскладки: `scripts/setup-career-ops.sh`.

## Приватность

- `career-ops/` — отдельный **gitignored** checkout; в репозиторий не
  коммитятся и не копируются реальные CV, контакты, email/телефоны, токены
  или Telegram `initData`.
- В репозитории только шаблоны с `TODO`/плейсхолдерами и синтетические
  фикстуры (`Synthetic ...`, `example.invalid`, `@workitkz`). Не заменяйте
  их реальными данными в тестах/документации.
- Setup работает офлайн, не логирует окружение/секреты и не перезаписывает
  пользовательские файлы без `--force`.
- **T719/T720 — действия пользователя:** заполнить локальные
  `career-ops/cv.md` и `career-ops/config/profile.yml` фактами из реального
  CV и проверить, что сгенерированные CV/письма не содержат выдуманных
  фактов и ПДн в git. Воркер эти файлы не заполняет и реальное CV не читает.

## Setup

Требования: `bash`, coreutils, `python3` 3.9+ (только stdlib). Сеть не нужна.

```bash
# По умолчанию корень — <repo>/career-ops
./scripts/setup-career-ops.sh

# Явный корень (должен уже существовать) и перезапись шаблонов
./scripts/setup-career-ops.sh --career-ops-root /path/to/career-ops
./scripts/setup-career-ops.sh --career-ops-root /path/to/career-ops --force
```

Поведение:

- Корень должен существовать и быть каталогом; иначе ошибка в stderr,
  ненулевой exit и каталог не создаётся.
- Перед любой записью setup проверяет фиксированный манифест шаблонов и
  парсеров (`kz_jobs.py`, `kz_http.py` и 4 parser CLI), типы целевых
  каталогов/файлов и совместимость `portals.yml` (маркеры, форма
  `tracked_companies`, inline-список). Ошибка проверки — ненулевой exit и
  целевой каталог остаётся полностью неизменным.
- Создаёт отсутствующие `cv.md`, `config/profile.yml`, `modes/_profile.md`,
  `portals.yml` из `templates/` (новый `portals.yml` = копия
  `portals.kz.snippet.yml`).
- Копирует `local/kz/*.py` в `<root>/local/kz/` (managed-файлы обновляются;
  пользовательские файлы с другими именами сохраняются).
- Существующие пользовательские файлы **не** перезаписываются без `--force`.
  `--force` перезаписывает `cv.md`, `config/profile.yml`,
  `modes/_profile.md` шаблонами, но сохраняет пользовательские записи в
  `portals.yml` вне KZ-блока и обновляет сам KZ-блок.
- `portals.yml`: блок между маркерами `# >>> career-ops-kz` и
  `# <<< career-ops-kz` вставляется/заменяется ровно один раз; записи
  пользователя вне маркеров сохраняются. В существующий блочный
  `tracked_companies` блок вставляется после ключа; при его отсутствии
  добавляется секция `tracked_companies:`. Непустой inline-список
  `tracked_companies: [{...}]` нужно сначала перевести в блочный — setup
  сообщит об ошибке, не портя файл.
- Повторный запуск идемпотентен: содержимое файлов и маркеров не меняется.

## Заполнение шаблонов

1. `config/profile.yml`: замените все `TODO` фактами из реального CV;
   выберите `language.output` (`ru` для KZ local, `en` для international
   remote); проверьте `target_roles`, `compensation` ($4 000 net / ~$5 100
   gross / 2 350 000 ₸; Astana Hub ~$4 530 gross / 2 090 000 ₸), блок
   `location` (Беларусь/ЕАЭС, ст. 97, релокация Алматы/Астана или remote).
2. `cv.md`: заполняйте только проверенными фактами; правила **fact-lock**
   в начале файла запрещают выдумывать компании, даты, метрики, навыки и
   контакты. Неизвестное оставляйте `TODO`. Секции RU/EN и `## Experience`
   сохранены для проверок career-ops.
3. `modes/_profile.md`: адаптируйте архетипы/фрейминг/уровень под себя,
   сохранив fact-lock и блоки компенсации/ЕАЭС.
4. `portals.yml`: 4 KZ local parser записи и `title_filter`; Telegram-запись
   `enabled: false` по умолчанию. Чтобы включить фид, задайте путь
   `KZ_TELEGRAM_FEED` (или `--input` в `parser.args`) и `enabled: true`.

## Локальные парсеры

Все парсеры — Python 3.9+ **только stdlib**, не импортируют backend/FastAPI/
SQLAlchemy, печатают в stdout только валидный `jobs-json-v1` (JSON-массив
job-объектов с `title`, каноническим `url`, `company`, `location`,
`postedAt` и опциональными `description`/`source`/`channel`/`message_url`).
Ошибки — одна строка в stderr и ненулевой exit; частичный JSON не печатается.

```bash
# Офлайн-режим на синтетических фикстурах (сеть не используется)
python3 local/kz/hh-kz-jobs.py --input <fixture.json>
python3 local/kz/astana-hub-jobs.py --input <fixture.html>
python3 local/kz/workbench-kz-jobs.py --input <fixture.html>
python3 local/kz/workbench-kz-jobs.py --input <fixture.html> --all
python3 local/kz/telegram-kz-feed.py --input <feed.json>
```

Флаги и поведение:

- `--input PATH` — офлайн JSON/HTML фикстура (основной режим тестов);
  `--base-url`, `--max-pages N` (1..3, hard cap), `--timeout S` (1..60,
  default 10) — для ограниченного live-fetch через `urllib.request` без
  токенов/cookies.
- `hh-kz-jobs.py`: публичный API hh.kz (`area=40`, `host=hh.kz`,
  `per_page<=20`, `page<=max_pages`); fallback URL по `id`, если
  `alternate_url` отсутствует.
- `astana-hub-jobs.py`: HTML-карточки со ссылками `/ru/vacancy/...`
  (`--base-url` по умолчанию `https://astanahub.com/ru/vacancy`).
- `workbench-kz-jobs.py`: HTML-карточки `/job/...`; по умолчанию
  remote-only + title keywords; `--all` отключает только remote-фильтр,
  title keywords остаются; `--remote-only` и `--all` взаимоисключающие.
- `telegram-kz-feed.py`: путь по приоритету `--input` → `$KZ_TELEGRAM_FEED` →
  `backend/data/feeds/telegram-kz.json` относительно корня репозитория;
  поддерживаются массив, `{"items": [...]}` и `{"jobs": [...]}`; сохраняются
  `channel` и `message_url`. Отсутствие/пустой/битый файл — ошибка.
- Канонизация URL: нижний регистр scheme/host, удаление fragment,
  tracking-параметров (`utm_*`, `ref`, `from`, `hhtmFrom`, `trk`,
  `click_id`), сортировка query, trailing slash (кроме `/`); дедуп по
  каноническому URL, сортировка вывода по URL.
- Капча/логин/Cloudflare/HTTP 401/403/429/таймаут/неожиданная структура —
  ошибка без обхода. Живые Astana Hub и WorkBench могут отдавать 403/
  Cloudflare; в этом случае используйте нормализованный фид/офлайн-фикстуры
  или обновите локальный парсер под изменившуюся вёрстку.
- Негативные title-фильтры для английских слов используют word-boundary
  (`word:intern`, `word:interns`, `word:internship`, `word:sales`), поэтому
  International/Internal/Salesforce-роли сохраняются, а реальные
  Intern/Internship/Sales-вакансии исключаются; `стажировка`, `1c`, `bitrix`
  остаются substring-фильтрами.

Синтетический формат Telegram-фида:

```json
{"items": [{"title": "Developer", "url": "https://hh.kz/vacancy/1",
  "company": "Synthetic Co", "location": "Алматы", "postedAt": "2026-12-01",
  "channel": "@workitkz", "message_url": "https://t.me/workitkz/1"}]}
```

## Тесты и проверки

Тесты совместимы с pytest, используют только синтетические фикстуры, не
делают сетевых вызовов и не зависят от `career-ops/`:

```bash
# 1) Если в системе есть pytest
python3 -m pytest career-ops-kz/tests -q

# 2) Документированный fallback: backend venv проекта (Python 3.12+/3.14)
cd backend && uv sync --extra dev
cd .. && backend/.venv/bin/python -m pytest career-ops-kz/tests -q
# эквивалент:
cd backend && uv run python -m pytest ../career-ops-kz/tests -q
```

Парсеры проверяются на host `python3` 3.9+ (stdlib): например,
`python3 career-ops-kz/local/kz/hh-kz-jobs.py --input ...`.

Smoke-чек-лист после setup:

- [ ] `./scripts/setup-career-ops.sh --career-ops-root <temp-root>` создал
      `cv.md`, `config/profile.yml`, `modes/_profile.md`, `portals.yml`,
      `local/kz/*.py`; повторный запуск не изменил файлы; маркеры в
      `portals.yml` встречаются по одному разу.
- [ ] В `career-ops` checkout (если доступен, только на временном root):
      `node validate-portals.mjs --file <temp-root>/portals.yml` → 0 errors;
      `node validate-profile.mjs --profile <temp-root>/config/profile.yml` →
      no structural problems; `node doctor.mjs --target <temp-root>` не
      показывает отсутствующих обязательных пользовательских файлов
      (предупреждения про незаполненные TODO/optional ожидаемы). Реальный
      `career-ops/` пользователя не изменять.
- [ ] Офлайн smoke парсеров на фикстурах: валидный JSON, дедуп, ненулевой
      exit на captcha/ошибке; повторный запуск даёт тот же stdout.
- [ ] `python3 -m pytest career-ops-kz/tests -q` (или fallback выше) — green;
      `./scripts/check.sh` — green; `git diff --check` — чистый.
- [ ] Privacy: `git status --short` не содержит `career-ops/`, реального CV,
      контактов, токенов или сгенерированных артефактов; фикстуры
      синтетические.
- [ ] T719/T720: пользователь заполнил локальные `career-ops/cv.md` и
      `config/profile.yml` реальными фактами и проверил отсутствие
      выдуманных фактов в сгенерированных CV/письмах.

## Обновление career-ops

`career-ops/` — отдельный gitignored checkout. После его обновления
(pull/re-clone/upgrade) повторно запустите
`./scripts/setup-career-ops.sh --career-ops-root <path>`: managed-парсеры
`local/kz/*.py` и маркированный KZ-блок в `portals.yml` обновятся,
пользовательские записи и файлы вне маркеров сохранятся. Setup не делает
`git pull`, не клонирует репозиторий и не обращается к сети.

## Вне рамок (follow-up)

- Taylor.kz, Staffing.kz, Young&Junior — не реализуются в 007; добавляются
  отдельными local parser по контракту `jobs-json-v1` (P2 follow-up).
- Двусторонняя синхронизация статусов с tracker и backend-синхронизация
  KZ-вакансий (P1-005) — вне 007.
- T719/T720 (заполнение реальных локальных файлов и проверка фактов) —
  действие пользователя.

Контракт вывода/CLI: `ongoing/P1-007-career-ops-profile-kz/contracts/jobs-json-v1.md`.
