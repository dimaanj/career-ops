# 0002 — In-process token bucket rate limiting и SSE-лимит

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `002-core`
- **Спека:** `ongoing/P0-002-db-observability/spec.md`

## Контекст

Нужно ограничивать частоту запросов по пользователю/IP и возвращать `429` с
`Retry-After` и `X-RateLimit-*` (FR-205, FR-206, SC-202), не нагружая БД и внешние
адаптеры при отказе. Подтверждено, что MVP работает в одном процессе uvicorn без
`--workers > 1`, поэтому общий Redis-стор не вводится. Отдельно нужны лимиты на
решения, правку артефактов, настройки, неудачные 401/403 и одновременные SSE-подключения;
`/healthz` и `/readyz` — пробы и не должны ограничиваться (FR-207). Тесты должны
иметь инъекцию часов и сброс состояния между приложениями.

## Решение

- `RateLimiter` в `backend/app/rate_limit.py` хранит in-process token buckets и
  счётчики SSE-подключений под `threading.Lock`; часы инъектируются через
  `clock` (по умолчанию `time.time`). Состояние создаётся на экземпляр FastAPI
  (`app.state.rate_limiter`) и очищается `reset()`; новые тестовые приложения
  получают чистые лимиты.
- Ключ — `policy:user:<telegram_id>` для аутентифицированного пользователя
  (валидный `initData` и allowlist, либо dev-пользователь в `DEV_MODE`) иначе
  `policy:ip:<client_ip>`. Политики: `decisions` (`POST .../decision`),
  `artifact_edit` (`POST .../artifacts/{id}/edit`), `settings` (`/api/v1/settings`),
  `auth_fail` (401/403 per IP), `sse` (`GET /api/v1/events/stream`) и `default`
  для остальных `/api/v1/*`. Значения читаются из `RATE_LIMIT_*` env с дефолтами
  `120/30/60/10/20/5`.
- `RateLimitMiddleware` (чистый ASGI) проверяет лимит до входа в роут, поэтому
  отклонённое решение не создаёт action и не меняет approval. При превышении
  возвращается `429` с JSON `{"detail": ...}`, `Retry-After` (ceil до секунд) и
  заголовками `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`
  (epoch-секунды); те же limit-заголовки добавляются на разрешённые ответы.
- SSE-лимит считает одновременные подключения и освобождает слот в `finally` после
  завершения/отключения потока. Пути вне `/api/v1/*` (`/healthz`, `/readyz`, статика)
  middleware не трогает.
- Auth-неудачи считаются в `_authentication_failure` перед `401/403` и при
  исчерпании возвращают `429` с теми же заголовками; это не ослабляет проверку
  `initData`/allowlist.

## Альтернативы

- **Redis или общий стор с первого дня:** отклонено для MVP с одним процессом;
  добавится при переходе на несколько воркеров/реплик.
- **Fixed-window счётчик:** отклонено в пользу token bucket с плавным
  восстановлением и простой проверкой через инъекцию часов; `Retry-After`
  считается по времени до следующего токена.
- **Лимиты только в зависимостях роутов:** отклонено; middleware даёт единые
  заголовки, ранний отказ до мутаций и корректный жизненный цикл SSE-соединения.

## Последствия

- Лимиты действуют только внутри одного процесса uvicorn и сбрасываются при
  рестарте; `--workers > 1` не поддерживается без общего стора (задокументировано
  в `backend/README.md`).
- `X-RateLimit-Reset` — epoch-секунды от инъектируемых часов, а `Retry-After` —
  целые секунды вверх.
- Отклонённые запросы не доходят до БД/адаптеров; health/ready-пробы всегда
  доступны для оркестратора.
- Позже при масштабировании потребуется заменить реализацию `RateLimiter` на
  общий стор без изменения контракта HTTP-заголовков.

## Ссылки в коде

- `backend/app/rate_limit.py::RateLimiter` — token bucket, SSE-счётчик и
  инъектируемые часы.
- `backend/app/rate_limit.py::RateLimitResult` — формирование `X-RateLimit-*` и
  `Retry-After`.
- `backend/app/rate_limit.py::classify_policy` — сопоставление method/path политикам.
- `backend/app/rate_limit.py::resolve_identity` — ключ по Telegram user id или IP.
- `backend/app/rate_limit.py::RateLimitMiddleware` — проверка до роута, `429` и
  заголовки на ответах, освобождение SSE-слота.
- `backend/app/rate_limit.py::enforce_auth_failure_limit` — лимит неудачных 401/403
  per IP.
- `backend/app/config.py::Settings.rate_limit_default` — дефолты `RATE_LIMIT_*`.
- `backend/app/deps.py::_authentication_failure` — вызов auth-лимита на ошибках
  авторизации.
- `backend/app/routers/approvals.py::decide_approval` — эндпоинт политики
  `decisions`.
- `backend/app/routers/approvals.py::edit_artifact` — эндпоинт политики
  `artifact_edit`.
- `backend/app/routers/settings.py::get_settings` и
  `backend/app/routers/settings.py::update_settings` — эндпоинты политики
  `settings`.
- `backend/app/routers/events.py::stream_events` — эндпоинт SSE-политики.

## Связанные ADR

- `docs/adr/0004-002-core-alert-dedupe-delivery.md` — алерт при всплеске
  auth-ошибок.
- `docs/adr/0003-002-core-structured-logging.md` — `X-Request-ID` и access-лог для
  `429`/ошибок.
