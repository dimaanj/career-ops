# 0008 — Изолированные E2E: env-параметры, свежая БД и reset-фикстура

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `003-frontend-e2e`
- **Спека:** `ongoing/P0-003-sse-e2e-isolation/spec.md`

## Контекст

Playwright-конфиг жёстко задавал порт `8001`, файл `data/e2e.db` и не включал
test-only reset, а `miniapp.spec.ts` выполнялся в `serial` и делил изменяемое
состояние между тестами. Из-за этого тесты зависели от порядка, не могли
использовать CI-шарды с изолированными портом/БД (FR-309, FR-310, FR-312) и не
проверяли live SSE и polling fallback (FR-311, SC-304). Backend уже предоставляет
`POST /api/v1/test/reset` с токеном `X-E2E-Token` только при `E2E_TEST_MODE=true` и
`APP_ENV != production` (см. `0007`).

## Решение

- `frontend/playwright.config.ts` читает env-параметры:
  `E2E_PORT` (по умолчанию `8001`), `E2E_DB` (по умолчанию `./data/e2e.db`,
  трактуется относительно `cwd` backend'а) и `E2E_RESET_TOKEN` (по умолчанию
  `e2e-reset-token`, пустое значение заменяется дефолтом, чтобы токен был непустым).
  `E2E_PORT` валидируется как целое число 1–65535 (только цифры); некорректное
  значение приводит к немедленной ошибке конфига до запуска shell/URL.
  `baseURL` и `webServer.url` строятся из выбранного порта.
- `webServer` запускается с `cwd: '../backend'`, удаляет выбранную БД и её
  `-wal`/`-shm`/`-journal` до миграций, передаёт `DEV_MODE=true`, `APP_ENV=development`,
  `E2E_TEST_MODE=true`, `E2E_RESET_TOKEN`, `SEED_DEMO=true`,
  `DATABASE_URL=sqlite:///<db>`, выполняет `uv run alembic upgrade head`, затем
  `uv run uvicorn app.main:app --host 127.0.0.1 --port <E2E_PORT>`.
  Сохранены `workers: 1` и `reuseExistingServer: false`.
- `frontend/e2e/fixtures.ts` экспортирует `test` и `expect`, добавляя auto-фикстуру
  `resetDb`: перед каждым тестом она вызывает `POST /api/v1/test/reset` через
  Playwright `request` с заголовком `X-E2E-Token`, проверяет статус `200` и тело
  `{"status":"reset"}`.
  Все spec-файлы импортируют `test` только из `./fixtures`.
- `miniapp.spec.ts` больше не использует `mode: 'serial'`: каждый сценарий стартует
  с чистого seeded-состояния, поэтому порядок запуска не важен. `sse-live.spec.ts`
  проверяет live-обновление счётчика апрувов по SSE без перезагрузки (≤5 с), а
  `polling-fallback.spec.ts` блокирует SSE через `page.route` и ждёт обновление по
  polling (≤15 с).

## Альтернативы

- **Несколько параллельных воркеров на одном backend и одной БД:** отклонено
  утверждённым решением спеки; параллельность достигается CI-шардами с разными
  `E2E_PORT`/`E2E_DB`, а локально сохраняется `workers: 1`.
- **Сбрасывать БД напрямую SQL-скриптом из Playwright:** отклонено; reset endpoint —
  единственный контрактный способ, он также очищает in-memory rate limiter и
  пересоздаёт demo-данные.
- **Мокать reset в тестах:** отклонено; фикстура должна проверять реальный HTTP-контракт
  и ловить поломку авторизации/режима reset.
- **Оставлять `serial` и чистить состояние UI-шагами:** отклонено; это сохраняет
  зависимость от порядка и ломает шардирование.
- **Хранить токен reset в frontend-бандле или `localStorage`:** отклонено; токен
  передаётся только из E2E-окружения в заголовке тестового запроса и не попадает в
  production-код.

## Последствия

- Каждый тест делает один дополнительный HTTP-запрос reset; время прогона немного
  растёт, зато тесты независимы от порядка и могут запускаться шардами.
- Для CI задачи `003-ci` контракт env: `E2E_PORT` (например `8101`/`8102`) и
  `E2E_DB` (например `./data/e2e-1.db`/`./data/e2e-2.db`), при необходимости
  `E2E_RESET_TOKEN`; Playwright сам удаляет старую БД и поднимает отдельный backend
  на шард.
- Дефолтный токен `e2e-reset-token` предназначен только для локального E2E; endpoint
  в production отсутствует независимо от значения токена.

## Ссылки в коде

- `frontend/playwright.config.ts` — env-параметры, `baseURL`, свежая БД и
  webServer-команда.
- `frontend/e2e/fixtures.ts::test` — auto-фикстура `resetDb` с реальным HTTP reset.
- `frontend/e2e/miniapp.spec.ts` — сценарии без `serial` и зависимости от порядка.
- `frontend/e2e/sse-live.spec.ts` — live SSE обновление и проверка reconnect-заголовка.
- `frontend/e2e/polling-fallback.spec.ts` — обновление по polling при заблокированном
  SSE.

## Связанные ADR

- `docs/adr/0007-003-backend-core-test-reset-endpoint.md` — test-only reset endpoint,
  токен и сброс состояния.
- `docs/adr/0009-003-frontend-e2e-sse-reconnect-last-event-id.md` — заголовок
  `Last-Event-ID` при реконнекте SSE.
