---
name: architecture-guidelines
description: "Use when planning, implementing or reviewing any cross-layer change: contract-first API/schemas, strict typing, registries, error handling, backend boundaries/ports and frontend vertical slices adapted to this FastAPI + React repo."
---

# Architecture Guidelines (project adaptation)

Адаптация Fullstack Engineering & Architecture Guidelines под Job Search Mini App:
backend — FastAPI + Pydantic v2 + SQLAlchemy 2 + SQLite/Alembic; frontend — React 19 +
TypeScript + Vite; контракт — `backend/app/schemas.py`,
`specs/.../contracts/api.md`, `frontend/src/types.ts`. Цель — модульный,
типобезопасный, расширяемый код без оверинжиниринга и AI slop, в рамках конституции.

Текущий код — MVP-базис. Правила обязательны для нового и изменяемого кода. Не
делай big-bang рефакторинг существующих файлов ради соответствия: трогаемый код
исправляй по пути, остальное выноси в отдельную спеку/задачу с апрувом.

## 1. Базовые стандарты качества (Anti-AI-Slop)

- **Contract-First.** Источник истины API — Pydantic-схемы в `backend/app/schemas.py`
  (request/response), задокументированные в `specs/.../contracts/api.md`; frontend
  типы в `frontend/src/types.ts` обязаны совпадать с этими схемами. Любое изменение
  API/формы данных начинается с контракта: изменить схемы → обновить `contracts/api.md`
  → обновить `frontend/src/types.ts` в той же задаче → тесты. Не дублировать
  контрактные типы ad hoc в компонентах/роутерах. Новые/изменяемые эндпоинты —
  с явным `response_model`/Pydantic-схемой, а не с безымянным `dict`.
- **Строгая типизация.** Frontend: запрещены `any`, `@ts-ignore`, `@ts-expect-error`
  и небезопасные `as`; для неизвестных данных — `unknown` + проверка/guard, `as const`
  только для литералов. Backend: явные типы Pydantic/SQLAlchemy; в новом коде нет
  `Any` без причины, `# type: ignore` без комментария-причины, необработанных dict
  на границах API/БД. Существующие единичные касты (`api.ts`) — легаси, не тиражировать.
- **Open/Closed через реестры и стратегии.** Для бизнес-логики с типами/вариантами
  (решения по approval, правила/каналы алертов, нотификаторы, channel mapping,
  renderers статусов) использовать типизированный реестр `dict[Type, Handler]` /
  `Record<Type, Handler>` или Strategy/Protocol-обработчик, а не растущие цепочки
  `if/elif`/`switch`. Новый тип поведения = новый обработчик + регистрация, без
  переписывания существующего кода. Для двух простых веток реестр не нужен (YAGNI).
  Реестр бизнес-логики живёт в сервисе/домене, а не в роутере/компоненте.
- **Обработка ошибок.** Запрещено проглатывать ошибки через `except Exception: pass`
  или пустой `catch`/`console.log`. Backend: доменные/прикладные ошибки — типизированные
  исключения (например, `DomainError`/`NotFoundError`/`ConflictError` в сервисе),
  преобразование в HTTP-статус (`HTTPException`/exception handler) происходит на
  границе роутера. Логирование — структурированное, с фиксированным `event`, без PII
  и секретов; defensive-пути auth/alert алертов логируют причину и не ломают ответ.
  Frontend: ошибки API/состояния обрабатываются в хуках (`ApiError`, `error`/`retry`),
  пользователь видит понятное сообщение; отмена запроса обрабатывается явно, а не
  молчаливым `catch`. Не отдавать наружу stack trace/внутренние детали.
- **Чистота кода.** Не писать очевидные комментарии (`// получаем пользователя`),
  не оставлять `TODO`/`FIXME`-заглушки, закомментированный код, неиспользуемые импорты
  и мёртвые ветки. Следовать YAGNI/KISS и rule of three; обязательные комментарии
  `ADR:` над символами и пояснения неочевидных инвариантов — исключение.

