# Feature Specification: 007 — Настройка career-ops под профиль Беларусь → Казахстан

**Feature Branch**: `007-career-ops-profile-kz`
**Created**: 2026-12-24
**Status**: Draft
**Input**: "Настроить career-ops под профиль: cv.md, config/profile.yml, portals.yml, modes/_profile.md и KZ-адаптеры."

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Заполненный профиль career-ops (Priority: P1)

Пользователь заполняет `cv.md`, `config/profile.yml`, `modes/_profile.md` и `portals.yml`
по шаблонам. `doctor` подтверждает готовность, CV и письма не содержат выдуманных фактов.

**Independent Test**: `cd career-ops && node doctor.mjs --cli opencode` не показывает
missing user files; `node validate-portals.mjs` проходит; пробный `/career-ops` eval
даёт отчёт по тестовой вакансии.

**Acceptance Scenarios**:

1. **Given** шаблоны из `career-ops-kz/templates/`, **When** setup-скрипт выполнен,
   **Then** в `career-ops/` созданы `cv.md`, `config/profile.yml`, `modes/_profile.md`,
   `portals.yml`, а существующие пользовательские файлы не перезаписаны без `--force`.
2. **Given** заполненный профиль Fullstack (TypeScript/React/Next.js/Node.js/NestJS),
   **When** запущен `doctor`, **Then** все обязательные проверки зелёные (optional warnings допустимы).
3. **Given** в профиле указано гражданство Беларуси и готовность к Казахстану,
   **When** генерируется CV/письмо, **Then** используется формулировка ЕАЭС без разрешения
   на работу, но без выдуманных фактов об опыте.
4. **Given** цель $4 000 net/мес и CV из `cv-fullstack-2026-12-en.md`, **When** заполнен профиль,
   **Then** в нём указаны gross-запросы ~$5 100 (обычная компания) и ~$4 530 (Astana Hub)
   и факты CV без выдумок; персональные контакты не попадают в git.

### User Story 2 — KZ-источники в career-ops (Priority: P1)

`portals.yml` содержит local parser записи для hh.kz, Astana Hub, Workbench и Telegram-фида.
`node scan.mjs` находит KZ-вакансии и добавляет их в pipeline, без дублей.

**Independent Test**: Запустить local parser на фикстуре и получить валидный `jobs-json-v1`;
запустить ограниченный scan и увидеть вакансии в `data/pipeline.md`.

**Acceptance Scenarios**:

1. **Given** local parser `hh-kz-jobs.py` и фикстура ответа hh API, **When** выполнен запуск,
   **Then** stdout содержит массив вакансий с `title`, `url`, `company`, `location`.
2. **Given** `portals.yml` с `scan_method: local_parser`, **When** запущен `validate-portals`,
   **Then** запись валидна и `script` внутри репозитория/`local/`.
3. **Given** вакансия уже в pipeline, **When** scan повторяется, **Then** дубль не появляется.

### User Story 3 — Синхронизация с Mini App и дедупликация (Priority: P2)

Backend и career-ops читают одни и те же KZ-источники. Вакансии имеют стабильный URL/id,
поэтому дубликаты не плодятся, а Mini App показывает статусы по тем же вакансиям.

**Independent Test**: Один и тот же URL вакансии из hh.kz обрабатывается backend-адаптером
и career-ops парсером; в обоих хранилищах одна запись, ключ — URL/внешний id.

**Acceptance Scenarios**:

1. **Given** hh.kz вакансия, **When** backend синхронизация и career-ops scan выполнены,
   **Then** оба используют канонический URL и не создают дублей.
2. **Given** Telegram-фид, **When** career-ops читает его, **Then** сохраняется ссылка на
   сообщение и канал.

### Edge Cases

- У пользователя ещё нет полного CV → шаблон с `TODO`, `doctor` предупреждает, не выдумывает опыт.
- Парсер не может достучаться до источника → ненулевой выход/ошибка, career-ops делает fallback/пропуск, алерт.
- Капча/логин на источнике → ошибка, без обхода.
- `career-ops/` обновлён → пользовательские файлы и `local/kz` не потеряны (setup-скрипт идемпотентен).
- Два источника дают одну вакансию → дедуп по URL/компании+должности.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-701**: Репозиторий MUST содержать шаблоны `career-ops-kz/templates/` для `cv.md`, `config/profile.yml`, `modes/_profile.md`, `portals.yml`.
- **FR-702**: Setup-скрипт MUST копировать шаблоны в `career-ops/` идемпотентно и не перезаписывать пользовательские файлы без `--force`.
- **FR-703**: Шаблон профиля MUST содержать target-роли Fullstack (TypeScript, React, Next.js, Node.js, NestJS), вторичный Java/Spring, архетипы, компенсацию ($4 000 net; запрос ~$5 100 gross / 2,35 млн ₸ обычная компания или ~$4 530 gross / 2,09 млн ₸ Astana Hub), RU/EN сегменты и блок ЕАЭС/релокации.
- **FR-704**: Шаблон CV MUST запрещать выдуманные компании, даты, метрики и навыки; неизвестные данные помечаются `TODO`.
- **FR-705**: `portals.yml` MUST содержать local parser записи KZ-источников с `format: jobs-json-v1`.
- **FR-706**: Парсеры MUST поддерживать hh.kz, Astana Hub, Workbench, Telegram-фид; опционально Taylor.kz.
- **FR-707**: Парсеры MUST иметь фикстуры и тесты; не использовать реальные токены в тестах.
- **FR-708**: Парсеры MUST соблюдать лимиты источников и не обходить капчу/логин.
- **FR-709**: Дубликаты MUST устраняться по каноническому URL/внешнему id.
- **FR-710**: `doctor --cli opencode` и `validate-portals.mjs` MUST проходить после setup (кроме явно отмеченных optional/TODO).
- **FR-711**: Персональные данные (реальное CV, контакты, токены) MUST NOT коммититься в общий репозиторий.
- **FR-712**: Документация `career-ops-kz/README.md` MUST описывать заполнение, проверки, обновление career-ops и smoke.

### Key Entities

- **Career profile files**: `cv.md`, `config/profile.yml`, `modes/_profile.md`, `portals.yml`.
- **Local parser script**: исполняемый файл, печатающий `jobs-json-v1` в stdout.
- **KZ feed**: нормализованный JSON от backend для Telegram/Astana Hub/Workbench.

## Success Criteria *(mandatory)*

- **SC-701**: После setup `doctor` и `validate-portals` проходят; нет отсутствующих пользовательских файлов.
- **SC-702**: Oграниченный scan находит вакансии минимум из hh.kz и одного дополнительного KZ-источника.
- **SC-703**: Повторный scan не создаёт дублей.
- **SC-704**: В git нет реального CV/контактов/токенов; только шаблоны и примеры.
- **SC-705**: Сгенерированное CV на тестовой вакансии не содержит фактов вне `cv.md`/профиля.

## Assumptions

- Реальное CV предоставлено: `/Users/Dzmitry_Tamashevich/work/smn/career-docs/2026-12-interview-prep/01-cv/cv-fullstack-2026-12-en.md`; профиль заполняется по нему без выдумок.
- Целевая компенсация: $4 000 net/мес; gross-запрос ~$5 100 (обычная компания) или ~$4 530 (Astana Hub).
- `career-ops` остаётся отдельным checkout в `career-ops/` (игнорируется корневым git).
- KZ-парсеры переиспользуют backend-адаптеры/фиды, чтобы не дублировать логику интеграций (фича 002).
