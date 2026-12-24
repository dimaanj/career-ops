# Feature Specification: 007 — Настройка career-ops под профиль Беларусь → Казахстан

**Feature Branch**: `007-career-ops-profile-kz`
**Created**: 2026-12-24
**Status**: Draft (ready for Approve plan)
**Input**: "Настроить career-ops под профиль: cv.md, config/profile.yml, portals.yml, modes/_profile.md и KZ-адаптеры."

## Scope

- Репозиторный пакет `career-ops-kz/`: шаблоны профиля/CV, local parser скрипты KZ,
  фикстуры и тесты, README.
- Скрипт `scripts/setup-career-ops.sh` для идемпотентной раскладки в локальный
  gitignored `career-ops/`.
- Планировочные документы в `ongoing/P1-007-career-ops-profile-kz/**`.

## Out of Scope

- Любые изменения `backend/**`, `frontend/**`, `.github/**`, `scripts/check.sh`,
  `README.md`, `ORCHESTRATION.md`, `docs/HOW_TO_RUN_SPECS.md`, `docs/adr/README.md`.
- Реальные интеграции backend P1-005 (hh.kz/Telegram sync в SQLite) и внешние отправки.
- Заполнение локального `career-ops/cv.md` и `config/profile.yml` реальными ПДн (T719/T720
  — отдельное действие пользователя).
- Taylor.kz/Staffing.kz/Young&Junior в первой волне; двусторонняя синхронизация статусов
  с tracker (P2 follow-up).
- Webhook/бот/HTTPS-туннель (P0-004) и production-деплой (P1-006).

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Заполненный профиль career-ops (Priority: P1)

Пользователь заполняет `cv.md`, `config/profile.yml`, `modes/_profile.md` и `portals.yml`
из шаблонов `career-ops-kz/templates/` через `scripts/setup-career-ops.sh`. `doctor`
подтверждает готовность, CV и письма не содержат выдуманных фактов.

**Independent Test**: setup в временный career-ops root создаёт отсутствующие файлы;
повторный запуск не меняет содержимое; `--force` перезаписывает; шаблон `profile.yml`
содержит нужные таргеты/вилку; `portals.yml` проходит `validate-portals`.

**Acceptance Scenarios**:

1. **Given** пустой/частично заполненный career-ops root, **When** выполнен setup без
   `--force`, **Then** созданы отсутствующие `cv.md`, `config/profile.yml`,
   `modes/_profile.md`, `portals.yml` и скопированы `local/kz/*`; существующие
   пользовательские файлы не меняются.
2. **Given** существующий `portals.yml` с другими компаниями, **When** выполнен setup
   повторно, **Then** KZ-блок добавлен один раз по маркеру, пользовательские записи
   сохранены.
3. **Given** `--force`, **When** выполнен setup, **Then** пользовательские файлы
   перезаписываются шаблонами, а `portals.yml` получает актуальный KZ-блок.
4. **Given** шаблон профиля, **When** он проверяется тестом/YAML-парсером, **Then** в нём
   есть Fullstack (TypeScript, React, Next.js, Node.js, NestJS), вторичный Java/Spring,
   RU/EN сегменты, компенсация ($4 000 net; ~$5 100 gross обычная компания / ~$4 530
   gross Astana Hub), блок ЕАЭС/релокации и только плейсхолдеры `TODO`/`<из CV>`.

### User Story 2 — KZ-источники в career-ops (Priority: P1)

`portals.yml` содержит local parser записи для hh.kz, Astana Hub, Workbench и Telegram-фида.
`node scan.mjs` находит KZ-вакансии и добавляет их в pipeline без дублей.

**Independent Test**: запуск каждого parser с `--input` фикстурой печатает валидный
`jobs-json-v1`; дубли по каноническому URL схлопываются; ошибки/капча дают ненулевой
код выхода и сообщение в stderr.

**Acceptance Scenarios**:

1. **Given** local parser `hh-kz-jobs.py` и фикстура ответа hh API, **When** выполнен
   запуск с `--input`, **Then** stdout содержит JSON-массив вакансий с `title`, `url`,
   `company`, `location`, `postedAt` (если есть), без сети.
2. **Given** `portals.yml` с `scan_method: local_parser`, **When** запущен
   `node validate-portals.mjs --file <portals.yml>`, **Then** конфигурация валидна и
   `parser.script` указывает внутрь `local/kz/`.