## 2. Backend — модульный монолит (адаптация под FastAPI)

### Изоляция модулей

- Роутеры в `backend/app/routers/` — HTTP-адаптеры: auth/зависимости, валидация,
  вызов сервиса/модуля, маппинг в схему, статус. Они не содержат длинную бизнес-логику
  и не импортируют приватные хелперы (`_...`) другого роутера.
- Общая бизнес-логика — в `backend/app/services.py` или в выделенном модуле
  `backend/app/modules/<feature>/`. Публичный API модуля — только через корневой
  `__init__.py` (re-export нужных функций/классов/типов); внутренние файлы модуля не
  импортируются снаружи. Соседние модули общаются через публичный API или доменные
  события (`record_event`/сервис событий).
- Если модуль ещё не выделен, не создавай `modules/` ради одного CRUD-хелпера;
  выделяй, когда появилась своя доменная логика/несколько файлов или интеграция.
  Не переноси существующие роутеры массово без отдельной задачи.

### Ports & Adapters (гексагональные границы)

- Чистая доменная/прикладная логика не импортирует FastAPI (`Request`,
  `HTTPException`), SQLAlchemy (`Session`) или внешние SDK/HTTP-клиенты. Работа с БД,
  HTTP и внешними сервисами идёт через интерфейсы-порты (`typing.Protocol`/ABC).
- Адаптеры (SQLAlchemy-репозиторий, httpx-клиент Telegram/Gmail/hh.kz/Hunter,
  webhook) реализуют порт и внедряются через `app.state`/зависимости/фабрику.
  Пример ориентира — `AlertNotifier` с фабрикой клиента: тесты подменяют адаптер, а
  не внутренности реализации. Внешние интеграции из P1-005 обязаны иметь порт и
  fake-адаптер для тестов; live-режим выключен по умолчанию.
- Для простого CRUD не плоди порты/слои (YAGNI). Порты нужны там, где есть реальная
  доменная логика, побочные эффекты или внешняя зависимость.

### Разделение моделей БД и API

- Никогда не возвращать ORM-модель напрямую из контроллера/роутера. Только Pydantic
  response-схема и явный маппер (`to_vacancy_summary`, `to_approval_summary`, новые
  `to_*` в сервисе/модуле). Не отдавать внутренние колонки/служебные поля
  (`decision_response`, токены) наружу.
- Request-схемы и ORM-модели раздельны; изменение схемы БД — через Alembic-миграцию,
  изменение API — через схемы/контракт/тесты.

## 3. Frontend — вертикальные срезы (адаптация под текущий Vite-проект)

- Новую фичу/крупный кусок функциональности размещать в
  `frontend/src/features/<feature>/`: UI-компоненты, хуки запросов/состояния, хелперы
  и публичный `index.ts`. Целевые срезы: `dashboard`, `vacancies`, `approvals`,
  `agent`, `settings`. Текущие плоские `src/components/*` — легаси: не переименовывать
  массово без отдельной задачи; при существенной переработке фичи переносить в срез.
- **Запрет кросс-импортов между фичами.** `features/A` никогда не импортирует
  `features/B`. Общий UI/утилиты/типы — в `frontend/src/shared/` и только по rule of
  three (нужно минимум в 2–3 местах) или в уже существующих общих `src/api.ts`,
  `src/types.ts`, `src/utils.ts`. Связывание фич — только композицией в `src/app/`
  (сейчас `src/App.tsx`) через props/`children`.
- **Строгий Public API.** `src/app/` импортирует фичу только через её корневой
  `index.ts`. Внутренние файлы среза снаружи не импортируются.
- **Тонкие роуты и компоненты.** `src/app/`/`App.tsx` — маршрутизация, навигация и
  сборка экрана; UI-компоненты — рендеринг и доступность; запросы к API — через
  `src/api.ts` и кастомные хуки (`useApi`, `useEventStream`, хуки среза). Никаких
  `fetch` в компонентах и сложной бизнес-логики в JSX.

