# 0007 — Test-only reset endpoint и 404 при выключенном режиме

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `003-backend-core`
- **Спека:** `ongoing/P0-003-sse-e2e-isolation/spec.md`

## Контекст

E2E-тесты должны начинаться с чистого состояния БД и не зависеть от порядка
(FR-307, FR-310). Для этого нужен test-only `POST /api/v1/test/reset`, но его нельзя
оставлять доступным в production (FR-307, FR-308, SC-303). Текущее приложение
монтирует `StaticFiles` на `/`, из-за чего POST на отсутствующий API-маршрут
возвращает `405 Method Not Allowed` вместо требуемого `404`. Токен reset не должен
попадать в логи, сравниваться небезопасно или авторизовать при пустом значении.
При этом `/api/v1`-маршруты должны сохранять штатное поведение Starlette: `405` с
заголовком `Allow` для неверного метода и `307` для trailing-slash редиректов.

## Решение

- `POST /api/v1/test/reset` подключается в `create_app` только при
  `E2E_TEST_MODE=true` и `APP_ENV != "production"`; сам роутер дополнительно
  проверяет это условие и возвращает `404`, если режим выключен.
- Статический mount на `/` обёрнут в `_FrontendStaticMount`: его `matches()`
  вычисляет путь через `starlette.routing.get_route_path()` и возвращает `Match.NONE`
  для путей `/api/v1` и `/api/v1/*`, поэтому статика не перехватывает API namespace.
  Существующие API-маршруты получают обычные `405`
  с `Allow` и `307` trailing-slash редиректы; неизвестные `/api/v1/*` пути,
  включая выключенный/запрещённый reset, доходят до штатного not-found и дают
  JSON `404` (`{"detail": "Not Found"}`) для любого метода. Широкий
  catch-all-маршрут в API не регистрируется, статический mount не ослабляется и
  не удаляется.
- Токен передаётся в заголовке `X-E2E-Token` и сравнивается с `E2E_RESET_TOKEN`
  через `hmac.compare_digest` по UTF-8 байтам. Пустой настроенный токен или
  отсутствующий/пустой/неверный заголовок дают `403`; токен нигде не логируется.
- Логика сброса вынесена в модуль `backend/app/test_reset.py` без FastAPI-типов
  (`reset_endpoint_enabled`, `is_valid_reset_token`, `_RESET_DELETE_ORDER`,
  `_reset_sqlite_sequence`, `reset_database_state`); роутер остаётся тонким
  HTTP-адаптером, повторно проверяет режим/токен и вызывает сервис. Сброс
  выполняется в одной сессии: удаляются таблицы в
  FK-безопасном порядке (`actions`, `approvals`, `artifacts`, `contacts`, `events`,
  `vacancies`, `runs`, `sources`, `channels`, `settings`, `alerts`), при наличии
  `sqlite_sequence` очищается, вызывается `seed_demo(db)`, который коммитит удаление
  и демо-данные одной транзакцией (отдельный `commit` в `reset_database_state` не
  требуется); затем `RateLimiter.reset()` очищает buckets и SSE-счётчики.
- Ответ — `200 {"status": "reset"}` с явной схемой `ResetResponse`
  (`status: Literal["reset"]`) и `response_model=ResetResponse`.

## Альтернативы

- **Всегда регистрировать роут и возвращать 404 внутри обработчика:** отклонено,
  потому что тестовый маршрут появлялся бы в production-приложении и OpenAPI.
- **Широкий fallback-маршрут `/api/v1/{rest:path}`:** отклонено; он перехватывает
  запросы раньше штатной обработки Starlette и ломает `405`/`307` у существующих
  API-маршрутов. Исключение API namespace из `Mount.matches()` сохраняет
  маршрутизацию и даёт `404` для неизвестных путей.
- **Убрать статический mount или отдать статику через API-порт:** отклонено; фронтенд
  должен обслуживаться на `/`, а узкое исключение проще и безопаснее.
- **Оставить `405` от `StaticFiles`:** отклонено; контракт требует `404` для
  выключенного/запрещённого reset.
- **Удалять строки сырыми SQL-запросами:** отклонено в пользу SQLAlchemy `delete()`
  с явным порядком таблиц; меньше риска рассинхрона со схемой.
- **Сравнивать токен обычным `==` или принимать пустой настроенный токен:**
  отклонено из-за timing-атак и риска открыть сброс без секрета.

## Последствия

- Reset доступен только в тестовом/E2E-окружении и требует настроенный токен.
- `seed_demo` пересоздаёт демо-данные с ID с 1, если таблицы пусты и
  `sqlite_sequence` сброшена; в текущей схеме `AUTOINCREMENT` нет, поэтому ID
  повторяются и без `sqlite_sequence`.
- После reset очищаются in-memory лимиты и счётчики SSE-соединений, но открытые
  ранее SSE-потоки продолжают работать до собственного завершения.
- Если `seed_demo` падает до своего `commit`, незавершённая транзакция откатывается
  при закрытии сессии, поэтому удаления не фиксируются и БД остаётся согласованной.
- Документирование endpoint в `specs/001-telegram-mini-app/contracts/api.md`
  относится к задаче `003-docs`.

## Ссылки в коде

- `backend/app/config.py::Settings` — поля `app_env`, `e2e_test_mode`,
  `e2e_reset_token`.
- `backend/app/schemas.py::ResetResponse` — контракт ответа reset.
- `backend/app/test_reset.py::reset_endpoint_enabled` — условие включения.
- `backend/app/test_reset.py::is_valid_reset_token` — timing-safe проверка
  токена и запрет пустого секрета.
- `backend/app/test_reset.py::_RESET_DELETE_ORDER` — FK-безопасный порядок
  очистки таблиц.
- `backend/app/test_reset.py::_reset_sqlite_sequence` — очистка `sqlite_sequence`
  в SQLite при наличии таблицы.
- `backend/app/test_reset.py::reset_database_state` — очистка, сброс
  `sqlite_sequence`, `seed_demo` (коммитит транзакцию) и сброс rate limiter.
- `backend/app/routers/test_support.py::reset_test_state` — тонкий HTTP-адаптер
  `POST /api/v1/test/reset`.
- `backend/app/main.py::FRONTEND_DIST_DIR` — путь к собранному фронтенду.
- `backend/app/main.py::_FrontendStaticMount` — статический mount с исключением
  `/api/v1` из своего пространства маршрутов через `get_route_path()`.
- `backend/app/main.py::create_app` — условное подключение роутера и установка
  статического mount.

## Связанные ADR

- `docs/adr/0002-002-core-in-memory-rate-limit.md` — `RateLimiter.reset()` и
  SSE-счётчики.
- `docs/adr/0001-002-core-alembic-schema-migrations.md` — схема таблиц, которая
  очищается reset-ом.
- `docs/adr/0006-003-backend-core-sse-last-event-id-heartbeat.md` — SSE-поток после
  сброса данных.