3. **Given** одна и та же вакансия с разными tracking-параметрами URL или повтор в фиде,
   **When** выполнен парсер, **Then** в выводе одна запись с каноническим URL.
4. **Given** источник вернул капчу/ошибку/пустой битый ответ, **When** выполнен парсер,
   **Then** он завершается ненулевым кодом с понятной ошибкой в stderr, не обходит капчу и
   не печатает частичный невалидный JSON.
5. **Given** Telegram-фид в нормализованном JSON, **When** выполнен
   `telegram-kz-feed.py`, **Then** вакансии содержат `title`, `url`, `company`,
   `location`, `postedAt` и сохраняют ссылку на сообщение/канал; отсутствие файла —
   ошибка.

### User Story 3 — Синхронизация с Mini App и дедупликация (Priority: P2)

Backend (P1-005) и career-ops читают одни и те же KZ-источники. В P1-007 фиксируется
контракт фида и правило дедупликации по каноническому URL/внешнему id.

**Independent Test**: фикстура одного и того же URL в hh и Telegram-фиде обрабатывается
разными парсерами; каждый выдаёт канонический URL, а повторный запуск не плодит дубли
внутри вывода.

**Acceptance Scenarios**:

1. **Given** hh.kz вакансия, **When** parser получает её из API-фикстуры, **Then**
   выдаётся канонический URL без tracking-параметров и фрагмента.
2. **Given** Telegram-фид, **When** career-ops читает его, **Then** сохраняется ссылка на
   сообщение и канал в допустимых полях `jobs-json-v1`.
3. **Given** два источника дают одну вакансию, **When** union-дедупликация применяется,
   **Then** ключ — канонический URL (или компания+должность как fallback).

### Edge Cases

- У пользователя ещё нет полного CV → шаблон с `TODO`, `doctor` предупреждает, не
  выдумывает опыт.
- Парсер не может достучаться до источника/таймаут/HTTP-ошибка → ненулевой выход и
  ошибка в stderr; career-ops пропускает/делает fallback, алерт.
- Капча/логин на источнике → ошибка, без обхода.
- `career-ops/` обновлён → пользовательские файлы и `local/kz` не потеряны (setup
  идемпотентен, маркер в `portals.yml` один).
- Два источника дают одну вакансию → дедуп по каноническому URL/компании+должности.
- Нет Python-пакета pytest у системного `python3` → тесты запускаются через venv проекта
  (`backend/.venv/bin/python -m pytest ...` или `uv run --project backend ...`) с
  явным указанием в отчёте; сами тесты совместимы с Python 3.9+.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-701**: Репозиторий MUST содержать шаблоны `career-ops-kz/templates/` для `cv.md`, `config/profile.yml`, `modes/_profile.md`, `portals.yml` (или `portals.kz.snippet.yml`, из которого setup собирает `portals.yml`).