## 4. Алгоритм работы над задачей (встроен в оркестрацию)

1. **PLAN (без кода).** В плане перечислить затрагиваемые контракты
   (`schemas.py`, `contracts/api.md`, `types.ts`), модули/слои backend и срезы
   frontend, границы/порты. Для крупной задачи — дождаться `Approve plan`.
2. **CONTRACTS.** Сначала создать/обновить Pydantic-схемы и `contracts/api.md`,
   синхронно `frontend/src/types.ts`; контрактные/поведенческие тесты — до реализации
   (TDD, см. `test-driven-development`).
3. **IMPLEMENT + TESTS.** Backend и frontend по правилам выше; бизнес-логику покрыть
   юнит-тестами без HTTP/ORM там, где она чистая, интеграционными — на границах,
   behaviour-тестами — без моков самой тестируемой логики (`test-quality-review`).
4. **VERIFICATION LOOP.** Перед завершением обязательно выполнить адаптированный
   набор: `cd backend && uv run pytest`, `cd frontend && npm run typecheck`,
   `cd frontend && npm run build`, `cd frontend && npm run test:e2e`, полный гейт
   `./scripts/check.sh`, `git diff --check`. Эквиваленты `pnpm typecheck/lint/test`
   появятся после P1-006 (ruff/mypy/ESLint); новые lint/type/test-гейты обязательны,
   как только добавлены. Все ошибки исправить до сдачи; заявлять успех только по
   свежему выводу (`verification-before-completion`).

## Чек-лист для ревьюера

- [ ] Изменение начинается с контракта; `schemas.py`, `contracts/api.md`,
      `types.ts` синхронны; новые эндпоинты имеют явные схемы/`response_model`.
- [ ] Нет новых `any`/`@ts-ignore`/`@ts-expect-error`/небезопасных `as`; backend-типы
      явные; ошибки типизированы и не проглатываются.
- [ ] Бизнес-ветвления с типами — через реестр/стратегию, а не длинный if/elif/switch;
- [ ] Нет очевидных комментариев, TODO-заглушек, закомментированного/мёртвого кода.
- [ ] Роутеры тонкие; нет импортов приватных хелперов/внутренностей соседних модулей;
      ORM-модели не возвращаются наружу; есть мапперы `to_*`.
- [ ] Чистая логика не зависит от FastAPI/SQLAlchemy/внешних SDK; интеграции — через
      порт+адаптер; для них есть fake в тестах.
- [ ] Frontend: новый код в `features/<feature>/` с `index.ts`; нет кросс-импортов
      между фичами; общее — в `shared/` по rule of three; `app/` — композиция;
      компоненты тонкие, запросы в хуках.
- [ ] Verification loop выполнен; отчёт содержит точные команды и результаты.

## Адаптация исходных терминов

| Исходная практика | В этом репозитории |
|---|---|
| `packages/contracts` + Zod/`z.infer` | `backend/app/schemas.py` (Pydantic) + `contracts/api.md` + `frontend/src/types.ts` |
| `apps/api`, `src/modules/*`, `index.ts` | `backend/app/routers/*` (HTTP) + сервисы/`backend/app/modules/<feature>/` с публичным `__init__.py` |
| `domain/`, `application/`, `infrastructure/` | чистая логика без FastAPI/SQLAlchemy/SDK; порты `Protocol`; адаптеры на границе (`app.state`, клиенты) |
| `apps/web`, `src/features/*`, `src/app/`, `src/shared/` | `frontend/src/features/<feature>/`, `src/app/` (сейчас `App.tsx`), `src/shared/` (rule of three); текущие `components/` — легаси |
| `pnpm typecheck/lint/test` | `npm run typecheck`, `npm run build`, `npm run test:e2e`, `uv run pytest`, `./scripts/check.sh`; lint/type-гейты P1-006 |
