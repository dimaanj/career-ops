# 0003 — Структурированные access-логи с X-Request-ID и privacy whitelist

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `002-core`
- **Спека:** `ongoing/P0-002-db-observability/spec.md`

## Контекст

Нужны трассировка запросов и JSON-логи с `request_id`, методом, путём, статусом,
длительностью и Telegram `user_id` без секретов и ПДн (FR-208, FR-209, FR-210,
SC-203). Входящий `X-Request-ID` должен приниматься и возвращаться в ответе, а
небезопасные/слишком длинные значения — заменяться. Логи не должны падать на
несериализуемых объектах; при этом нельзя логировать `X-Telegram-Init-Data`, токены,
тела запросов, email и тексты сообщений.

## Решение

- `RequestIdMiddleware` (чистый ASGI) принимает `X-Request-ID` только если после
  `strip()` он соответствует `^[A-Za-z0-9._:\-]{1,128}$`, иначе генерирует UUID4.
  Значение хранится в contextvar `request_id_var`, всегда добавляется/заменяется в
  заголовке ответа и сбрасывается после запроса.
- `configure_logging` идемпотентно настраивает root-handler (помечается
  `_jobsearch_app_handler`), применяет `LOG_LEVEL` и `LOG_FORMAT=json|text`
  (по умолчанию `json`), и приглушает INFO-шум `httpx`/`httpcore`/
  `alembic.runtime.migration` до `WARNING`.
- `JsonFormatter` собирает фиксированный whitelist полей: `timestamp`, `level`,
  `logger`, `event`, `request_id`, `method`, `path`, `status`, `duration_ms`,
  `user_id` (только `int` или `null`) и `error_type` при наличии. Дополнительно
  допускаются только безопасные поля алертов `alert_type`, `severity`,
  `dedupe_key`, `delivery_channel`, `reason`. Произвольные `extra` и аргументы
  логирования не выводятся; `json.dumps(default=str)` и fallback-объект защищают от
  несериализуемых значений.
- `AccessLogMiddleware` измеряет длительность через `perf_counter`, берёт статус из
  ответа, `user_id` — из `request.state.user_id` (выставляется только после
  успешной аутентификации), а `error_type` — класс исключения или `http_<status>`.
  Пишется одна строка `app.access` с `event="request"`; query-string, заголовки,
  тело, `initData`, токены, email и тексты сообщений не логируются.
- `TextFormatter` даёт компактный человекочитаемый вывод с теми же безопасными
  полями для локальной разработки.

## Альтернативы

- **Логировать `record.__dict__`/все `extra`:** отклонено из-за риска утечки
  секретов и ПДн; используется явный whitelist.
- **Подключить structlog или внешний APM:** отклонено для MVP; стандартного
  `logging` с форматтером достаточно, без новых зависимостей.
- **Полагаться на access-логи uvicorn:** отклонено; они не дают `request_id`,
  `user_id`, `duration_ms` в нужном формате и не контролируют приватность.

## Последствия

- Новые поля логов требуют явного добавления в whitelist (и пересмотра ADR при
  изменении политики приватности).
- Формат access-лога стабилен и пригоден для парсинга; секреты и тело запроса
  восстановить из логов нельзя.
- Форматтер устойчив к несериализуемым значениям и ошибкам форматирования.
- Все приложения в процессе используют один root-handler с последними
  `LOG_FORMAT`/`LOG_LEVEL` настройками (тесты создают приложения последовательно).

## Ссылки в коде

- `backend/app/observability.py::request_id_var` — contextvar текущего request id.
- `backend/app/observability.py::normalize_request_id` — проверка/генерация
  безопасного `X-Request-ID`.
- `backend/app/observability.py::JsonFormatter` — JSON whitelist, fallback и
  сериализация.
- `backend/app/observability.py::TextFormatter` — человекочитаемый формат.
- `backend/app/observability.py::configure_logging` — `LOG_FORMAT`, `LOG_LEVEL`,
  единый handler.
- `backend/app/observability.py::RequestIdMiddleware` — приём/генерация и возврат
  `X-Request-ID`.
- `backend/app/observability.py::AccessLogMiddleware` — access-лог без секретов и
  телес запросов.
- `backend/app/config.py::Settings.log_format` — env-настройки логирования.
- `backend/app/main.py::create_app` — подключение middleware в правильном порядке.
- `backend/app/deps.py::get_current_user` — простановка `request.state.user_id`
  только после успешной аутентификации.

## Связанные ADR

- `docs/adr/0002-002-core-in-memory-rate-limit.md` — заголовки `429` и порядок
  middleware.