- **FR-702**: Setup-скрипт `scripts/setup-career-ops.sh` MUST копировать шаблоны и `local/kz` в `career-ops/` идемпотентно, поддерживать `--career-ops-root PATH`, не перезаписывать пользовательские файлы без `--force` и добавлять KZ-блок в `portals.yml` по маркеру без дублей.
- **FR-703**: Шаблон профиля MUST содержать target-роли Fullstack (TypeScript, React, Next.js, Node.js, NestJS), вторичный Java/Spring, архетипы, компенсацию ($4 000 net; запрос ~$5 100 gross / 2,35 млн ₸ обычная компания или ~$4 530 gross / 2,09 млн ₸ Astana Hub), RU/EN сегменты и блок ЕАЭС/релокации.
- **FR-704**: Шаблон CV MUST запрещать выдуманные компании, даты, метрики и навыки; неизвестные данные помечаются `TODO`; реальные контакты/ПДн в шаблоне отсутствуют.
- **FR-705**: `portals.yml` MUST содержать local parser записи KZ-источников с `format: jobs-json-v1` и фильтрами должностей (typescript/react/next/node/nestjs/fullstack/frontend/backend; negative: intern/стажировка/sales/1c/bitrix).
- **FR-706**: Парсеры MUST поддерживать hh.kz, Astana Hub, Workbench, Telegram-фид; Taylor.kz/Staffing.kz/Young&Junior — вне первой волны (P2 follow-up).
- **FR-707**: Парсеры MUST иметь фикстуры и тесты; тесты MUST NOT делать сетевых вызовов и MUST NOT содержать реальные токены/ПДн.
- **FR-708**: Парсеры MUST соблюдать лимиты источников (bounded pages/timeout), завершаться ошибкой на капче/логине и не обходить капчу/логин.
- **FR-709**: Парсеры MUST устранять дубликаты по каноническому URL/внешнему id (удаление fragment/tracking-параметров, сортировка query, нормализация host) и печатать детерминированный вывод.
- **FR-710**: `doctor --cli opencode` и `validate-portals.mjs` MUST проходить после setup (кроме явно отмеченных optional/TODO) на валидном career-ops checkout; в CI/тестах проверяются offline-эквиваленты без обязательной сети.
- **FR-711**: Персональные данные (реальное CV, контакты, токены) MUST NOT коммититься в общий репозиторий и не передаются implementer-воркеру.
- **FR-712**: Документация `career-ops-kz/README.md` MUST описывать заполнение, проверки, обновление career-ops, privacy и smoke.
- **FR-713**: Каждый parser MUST поддерживать offline-режим `--input PATH` и CLI-контракт: JSON `jobs-json-v1` в stdout, ошибки в stderr, ненулевой exit code; совместимость с Python 3.9+ и только stdlib.
- **FR-714**: Setup-скрипт MUST иметь автоматические тесты на временном root: создание, идемпотентность, сохранение пользовательских файлов, `--force`, маркер `portals.yml`.
- **FR-715**: ADR-заметки по нетривиальным решениям (`docs/adr/NNNN-007-*.md`) и `ADR:`-ссылки над символами в коде/скриптах MUST быть добавлены; `docs/adr/README.md` не меняется.

### Key Entities

- **Career profile files**: `cv.md`, `config/profile.yml`, `modes/_profile.md`, `portals.yml`.
- **Local parser script**: исполняемый файл в `local/kz/`, печатающий `jobs-json-v1` в stdout.
- **KZ feed**: нормализованный JSON-фид для Telegram (и при необходимости других
  источников) с полями `title`, `url`, `company`, `location`, `postedAt`, `channel`,
  `message_url`.
- **Canonical job URL**: нормализованный URL без fragment/tracking-параметров для дедупа.

## Success Criteria *(mandatory)*

- **SC-701**: После setup на валидном career-ops root `doctor` и `validate-portals`
  проходят; нет отсутствующих пользовательских файлов; повторный setup не меняет файлы.
- **SC-702**: Ограниченный/фикстурный scan находит вакансии минимум из hh.kz и одного
  дополнительного KZ-источника (Astana Hub/Workbench/Telegram feed).
- **SC-703**: Повторный parser/scan на тех же данных не создаёт дублей.
- **SC-704**: В git нет реального CV/контактов/токенов; только шаблоны и синтетические
  фикстуры.
- **SC-705**: Сгенерированное CV на тестовой вакансии не содержит фактов вне `cv.md`/
  профиля (шаблон содержит явные fact-lock правила и TODO).
- **SC-706**: `python3 -m pytest career-ops-kz/tests` (или документированный venv-fallback)
  зелёный офлайн; `./scripts/check.sh` зелёный; `git diff --check` чистый.

## Assumptions

- Реальное CV предоставлено локально: `/Users/Dzmitry_Tamashevich/work/smn/career-docs/2026-12-interview-prep/01-cv/cv-fullstack-2026-12-en.md` (RU-версия рядом); T719/T720 — действие пользователя, воркер реальные данные не читает/не коммитит.
- Целевая компенсация: $4 000 net/мес; gross-запрос ~$5 100 (обычная компания) или ~$4 530 (Astana Hub).
- `career-ops/` остаётся отдельным gitignored checkout в корне; в P1-007 он не обновляется/re-clone и не коммитится.
- KZ-парсеры не зависят от backend-кода P1-005; Telegram-фид читается по контракту из файла/`--input` и по умолчанию выключен в `portals.yml` до настройки пользователем.
- Первая волна Telegram-каналов: `@workitkz`; остальные добавляются через фид/конфиг.
