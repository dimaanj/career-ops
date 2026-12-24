# Feature Specification: 005 — Production-деплой, бэкапы, lint/coverage-гейты

**Feature Branch**: `005-production-quality`
**Created**: 2026-12-24
**Status**: Draft
**Input**: "Добавить production-деплой, бэкапы, lint/coverage-гейты (ruff, mypy, ESLint)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Запуск Mini App в production по HTTPS (Priority: P1)

Администратор разворачивает приложение на VPS одной инструкцией: образ собирается,
миграции применяются, HTTPS настроен, `/healthz` и `/readyz` зелёные, Mini App
открывается из Telegram.

**Independent Test**: На чистом Linux-хосте выполнить шаги `docs/DEPLOYMENT.md` в Docker
Compose; проверить HTTPS, `/readyz`, открытие Mini App через бота.

**Acceptance Scenarios**:

1. **Given** чистый VPS и `.env.production`, **When** выполнены `docker compose up -d`,
   **Then** API и Caddy запущены, `/healthz`=200, `/readyz`=200, HTTPS-сертификат валиден.
2. **Given** `DEV_MODE=true` или `SEED_DEMO=true` в production, **When** контейнер стартует,
   **Then** старт запрещён, в логах понятная ошибка.
3. **Given** новая версия, **When** deploy-скрипт выполняется,
   **Then** сначала создаётся бэкап, затем `alembic upgrade head`, затем рестарт и smoke.

### User Story 2 — Восстановление после сбоя (Priority: P1)

Система ежедневно делает бэкап SQLite и артефактов с проверкой целостности. Администратор
может восстановить БД из бэкапа по инструкции.

**Independent Test**: `scripts/backup.sh` создаёт `.db.gz`, `PRAGMA integrity_check`=ok;
`scripts/restore.sh` восстанавливает копию в temp-каталог, данные совпадают.

**Acceptance Scenarios**:

1. **Given** рабочая БД, **When** запущен `scripts/backup.sh`,
   **Then** создан сжатый бэкап, integrity ok, ротация соблюдена.
2. **Given** ошибка бэкапа (нет места/прав), **When** скрипт завершился,
   **Then** ненулевой код выхода, запись в лог, алерт `backup.failed`.
3. **Given** бэкап и пустой каталог, **When** запущен `scripts/restore.sh`,
   **Then** БД восстановлена, API проходит smoke на восстановленной БД.

### User Story 3 — Единые lint/coverage-гейты (Priority: P1)

Разработчик и CI запускают одинаковые проверки. PR не проходит при ошибках ruff, mypy,
ESLint, typecheck, падении тестов или покрытии ниже порога.

**Independent Test**: `./scripts/check.sh` и GitHub Actions падают при намеренной ошибке
линтера/типа/теста и проходят на чистом коде.

**Acceptance Scenarios**:

1. **Given** неиспользуемый импорт в Python, **When** запущен `ruff check`,
   **Then** ненулевой код выхода, CI красный.
2. **Given** ошибка типов, **When** запущен `mypy app`, **Then** ошибка и красный CI.
3. **Given** нарушение ESLint в TSX, **When** запущен `npm run lint`, **Then** ошибка.
4. **Given** покрытие backend ниже 80%, **When** запущен `pytest --cov`, **Then** гейт падает.

### User Story 4 — Безопасная эксплуатация (Priority: P2)

Контейнер работает не от root, секреты не попадают в образ и git, логи ротируются,
зависимости проверяются на уязвимости.

**Independent Test**: Проверить образ (нет `.env`, non-root user), `docker compose config`,
запуск audit-команд.

**Acceptance Scenarios**:

1. **Given** собранный образ, **When** проверен пользователь контейнера,
   **Then** процесс запущен не от root.
2. **Given** `.env` на хосте, **When** выполнен `git status`/сборка образа,
   **Then** секреты не попали в репозиторий и образ.

### Edge Cases

- Диск заполнен → бэкап падает с алертом, старые бэкапы не удаляются до успешного нового.
- Несовместимая миграция → остановка деплоя, откат образа и восстановление pre-migration бэкапа.
- Caddy не получил сертификат → healthcheck/документация по DNS и портам 80/443.
- SQLite locked при бэкапе → busy_timeout/повтор; бэкап через online backup API.
- CI без секретов: E2E использует `DEV_MODE=true` и фиктивный `BOT_TOKEN`.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-501**: System MUST иметь multi-stage Dockerfile: сборка frontend + runtime backend, non-root пользователь.
- **FR-502**: System MUST иметь `docker-compose.prod.yml` с сервисами `api` и `caddy` (HTTPS) и volume для данных/бэкапов.
- **FR-503**: System MUST запрещать production-старт при `DEV_MODE=true`, `SEED_DEMO=true` или пустом `BOT_TOKEN`.
- **FR-504**: System MUST применять миграции Alembic в entrypoint/скрипте деплоя до старта API.
- **FR-505**: System MUST иметь `scripts/backup.sh`: online backup SQLite, `integrity_check`, gzip, ротация 7 daily + 4 weekly, ненулевой код при ошибке.
- **FR-506**: System MUST иметь `scripts/restore.sh` с подтверждением и проверкой восстановленной БД.
- **FR-507**: System MUST создавать pre-migration бэкап в deploy-скрипте.
- **FR-508**: System MUST иметь `docs/DEPLOYMENT.md` и `docs/RUNBOOK.md` (деплой, откат, восстановление, smoke).
- **FR-509**: Backend MUST проходить `ruff check`, `ruff format --check`, `mypy app`.
- **FR-510**: Backend tests MUST запускаться с `pytest --cov=app` и порогом покрытия 80% строк.
- **FR-511**: Frontend MUST проходить `eslint .`, `tsc --noEmit`, `vite build`, Playwright E2E.
- **FR-512**: `scripts/check.sh` и GitHub Actions MUST запускать все гейты; падение любого гейта блокирует merge.
- **FR-513**: CI MUST собирать Docker-образ (или проверять сборку) и запускать smoke `/healthz`/`/readyz`.
- **FR-514**: System MUST логировать контейнеры с ротацией и иметь healthcheck для `api`.
- **FR-515**: System MUST иметь проверку уязвимостей зависимостей (`pip-audit`, `npm audit`) и secret-scan (gitleaks или аналог) в CI.

### Key Entities

- **BackupArtifact**: файл бэкапа, timestamp, размер, статус integrity.
- **Release**: версия образа/коммит, дата деплоя, результат smoke.

## Success Criteria *(mandatory)*

- **SC-501**: Чистый деплой по `docs/DEPLOYMENT.md` занимает не более 15 минут и заканчивается зелёными `/healthz` и `/readyz`.
- **SC-502**: Бэкап и восстановление проверены автоматическим тестом; restore возвращает то же число строк.
- **SC-503**: Все lint/type/test/coverage/E2E гейты выполняются одной командой и в CI.
- **SC-504**: В образе и git нет секретов и `.env`.
- **SC-505**: Откат релиза описан и проверен на тестовом стенде.

## Assumptions

- Production-хост — один Linux VPS с Docker Compose и доменом.
- SQLite остаётся хранилищем MVP; внешние бэкапы опциональны.
- CI использует GitHub Actions; секреты для деплоя не требуются на первом этапе (деплой вручную по runbook).
