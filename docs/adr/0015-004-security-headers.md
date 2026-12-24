# 0015 — Security headers middleware для Mini App и Telegram WebView

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `004-backend-core`
- **Спека:** `ongoing/P0-004-telegram-real-auth-tunnel/spec.md`

## Контекст

Все HTTP-ответы, включая `401`/`403`/`429`, статику и SSE, должны получать
security headers (FR-404, SC-405). При этом нельзя сломать Telegram WebView
(FR-417): CSP должен разрешать `https://telegram.org`, inline-стили и embedding
во фрейм Telegram Web, без `unsafe-eval` и без `X-Frame-Options: DENY`. Swagger
`/docs`, `/redoc`, `/openapi.json` должны оставаться рабочими, а HSTS —
появляться только за HTTPS/прокси. Прокси Cloudflare Tunnel завершает TLS на
краю и передаёт схему через `X-Forwarded-Proto`.

## Решение

- `build_security_headers(*, is_https: bool)` — чистая функция с точными
  значениями из контракта: CSP, `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`; HSTS
  `max-age=31536000; includeSubDomains` добавляется только при `is_https=True`.
  `X-Frame-Options` не выставляется, `unsafe-eval` в CSP отсутствует.
- `SecurityHeadersMiddleware` — ASGI middleware: на `http.response.start`
  заменяет/добавляет управляемые заголовки без дублей и сохраняет остальные
  заголовки (включая `X-Request-ID` и SSE-заголовки). Не буферизует тело, поэтому
  одинаково работает для JSON, HTML и SSE.
- `/docs`, `/redoc`, `/openapi.json` исключены из CSP (остальные заголовки
  остаются). `is_https` = `scope["scheme"] == "https"` или первый токен
  `X-Forwarded-Proto` (case-insensitive) равен `https`.
- Middleware регистрируется последним после `RequestIdMiddleware`, то есть
  становится самым внешним среди пользовательских middleware и покрывает
  rate-limit/auth/static/SSE ответы.

## Альтернативы

- **Заголовки в роутерах/`Response` вручную:** отклонено; легко пропустить
  `401`/`403`/`429`, статику и SSE, появляется дублирование.
- **`X-Frame-Options: DENY`:** отклонено; ломает открытие Mini App во фрейме
  Telegram Web, ограничение делает `frame-ancestors`.
- **`unsafe-eval` в CSP ради Swagger:** отклонено; docs исключены из CSP, а
  ослабление CSP запрещено FR-417/SC-405.
- **HSTS всегда:** отклонено; на plain HTTP в development заголовок не нужен.
- **Доверять только `scope["scheme"]`:** отклонено; за TLS-прокси/туннелем
  приложение видит `http`; нужен `X-Forwarded-Proto` (см. docs-lookup ниже).

## Последствия

- Заголовки присутствуют на `200`, `401`, `403`, `429`, `404`, статике и SSE;
  `X-Request-ID` сохраняется.
- Проверено по docs-lookup (2026-12-24): установленные Starlette 1.11.2 /
  FastAPI 0.168.4 — `add_middleware` вставляет middleware в начало
  `user_middleware`, а `build_middleware_stack` оборачивает их в обратном порядке,
  поэтому добавленный последним слой становится внешним среди user-middleware;
  заголовки меняются в `http.response.start` до `send`. Официальная документация
  Cloudflare: `X-Forwarded-Proto` выставляется в протокол посетителя (`http`/
  `https`) и перезаписывает клиентское значение; `CF-Visitor` —
  JSON `{"scheme":"https"}`. Реализовано по контракту через
  `X-Forwarded-Proto`; поддержка `CF-Visitor` как дополнительного источника
  остаётся возможным отдельным TDD-фиксом, если реальный туннель отдаст `http` в
  `X-Forwarded-Proto`.
- Starlette `ServerErrorMiddleware` находится снаружи пользовательских
  middleware; необработанный `500` может не получить заголовки. Штатные ответы
  приложения (включая ошибки auth/rate-limit/404) формируются внутри и покрыты.
- Новых зависимостей нет; CORS и rate-limit заголовки не перезаписываются.

## Ссылки в коде

- `backend/app/security_headers.py::BASE_SECURITY_HEADERS` — базовый набор
  заголовков.
- `backend/app/security_headers.py::build_security_headers` — чистая функция
  заголовков с HSTS по HTTPS.
- `backend/app/security_headers.py::SecurityHeadersMiddleware` — ASGI middleware
  и исключение CSP для docs.
- `backend/app/main.py::create_app` — регистрация middleware последним/внешним.

## Связанные ADR

- `docs/adr/0003-002-core-structured-logging.md` — `RequestIdMiddleware` и
  сохранение `X-Request-ID`.
- `docs/adr/0002-002-core-in-memory-rate-limit.md` — `429`-ответы покрываются
  внешним middleware.
