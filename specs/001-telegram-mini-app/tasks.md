# Tasks: Telegram Mini App для управления поиском работы

**Input**: Design documents from `/specs/001-telegram-mini-app/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md

**Tests**: Included for backend auth, API, approval transitions, and idempotency.

**Organization**: Tasks are grouped by user story. US1 and US2 are the P1 MVP.

## Phase 1: Setup (Shared Infrastructure)

- [x] T001 Create backend project files: `backend/pyproject.toml`, `backend/.env.example`, `backend/README.md`
- [x] T002 Create frontend project files: `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.ts`, `frontend/index.html`
- [x] T003 [P] Add root `.gitignore` for Python, Node, SQLite, `.env`, `.specify` private files

---

## Phase 2: Foundational (Blocking Prerequisites)

- [x] T004 Implement settings in `backend/app/config.py`
- [x] T005 Implement database engine, session factory, and Base in `backend/app/database.py`
- [x] T006 Implement ORM models in `backend/app/models.py`
- [x] T007 Implement Pydantic schemas in `backend/app/schemas.py`
- [x] T008 Implement Telegram initData validation and auth dependency in `backend/app/auth.py`
- [x] T009 Implement demo seed in `backend/app/seed.py`
- [x] T010 Implement app factory, CORS, lifespan, healthz in `backend/app/main.py`

**Checkpoint**: Foundation ready; app starts and validates auth.

---

## Phase 3: User Story 1 - Утренний обзор статусов (Priority: P1) 🎯 MVP

**Goal**: Пользователь видит счётчики статусов, очередь апрувов, последний запуск и алерты.

**Independent Test**: `GET /api/v1/summary` возвращает counts, approvals_pending, last_run, alerts.

### Tests for User Story 1

- [x] T011 [P] [US1] Add auth tests in `backend/tests/test_auth.py`
- [x] T012 [P] [US1] Add summary contract test in `backend/tests/test_api.py`

### Implementation for User Story 1

- [x] T013 [US1] Implement `GET /api/v1/summary` in `backend/app/routers/summary.py`
- [x] T014 [US1] Implement Dashboard component in `frontend/src/components/Dashboard.tsx`

---

## Phase 4: User Story 2 - Апрув, правка и отклонение пакета (Priority: P1)

**Goal**: Пользователь одобряет, редактирует, перегенерирует или пропускает пакет; действия идемпотентны.

**Independent Test**: `POST /approvals/{id}/decision` с `approve` создаёт действие; повтор с тем же ключом не дублирует; другое решение после апрува даёт `409`.

### Tests for User Story 2

- [x] T015 [P] [US2] Add approval workflow tests in `backend/tests/test_approvals.py`

### Implementation for User Story 2

- [x] T016 [US2] Implement approvals list, detail, decision, artifact edit in `backend/app/routers/approvals.py`
- [x] T017 [US2] Implement audit events and action creation with idempotency
- [x] T018 [US2] Implement ApprovalList and ApprovalDetail components in `frontend/src/components/`

---

## Phase 5: User Story 3 - Список вакансий и карточка с журналом (Priority: P2)

**Goal**: Поиск и фильтры вакансий, карточка с контактами, артефактами и событиями.

**Independent Test**: `GET /api/v1/vacancies?status=...&q=...` и `GET /api/v1/vacancies/{id}`.

### Tests for User Story 3

- [x] T019 [P] [US3] Add vacancy list, filters, detail, events tests in `backend/tests/test_api.py`

### Implementation for User Story 3

- [x] T020 [US3] Implement vacancies list, detail, events in `backend/app/routers/vacancies.py`
- [x] T021 [US3] Implement VacancyList, VacancyDetail, StatusBadge components in `frontend/src/components/`

---

## Phase 6: User Story 4 - Статусы агента и живые обновления (Priority: P2)

**Goal**: Статусы запусков, источников, каналов; SSE-обновления и polling fallback.

**Independent Test**: `GET /runs`, `/sources`, `/channels` возвращают данные; SSE отдаёт события.

### Tests for User Story 4

- [x] T022 [P] [US4] Add agent status and SSE auth tests in `backend/tests/test_api.py`

### Implementation for User Story 4

- [x] T023 [US4] Implement runs, sources, channels in `backend/app/routers/agent.py`
- [x] T024 [US4] Implement SSE stream in `backend/app/routers/events.py`
- [x] T025 [US4] Implement AgentStatus component and SSE/polling hook in `frontend/src/`

---

## Phase 7: User Story 5 - Настройки профиля и лимитов (Priority: P3)

**Goal**: Чтение и изменение лимитов, профиля, стоп-листа.

**Independent Test**: `GET/PUT /api/v1/settings` с валидацией.

### Implementation for User Story 5

- [x] T026 [US5] Implement settings GET/PUT with validation in `backend/app/routers/settings.py`
- [x] T027 [US5] Sync channel daily_limit when settings limits change
- [x] T028 [US5] Add settings tests in `backend/tests/test_api.py`

---

## Phase 8: Frontend Shell, API Client, Verification

- [x] T029 Implement `telegram.ts`, `api.ts`, `types.ts`, `useApi.ts` in `frontend/src/`
- [x] T030 Implement `App.tsx`, `BottomNav.tsx`, theme handling and tab routing
- [x] T031 Run backend `uv run pytest` and fix failures
- [x] T032 Run frontend `npm run typecheck` and `npm run build` and fix failures
- [x] T033 Write root/backend/frontend README run instructions and update tasks

---

## Dependencies & Execution Order

1. Phase 1-2 first (foundation).
2. Phase 3-4 (P1 MVP) next.
3. Phase 5-7 (P2/P3) after foundation.
4. Phase 8 verification last.

## MVP Scope

US1 + US2 + summary/approvals API + Dashboard/Approval UI + auth + tests.
