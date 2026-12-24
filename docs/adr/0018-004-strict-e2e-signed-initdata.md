# 0018 — Строгий Playwright-проект с синтетическим подписанным initData

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `004-e2e-strict`
- **Спека:** `ongoing/P0-004-telegram-real-auth-tunnel/spec.md`

## Контекст

Dev E2E из P0-003 работает с `DEV_MODE=true` и не проверяет строгий вход без
dev-заглушки (FR-411, SC-401). Для проверки `DEV_MODE=false` нужен отдельный
Playwright-проект со своим backend на изолированном порту/БД, подписанным
`initData` и проверкой security headers (FR-404, FR-417, SC-405, SC-407). Реальные
токены бота и `initData` в тестах запрещены (FR-412, SC-403). Внешний
`telegram-web-app.js` не должен подменять тестовый `initData` и не должен требовать
сети.

## Решение

- `frontend/playwright.config.ts` использует project-specific `webServer` и
  `projects[].testMatch/testIgnore` из установленного Playwright 1.66.1
  (`frontend/node_modules/playwright/types/test.d.ts`: `TestProject.webServer`,
  `testMatch`, `testIgnore`; официальная документация
  <https://playwright.dev/docs/api/class-testproject#test-project-web-server>).
  Dev-проект сохраняет контракт 003: порт `E2E_PORT` (8001), БД `E2E_DB`
  (`./data/e2e.db`), `E2E_RESET_TOKEN`, существующие spec-файлы.
- Проект `strict-auth` запускает собственный backend: `E2E_STRICT_PORT` (8002), БД
  `E2E_STRICT_DB` (`./data/e2e-strict.db`), перед стартом удаляет БД и её
  `-wal`/`-shm`/`-journal`, выполняет `alembic upgrade head` и запускает uvicorn с
  `DEV_MODE=false`, `APP_ENV=staging`, `BOT_TOKEN=e2e-bot-token`,
  `ALLOWED_TELEGRAM_IDS=42`, `E2E_TEST_MODE=true`,
  `E2E_RESET_TOKEN=e2e-reset-token`, `SEED_DEMO=true`,
  `EXECUTION_MODE=simulated`, `INIT_DATA_TTL_SECONDS=3600`,
  `DATABASE_URL=sqlite:///<E2E_STRICT_DB>`, `reuseExistingServer: false`.
  Спеки `strict-auth` используют общую reset-фикстуру из `frontend/e2e/fixtures.ts`
  (заголовок `X-E2E-Token`), поэтому каждый тест стартует с чистого seeded-состояния.
- `frontend/e2e/initData.ts` генерирует синтетический `initData`: data-check-string
  из отсортированных `key=value` без `hash`, `secret_key =
  HMAC_SHA256("WebAppData", botToken)`, подпись `HMAC_SHA256(secret_key,
  data_check_string)` в hex, кодирование через `URLSearchParams`. По умолчанию
  используются только синтетические значения (`e2e-bot-token`, пользователь 42/43,
  `e2e-query`, `E2E User`).
- `frontend/e2e/strict-auth.spec.ts` до `page.goto` подменяет
  `**/telegram-web-app.js` пустой JS-заглушкой через `page.route` и задаёт
  `window.Telegram.WebApp.initData` через `page.addInitScript`. Проверяются:
  валидная подпись (200, «Обзор», «Ждут апрува: 3»), пустой `initData` (401),
  неверный токен подписи (401), чужой ID 43 (403) с баннером ошибки и кнопкой
  «Повторить», а также CSP/security headers на ответе страницы.

## Альтернативы

- **Реальный токен бота или ручной ввод `initData`:** отклонено; нарушает FR-412
  и SC-403, требует сети и секретов в тестах.
- **Строгий E2E на `DEV_MODE=true`:** отклонено; обходит проверку подписи и
  allowlist, не доказывает FR-401/FR-411.
- **Один общий top-level `webServer` для обоих проектов:** отклонено; сервер
  стартует даже при выборе одного проекта, а `DEV_MODE`/порт/БД у проектов разные.
- **Не подменять `telegram-web-app.js`:** отклонено; тест зависел бы от внешней сети,
  а скрипт Telegram мог бы перезаписать тестовый `initData`.
- **Проверять только backend-тесты auth без браузера:** отклонено; не покрывает
  передачу заголовка из frontend, баннер ошибки UI и CSP страницы.

## Последствия

- Полный `npm run test:e2e` поднимает два изолированных backend (8001/8002) и
  запускает dev- и strict-проекты; выбор `--project=strict-auth` поднимает только
  строгий сервер.
- В репозитории и артефактах нет реальных токенов/`initData`/ПДн; тестовый
  `e2e-bot-token` и пользователи 42/43 синтетические, `initData` не логируется.
- После T405 все 5 strict-тестов зелёные (`npx playwright test --project=strict-auth`
  → 5 passed); mutation check подтвердил, что поломка ключа HMAC в `buildInitData`
  роняет valid-тест (401 вместо 200), а удаление CSP в `SecurityHeadersMiddleware`
  роняет header-тест (`Content-Security-Policy header is missing`).
- CI-шарды 003 не меняются: `--shard=1/2` содержит 7 dev-тестов, `--shard=2/2` —
  5 strict-тестов; порты/БД изолированы (`E2E_PORT`/`E2E_DB` и
  `E2E_STRICT_PORT`/`E2E_STRICT_DB` проверены с 8111/8112 и 8102/8002).
- Ключевые synthetic-состояния сохранены как visual evidence в
  `docs/evidence/P0-004-telegram-real-auth-tunnel/`:
  `strict-dashboard-valid-mobile.png`, `strict-auth-missing-initdata-mobile.png`,
  `strict-auth-forbidden-user-mobile.png` (viewport 390×844, без реальных данных и
  токенов).
- Новых npm-зависимостей нет; используется встроенный `node:crypto`.

## Ссылки в коде

- `frontend/playwright.config.ts::projects` — project-specific `webServer`,
  изоляция порта/БД и env для `dev` и `strict-auth`.
- `frontend/e2e/initData.ts::buildInitData` — синтетическая подпись `initData` по
  алгоритму Telegram WebApp.
- `frontend/e2e/strict-auth.spec.ts` — 200/401/403, баннер ошибки и security
  headers/CSP.
- `frontend/e2e/fixtures.ts::test` — reset-фикстура 003 с `X-E2E-Token`.

## Связанные ADR

- `docs/adr/0008-003-frontend-e2e-isolated-e2e-env-and-reset-fixture.md` —
  изолированные env-параметры E2E, свежая БД и reset-фикстура.
- `docs/adr/0007-003-backend-core-test-reset-endpoint.md` — test-only reset endpoint
  и токен `X-E2E-Token`.
