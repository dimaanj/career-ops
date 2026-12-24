# Implementation Plan: Telegram Mini App для управления поиском работы

**Branch**: `001-telegram-mini-app` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Note**: This plan follows the Spec Kit flow and the project constitution.

## Summary

Создать локальный веб-сервис из двух частей: FastAPI-бэкенд с проверкой Telegram `initData`,
SQLite-хранилищем и API для сводки, вакансий, апрувов, статусов агента и SSE. Второй частью
является React/TypeScript Mini App с четырьмя вкладками для просмотра статусов и апрува
действий. Внешняя отправка на MVP симулируется, но гейт апрува и аудит реальные.

## Technical Context

**Language/Version**: Python 3.12 (через `uv`), TypeScript 5.x, Node.js 24

**Primary Dependencies**: FastAPI, Uvicorn, SQLAlchemy 2.x, Pydantic 2.x, pytest, httpx;
React 19, Vite, TypeScript

**Storage**: SQLite (`backend/data/app.db`)

**Testing**: `pytest` для API, auth, переходов статусов и идемпотентности; `tsc --noEmit`
и `vite build` для frontend

**Target Platform**: macOS/Linux локально; Telegram WebApp (iOS, Android, Desktop)

**Project Type**: Web application (backend + frontend)

**Performance Goals**: ответ API менее 200 мс локально; SSE heartbeat каждые 15 секунд

**Constraints**: без внешних сервисов и без реальной отправки на MVP; секреты только из env;
CORS ограничен локальным frontend и Telegram-доменом

**Scale/Scope**: один пользователь; 4 вкладки; 15 API эндпоинтов; MVP без редактирования CV

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- Human-in-the-loop: апрув обязателен, версия артефакта проверяется. PASS.
- Spec-driven: спецификация создана до плана и задач. PASS.
- Local-first и privacy: SQLite на диске, без телеметрии, секреты в env. PASS.
- Secure by default: HMAC-проверка `initData`, allowlist, CORS, rate limit, аудит. PASS.
- Simplicity и testability: FastAPI + React, модульная структура, тесты ключевых сценариев. PASS.

## Project Structure

### Documentation (this feature)

```text
specs/001-telegram-mini-app/
├── spec.md              # Feature specification
├── plan.md              # This file
├── research.md          # Key technical decisions
├── data-model.md        # Entities and transitions
├── quickstart.md        # Local run and Telegram setup
├── contracts/api.md     # Endpoint contract
└── tasks.md             # Ordered implementation tasks
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app, CORS, startup
│   ├── config.py        # Settings from env
│   ├── database.py      # SQLAlchemy engine and session
│   ├── models.py        # ORM models
│   ├── schemas.py       # Pydantic response/request models
│   ├── auth.py          # Telegram initData validation
│   ├── seed.py          # Demo data
│   └── routers/
│       ├── __init__.py
│       ├── summary.py
│       ├── vacancies.py
│       ├── approvals.py
│       ├── agent.py
│       ├── events.py
│       └── settings.py
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_api.py
│   └── test_approvals.py
├── pyproject.toml
├── .env.example
└── README.md

frontend/
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── api.ts
│   ├── telegram.ts
│   ├── types.ts
│   ├── styles.css
│   ├── hooks/
│   │   └── useApi.ts
│   └── components/
│       ├── Dashboard.tsx
│       ├── VacancyList.tsx
│       ├── VacancyDetail.tsx
│       ├── ApprovalList.tsx
│       ├── ApprovalDetail.tsx
│       ├── AgentStatus.tsx
│       ├── StatusBadge.tsx
│       └── BottomNav.tsx
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
└── README.md
```

**Structure Decision**: web application с отдельными `backend/` и `frontend/` в корне
проекта. Backend обслуживает `/api/v1`, frontend собирается Vite и проксирует `/api` на
`http://127.0.0.1:8000` при разработке.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| SSE и polling fallback | Требование FR-012 и UX статусов | Только polling проще, но не даёт мгновенных обновлений |
| Отдельный frontend и backend | Mini App требует браузерный UI и API | Серверные шаблоны неудобны для Telegram WebApp |

## Implementation Phases

1. **Foundation**: конфиг, БД, модели, auth, схемы, seed.
2. **US1 + US2 (P1)**: summary, approvals, decision flow, audit, actions, tests.
3. **US3 + US4 (P2)**: vacancies list/detail/events, agent endpoints, SSE.
4. **US5 (P3)**: settings GET/PUT.
5. **Frontend**: API client, Telegram initData, four tabs, approval UI, SSE reconnect.
6. **Verification**: pytest, typecheck, build, local smoke test.
