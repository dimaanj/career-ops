---
name: stack-standards
description: "Use when writing or reviewing backend (FastAPI/Pydantic/SQLAlchemy/Alembic) or frontend (React/TypeScript/Vite/Playwright) code for this repo: enforce current stack patterns and ban outdated idioms."
---

# Stack Standards

Практики для текущего стека проекта. Версии — из `backend/pyproject.toml` и
`frontend/package.json`: Python 3.12+, FastAPI 0.115+, Pydantic 2.7+,
pydantic-settings 2.3+, SQLAlchemy 2.0+, Alembic 1.13+, httpx 0.27+,
pytest 8+; React 19, TypeScript 7, Vite 8, Playwright 1.66+.

Перед использованием незнакомого API проверь актуальную документацию через скилл
`docs-lookup` (Context7 или официальные доки/исходники установленной версии).
Границы модулей, контракты, порты/адаптеры, вертикальные срезы, строгая типизация,
реестры и обработка ошибок — по скиллу `architecture-guidelines`.

## Backend

- **FastAPI:** `APIRouter(tags=[...])`, зависимости через `Depends`/`Annotated`,
  `lifespan` при необходимости, а не `@app.on_event("startup")`. Явные response_model
  и статусы. Роутеры тонкие: бизнес-логика в сервисах/модулях, типизированные ошибки
  преобразуются в HTTP на границе; никаких голых `except Exception` и молчаливых `pass`.
  Роутер не импортирует приватные хелперы другого роутера; ORM-модели не отдаются
  наружу — только Pydantic-схемы и явные мапперы `to_*`.
- **Pydantic v2:** `model_config = ConfigDict(...)`, `field_validator`/
  `model_validator`, `model_validate`, `model_dump(mode="json")`. Запрещены v1-идиомы:
  `class Config`, `orm_mode`, `parse_obj`, `.dict()`, `.json()`.
- **Settings:** `pydantic-settings` `BaseSettings` + `SettingsConfigDict`, новые env —
  с дефолтом и в `.env.example`. Не читать `os.environ` в бизнес-коде.
- **SQLAlchemy 2.0:** `DeclarativeBase`, `Mapped[...]`, `mapped_column(...)`,
  `session.scalars(select(...))`, `session.scalar(...)`. Запрещены `declarative_base()`,
  `Query`, `Session.query`, legacy 1.x-стиль. Сессии — через `session_factory`/
  зависимости, закрывать через context manager.
- **Время:** только UTC-aware `datetime.now(timezone.utc)` (в проекте `utcnow()`).
  Запрещён `datetime.utcnow()`.
- **Alembic:** любое изменение схемы — миграция в `backend/alembic/versions/` с
  upgrade и downgrade. `Base.metadata.create_all` в production-коде запрещён (только
  тесты/явный bootstrap). После миграций обнови тесты upgrade/downgrade.
- **Секреты/приватность:** никаких токенов/initData/email/тел в логах и ADR. Логи —
  через структурированный логгер с фиксированным полем `event`, без f-string с PII.
- **Auth/HITL:** не ослаблять проверку `initData` HMAC, `auth_date`, allowlist,
  approval-гейт, версию артефакта и idempotency. Внешние действия — только после
  записанного approve; по умолчанию `EXECUTION_MODE=simulated`.
- **Rate limiting:** лимиты применяются middleware/сервисом, заголовки downstream не
  перезаписываются. In-memory состояние — с ограничением роста (TTL/eviction).
- **HTTP-клиенты:** `httpx` (sync в sync-коде, `AsyncClient` в async), таймауты и
  обработка ошибок явные. Не использовать `requests` в async-эндпоинтах.
- **Стиль:** роутеры в `backend/app/routers/`, схемы в `backend/app/schemas.py`,
  доменная логика в сервисах/модулях, маленькие функции, понятные имена. Длинные
  ветвления бизнес-логики по типам — через типизированный реестр/стратегию, а не
  растущий `if/elif/switch`. Очевидные комментарии, `TODO`-заглушки, закомментированный
  код и неиспользуемые импорты запрещены. Комментарий `ADR:` над
  классом/функцией/константой, реализующей решение, — обязательное исключение (см.
  `docs/adr/README.md`).

