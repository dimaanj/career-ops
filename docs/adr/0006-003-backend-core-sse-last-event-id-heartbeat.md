# 0006 — SSE Last-Event-ID replay, heartbeat и конфигурируемые интервалы

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `003-backend-core`
- **Спека:** `ongoing/P0-003-sse-e2e-isolation/spec.md`

## Контекст

Клиент Mini App переподключается к `GET /api/v1/events/stream` после обрыва и должен
догонять пропущенные события (FR-301), а heartbeat должен приходить по времени, а не
по числу тиков (FR-302, FR-303). Текущая реализация всегда стартует с текущего
максимума `Event.id`, игнорирует `Last-Event-ID`, использует жёсткие `sleep(1)` и
heartbeat каждые 15 итераций. Нужны предсказуемые граничные случаи для нечислового,
отрицательного и «будущего» ID, а также чистый выход при отключении клиента или
`asyncio.CancelledError` (FR-304) без потери слота SSE-лимита (FR-305).

## Решение

- В `Settings` добавлены `app_env="development"`, `sse_poll_seconds=1.0`,
  `sse_heartbeat_seconds=15.0`, а также `e2e_test_mode=False` и `e2e_reset_token=""`
  для test-only reset (см. `0007`). Все значения читаются из env с дефолтами и
  описаны в `backend/.env.example`; `sse_poll_seconds` и `sse_heartbeat_seconds`
  валидируются через Pydantic `Field(gt=0)`, поэтому ноль и отрицательные значения
  отклоняются при создании `Settings` и не могут создать tight loop в генераторе.
- `parse_last_event_id(raw)` принимает только неотрицательное ASCII-число длиной
  не более 19 цифр; предел безопасно отбрасывает чрезмерно длинные значения (в том
  числе >4300 цифр) без дорогого `int()` и без передачи их в БД, а не является
  точной границей SQLite `INTEGER`. Пустое, нечисловое, отрицательное, дробное или
  превышающее лимит длины значение игнорируется (`None`), чтобы не падать на `int()`
  и не обрывать SSE-поток.
  `resolve_start_event_id(header_value, query_value, current_max)` выбирает заголовок
  `Last-Event-ID` приоритетно перед query `last_event_id`, а затем клампит запрошенный
  ID к `current_max` до использования в SQL-запросе; без валидного ID старт идёт с
  `current_max`.
- `stream.connected` содержит `{"last_event_id": <стартовый id>}`; далее генератор
  выбирает только `Event.id > last_id` (лимит 50 за опрос) и отдаёт SSE-кадры
  `id`/`event`/`data`.
- Heartbeat `: heartbeat\n\n` отправляется, когда с последней активности прошло не
  меньше `SSE_HEARTBEAT_SECONDS`; опрос идёт с интервалом `SSE_POLL_SECONDS`.
- Генератор завершается при `request.is_disconnected()` и при
  `asyncio.CancelledError`; `RateLimitMiddleware` освобождает слот SSE-соединения в
  `finally` после возврата ASGI-приложения.

## Альтернативы

- **Heartbeat по числу тиков (`ticks % 15`):** отклонено, потому что интервал зависит
  от poll-задержки и не соответствует `SSE_HEARTBEAT_SECONDS`.
- **Отвечать `422`/`400` на нечисловой `Last-Event-ID`:** отклонено; клиент после
  реконнекта не должен ломать поток из-за испорченного заголовка, старт с текущего
  максимума безопаснее.
- **Отдавать все события с `id > last_id` без клампа:** отклонено; «будущий» ID
  приводил бы к пропуску новых событий или неверному состоянию `stream.connected`.
- **Хранить курсор/сессии на сервере:** отклонено; `Last-Event-ID` уже несёт курсор
  клиента, а БД событий остаётся источником истины.

## Последствия

- `Last-Event-ID` работает только для монотонных целочисленных `Event.id`; при
  удалении/сбросе событий курсор клиента может быть больше нового максимума и будет
  клампиться к нему.
- Опрос БД выполняется раз в `SSE_POLL_SECONDS` на активное соединение; для локального
  MVP это приемлемо, при росте числа клиентов потребуется push/очередь.
- Слот SSE-лимита освобождается после завершения генератора; middleware продолжает
  возвращать `X-RateLimit-*` и `429`.
- Клиентский реконнект с заголовком `Last-Event-ID` реализуется в задаче
  `003-frontend-e2e`.

## Ссылки в коде

- `backend/app/config.py::Settings` — поля `sse_poll_seconds`, `sse_heartbeat_seconds`,
  `app_env`.
- `backend/app/routers/events.py::_EVENTS_PER_POLL` — лимит событий за один опрос.
- `backend/app/routers/events.py::_MAX_EVENT_ID_DIGITS` — предел длины числового
  `Last-Event-ID`.
- `backend/app/routers/events.py::parse_last_event_id` — валидация ID.
- `backend/app/routers/events.py::resolve_start_event_id` — приоритет header/query и
  кламп к максимуму.
- `backend/app/routers/events.py::stream_events` — генератор SSE, heartbeat по
  времени, завершение по disconnect/cancel.

## Связанные ADR

- `docs/adr/0002-002-core-in-memory-rate-limit.md` — SSE-лимит соединений и
  освобождение слота.
- `docs/adr/0007-003-backend-core-test-reset-endpoint.md` — test-only reset, который
  также сбрасывает лимиты.
