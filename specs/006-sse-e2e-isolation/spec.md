# Feature Specification: 006 — SSE-тесты и изоляция E2E

**Feature Branch**: `006-sse-e2e-isolation`
**Created**: 2026-12-24
**Status**: Draft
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

- **FR-601**: SSE MUST поддерживать заголовок `Last-Event-ID` и досылать пропущенные события с `id > last`.
- **FR-602**: SSE MUST поддерживать конфигурируемые `SSE_POLL_SECONDS` и `SSE_HEARTBEAT_SECONDS`.
- **FR-603**: SSE MUST отправлять heartbeat-комментарий при отсутствии событий.
- **FR-604**: SSE MUST корректно завершать генератор при отключении клиента.
- **FR-605**: SSE MUST соблюдать rate limiting/лимит соединений (из 004).
- **FR-606**: Backend tests MUST покрывать 401, доставку события, `Last-Event-ID`, heartbeat и отключение.
- **FR-607**: System MUST предоставлять test-only `POST /api/v1/test/reset` только при `E2E_TEST_MODE=true` и `APP_ENV != production`.
- **FR-608**: Reset endpoint MUST требовать `X-E2E-Token`, совпадающий с `E2E_RESET_TOKEN`, и возвращать 404 при выключенном режиме.
- **FR-609**: `frontend/playwright.config.ts` MUST читать `E2E_PORT` и `E2E_DB`; webServer MUST запускать backend с `E2E_TEST_MODE=true` и свежим токеном/БД.
- **FR-610**: Playwright MUST иметь fixture `resetDb`, вызываемый перед каждым тестом; тесты MUST NOT зависеть от порядка.
- **FR-611**: E2E MUST включать тест live-обновления по SSE (≤5 с) и тест polling fallback при заблокированном SSE (≤15 с).
- **FR-612**: CI MUST поддерживать шардинг E2E (matrix shard) с изолированными портом и БД на shard.

### Key Entities

- **Test Reset Token**: секрет окружения, только для E2E.
- **Event ID**: монотонный `Event.id`, основа `Last-Event-ID`.

## Success Criteria *(mandatory)*

- **SC-601**: Backend SSE-тесты проходят стабильно (без зависаний) и падают при поломке доставки/`Last-Event-ID`.
- **SC-602**: E2E-тесты проходят в любом порядке и не делят изменяемое состояние.
- **SC-603**: Reset endpoint недоступен в production (проверяется тестом).
- **SC-604**: SSE-тест в браузере подтверждает обновление UI без перезагрузки; polling-тест проходит при заблокированном SSE.

## Assumptions

- SSE остаётся каналом реального времени; WebSocket не требуется.
- Для параллельного запуска E2E используются отдельные CI-джобы/шарды, а не параллельные воркеры на одном сервере.
- Test-only reset endpoint не попадает в production-сборку маршрутов (условное подключение).