## Frontend

- **React 19 + TypeScript strict:** функциональные компоненты и хуки; без `any`,
  `@ts-ignore`, `@ts-expect-error` и небезопасных кастов `as`; для неизвестного —
  `unknown` + guard. `noUnusedLocals`/`noUnusedParameters` включены.
- **Вертикальные срезы:** новый код фичи — в `frontend/src/features/<feature>/` с
  публичным `index.ts`; без кросс-импортов между фичами; общее — в `src/shared/` по
  rule of three; связывание — композицией в `src/app/` (сейчас `App.tsx`). Текущие
  `src/components/*` — легаси до отдельной миграции. Компоненты тонкие: рендер и
  доступность; запросы/логика — в хуках (`useApi`, `useEventStream`, хуки среза), не
  `fetch` в JSX.
- **Сеть:** все запросы через `frontend/src/api.ts`; заголовок
  `X-Telegram-Init-Data` на каждом `/api/v1`-запросе. Не хранить auth в
  `localStorage`/URL. `initDataUnsafe` не использовать для авторизации.
- **SSE:** `useEventStream` — реконнект с `Last-Event-ID`, fallback на polling,
  чистая отписка при unmount, никаких утечек таймеров.
- **Безопасность UI:** не использовать `dangerouslySetInnerHTML`; не вставлять
  пользовательский текст как HTML.
- **Стиль:** компоненты в `frontend/src/components/`, стили и CSS-переменные в
  `frontend/src/styles.css`, общие типы в `types.ts`, утилиты в `utils.ts`.
  Мобильный viewport 390×844, доступные имена (`aria-label`, роли), состояния
  loading/error/empty, без layout overflow и без фиксированных задержек.
- **E2E:** селекторы по ролям/тексту, `expect(...).toBeVisible()`/`toHaveCount`,
  никаких `waitForTimeout`; данные изолированы (см. спеку текущей фичи).

## Зависимости и контракты

- **Contract-First:** источник истины — `backend/app/schemas.py` (Pydantic),
  `specs/.../contracts/api.md` и синхронный `frontend/src/types.ts`. Изменение API
  начинается с контракта и тестов; новые эндпоинты — с явной схемой/`response_model`,
  без безымянных `dict`. Не ослаблять и не дублировать контрактные типы на фронте.
- **Ошибки:** не проглатывать в `except Exception: pass`/пустом `catch`/
  `console.log`. Backend — типизированные доменные ошибки + маппинг в HTTP на границе;
  frontend — состояния ошибок/повтор в хуках, понятное сообщение пользователю.
- **Ports & Adapters:** чистая логика не импортирует FastAPI/SQLAlchemy/внешние SDK;
  интеграции — через `Protocol`-порт и адаптер, внедряемый через `app.state`/deps;
  тесты используют fake-адаптер. Для простого CRUD слои не плодить (YAGNI).
- Новые зависимости — только с явным обоснованием и разрешением в handoff; проверь,
  что стандартная библиотека/уже установленный пакет не решает задачу.
- Не менять публичный API-контракт без обновления `specs/.../contracts/api.md`,
  `frontend/src/types.ts`, тестов и (если решение архитектурное) ADR.
- Не менять чужие файлы вне allowed files. Мёртвый код, неиспользуемые импорты и
  тестовые алиасы в production-коде не оставлять.

## Проверки

```bash
cd backend && uv run pytest
cd frontend && npm run typecheck && npm run build
cd frontend && npm run test:e2e
./scripts/check.sh
```

## Источник

Собрано по текущему стеку репозитория и практике `anthropics/skills` /
`skills.sh`: жёсткие актуальные паттерны фреймворков, запрет устаревших API,
проверка документации перед генерацией кода.
