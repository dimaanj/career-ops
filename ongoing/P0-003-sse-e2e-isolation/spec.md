# Feature Specification: 003 — SSE-тесты и изоляция E2E

**Feature Branch**: `003-sse-e2e-isolation`
**Created**: 2026-12-24
**Status**: Approved (plan approved 2026-12-24)
**Input**: "Покрыть SSE тестами; сделать E2E-тесты изолированными и независимыми от порядка."

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Надёжные живые обновления (Priority: P1)

Клиент подключается к SSE, получает новые события, а после обрыва передаёт
`Last-Event-ID` и догоняет пропущенное. Авторизация и лимиты соблюдаются.

**Independent Test**: Async-тест подключается к `/api/v1/events/stream`, создаёт событие
через API и получает его в потоке; тест с `Last-Event-ID` получает только новые события;
без авторизации — 401.

**Acceptance Scenarios**:

1. **Given** валидный `initData`, **When** клиент открыл поток и создано событие,
   **Then** поток присылает `event: <type>`, `id`, `data` JSON в течение 2 секунд.
2. **Given** клиент был отключён и имеет `Last-Event-ID: N`, **When** он переподключился,
   **Then** сервер досылает события с `id > N` и не дублирует старые.
3. **Given** нет новых событий, **When** прошёл интервал heartbeat,
   **Then** сервер отправляет комментарий `: heartbeat`.
4. **Given** нет `initData` в строгом режиме, **When** запрос на поток,
   **Then** `401`.

### User Story 2 — Независимые E2E-тесты (Priority: P1)

Каждый E2E-тест начинается с чистого состояния БД. Тесты не зависят от порядка и могут
запускаться параллельно через CI-шарды.

**Independent Test**: Запустить один тест из середины набора — он проходит; запустить
набор в обратном порядке — проходит; reset endpoint недоступен без тестового режима.

**Acceptance Scenarios**:

1. **Given** `E2E_TEST_MODE=true` и верный `X-E2E-Token`, **When** вызван
   `POST /api/v1/test/reset`, **Then** БД содержит исходные демо-данные (3 pending апрува).
2. **Given** `E2E_TEST_MODE=false` или `APP_ENV=production`, **When** вызван reset,
   **Then** маршрут возвращает 404.
3. **Given** тест изменил статус апрува, **When** следующий тест вызвал reset,
   **Then** его стартовые данные совпадают с исходными.

### User Story 3 — E2E-проверка SSE и polling fallback (Priority: P2)

Браузерный тест открывает дашборд, меняет состояние через API и ждёт обновление UI без
перезагрузки. Отдельный тест блокирует SSE и проверяет обновление через polling.

**Independent Test**: Playwright: открыть `/`, approve через `request.post`, ожидать
`Ждут апрува: 2` за ≤5 секунд без reload; второй тест с `page.route('**/api/v1/events/stream', abort)` ожидает обновление за ≤15 секунд.

**Acceptance Scenarios**:

1. **Given** открытый дашборд и работающий SSE, **When** апрув создан через API,
   **Then** счётчик апрувов и статусы обновляются без перезагрузки страницы.
2. **Given** SSE заблокирован, **When** состояние изменилось через API,
   **Then** UI обновляется по polling в пределах 15 секунд.

### Edge Cases

- `Last-Event-ID` больше максимального id → начинать с максимума.
- `Last-Event-ID` нечисловой → игнорировать, начать с текущего максимума.
- Reset во время открытого SSE → клиент получает события/переподключается без падения.
- Reset endpoint при `APP_ENV=production` не существует даже при `E2E_TEST_MODE=true`.
- Playwright shard использует свой порт/файл БД и не конфликтует с другим shard.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-301**: SSE MUST поддерживать заголовок `Last-Event-ID` и досылать пропущенные события с `id > last`.
- **FR-302**: SSE MUST поддерживать конфигурируемые `SSE_POLL_SECONDS` и `SSE_HEARTBEAT_SECONDS`.
- **FR-303**: SSE MUST отправлять heartbeat-комментарий при отсутствии событий.
- **FR-304**: SSE MUST корректно завершать генератор при отключении клиента.
- **FR-305**: SSE MUST соблюдать rate limiting/лимит соединений (из 002).
- **FR-306**: Backend tests MUST покрывать 401, доставку события, `Last-Event-ID`, heartbeat и отключение.
- **FR-307**: System MUST предоставлять test-only `POST /api/v1/test/reset` только при `E2E_TEST_MODE=true` и `APP_ENV != production`.
- **FR-308**: Reset endpoint MUST требовать `X-E2E-Token`, совпадающий с `E2E_RESET_TOKEN`, и возвращать 404 при выключенном режиме.
- **FR-309**: `frontend/playwright.config.ts` MUST читать `E2E_PORT` и `E2E_DB`; webServer MUST запускать backend с `E2E_TEST_MODE=true` и свежим токеном/БД.
- **FR-310**: Playwright MUST иметь fixture `resetDb`, вызываемый перед каждым тестом; тесты MUST NOT зависеть от порядка.
- **FR-311**: E2E MUST включать тест live-обновления по SSE (≤5 с) и тест polling fallback при заблокированном SSE (≤15 с).
- **FR-312**: CI MUST поддерживать шардинг E2E (matrix shard) с изолированными портом и БД на shard.

### Key Entities

- **Test Reset Token**: секрет окружения, только для E2E.
- **Event ID**: монотонный `Event.id`, основа `Last-Event-ID`.

## Success Criteria *(mandatory)*

- **SC-301**: Backend SSE-тесты проходят стабильно (без зависаний) и падают при поломке доставки/`Last-Event-ID`.
- **SC-302**: E2E-тесты проходят в любом порядке и не делят изменяемое состояние.
- **SC-303**: Reset endpoint недоступен в production (проверяется тестом).
- **SC-304**: SSE-тест в браузере подтверждает обновление UI без перезагрузки; polling-тест проходит при заблокированном SSE.

## Assumptions

- SSE остаётся каналом реального времени; WebSocket не требуется.
- Для параллельного запуска E2E используются отдельные CI-джобы/шарды, а не параллельные воркеры на одном сервере.
- Test-only reset endpoint не попадает в production-сборку маршрутов (условное подключение).

## Approved decisions (2026-12-24)

- Локально E2E идут с `workers: 1` и reset перед каждым тестом; параллельность только через
  CI shards.
- Лимит SSE-соединений 5 на пользователя сохраняется; покрывается реальным lifecycle-тестом.
- `Settings`: `app_env="development"`, `sse_poll_seconds=1.0`, `sse_heartbeat_seconds=15.0`,
  `e2e_test_mode=false`, `e2e_reset_token=""`.
- Reset удаляет строки всех таблиц в FK-безопасном порядке, сбрасывает `sqlite_sequence`,
  вызывает `rate_limiter.reset()` и `seed_demo` в одной транзакции; ответ `{"status":"reset"}`;
  неверный/пустой `X-E2E-Token` → 403; роут не подключён → 404.
- `Last-Event-ID` header приоритетнее query `last_event_id`; нечисловой ID игнорируется; без ID —
  старт с текущего максимума; ID больше максимума клампится; `stream.connected` несёт
  `last_event_id`; heartbeat `: heartbeat` при простое; чистый выход при disconnect/cancel;
  `useEventStream` отправляет `Last-Event-ID` при реконнекте.
- CI: `test` и `e2e` matrix `shard: [1, 2]` с портами 8101/8102, БД `e2e-1.db`/`e2e-2.db`
  и артефактами по shard.
