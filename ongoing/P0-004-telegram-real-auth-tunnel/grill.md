# Grilling: 004 — Настоящий Telegram-бот, HTTPS-туннель и auth-тесты

**Дата:** 2026-12-24
**Статус:** решения подтверждены на **Approve plan**; реализация P0-004 выполнена;
T418 manual device smoke остаётся pending за пользователем.

## Итог раундов (решения и рекомендации)

### 1. Границы и strict auth

**Q1.1 — Что уже есть и что добавляем?**
✅ **Решение:** существующая HMAC-проверка `initData` и `DEV_MODE` сохраняются без
ослабления. Добавляем: строгий режим (staging/production используют `DEV_MODE=false`),
security headers, отдельный процесс бота, скрипт HTTPS-туннеля, документацию/smoke и
строгий E2E-набор. Локальные dev-тесты и текущий E2E по-прежнему используют
`DEV_MODE=true`; новый строгий E2E-проект запускается с `DEV_MODE=false`.

**Q2.2/Q2.3 — `initData` TTL, будущая дата и серверные сессии.**
✅ **Рекомендуемое решение (⚠️ подтвердить TTL):** `INIT_DATA_TTL_SECONDS=3600` (дефолт из
конфига остаётся, можно изменить env без кода). Проверять `auth_date`: старше TTL → 401,
из будущего более чем на 60 секунд → 401. Серверных сессий/cookie на MVP нет: каждый
`/api/v1` запрос проверяет подпись; CSRF не требуется для API с заголовком
`X-Telegram-Init-Data`; окно повтора ограничено TTL.
✅ **Уточнение безопасности (edge cases):** ужесточить `validate_init_data`:
`user` должен быть JSON-объектом (не массив/строка), `user.id` — положительное целое, не
`bool`; иначе 401, а не 500/403-обход. Дополнительные подписанные поля (`signature`,
`chat_type` и т.п.) включаются в data-check-string как есть.

**Q4.2 — `DEV_MODE` в production.**
✅ **Решение:** `validate_runtime_settings(settings)` вызывается на старте API
(`create_app`) и процесса бота. При `APP_ENV=production` и `DEV_MODE=true` — отказ старта
(`RuntimeError`). Неизвестное значение `APP_ENV` (не из
`development|staging|production`) — тоже отказ старта, чтобы опечатка `prod` не обходила
защиту.

### 2. Security headers

**Q2.4 — Заголовки безопасности.**
✅ **Рекомендуемое решение:** ASGI-middleware `SecurityHeadersMiddleware` (самый внешний
слой, чтобы заголовки попадали и в 401/403/429) добавляет:

- `Content-Security-Policy: default-src 'self'; script-src 'self' https://telegram.org; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'self' https://web.telegram.org https://*.telegram.org; base-uri 'self'; form-action 'self'; object-src 'none'`
- `X-Content-Type-Options: nosniff`
- `Referrer-Policy: no-referrer`
- `X-Robots-Tag: noindex, nofollow`
- `Strict-Transport-Security: max-age=31536000; includeSubDomains` — только для HTTPS
  (схема запроса `https` или `X-Forwarded-Proto: https` за туннелем/прокси).

`X-Frame-Options` намеренно не выставляется (не ломать iframe Telegram Web; ограничение
делает `frame-ancestors`). Встроенный Swagger (`/docs`, `/redoc`, `/openapi.json`) —
dev-инструмент; он исключается из CSP, чтобы strict CSP не ломал документацию.
`style-src 'unsafe-inline'` нужен из-за inline-стилей Telegram WebApp/React
(`style.setProperty`). CSP не должен содержать `unsafe-eval`.

### 3. Telegram-бот

**Q3.1 — Что делает бот на MVP.**
✅ **Решение:** отдельный процесс `python -m app.bot` (не запускается из API). Команды:
`/start` и `/app` присылают кнопку `web_app` с URL `APP_BASE_URL`; `/status` присылает
краткую сводку (только счётчики/статус последнего запуска, без названий вакансий,
контактов, email/телефонов и текстов артефактов). Polling (`getUpdates`) на MVP; webhook
— вне scope. Бот не отправляет письма/сообщения внешним контактам и не вызывает
approval-действия; внешние действия по-прежнему только `EXECUTION_MODE=simulated`.
✅ **Уточнение реализации (рекомендация, не скрытое решение):** использовать уже
установленный `httpx` и напрямую Telegram Bot API через порт `TelegramBotApi`
(адаптер `HttpTelegramBotApi`, fake-адаптер в тестах). Новых зависимостей (aiogram и
т.п.) не добавляем; `aiogram` из первоначальной рекомендации Q3.1 отклонён для MVP как
лишняя зависимость/фреймворк. Если пользователь предпочитает `aiogram` — это можно
изменить на Approve plan (см. ⚠️ п. 5).

**Q3.2 — Allowlist и владелец.**
✅ **Решение:** бот отвечает только пользователям из `ALLOWED_TELEGRAM_IDS` и только в
private-чатах. Пустой allowlist = fail closed (отказ всем, без dev-запасного варианта);
сообщения в группах игнорируются, чтобы не раскрывать сводку. Остальным — короткий
отказ без данных и без кнопки. `ADMIN_CHAT_ID` используется только для уведомлений
владельцу.

**Q3.3 — Deep links на апрув.**
✅ **Решение:** на MVP нет; кнопка открывает главный экран. `startapp=approval_<id>` —
позже, вне scope.

**FR-413/414 — Уведомления о новых апрувах.**
✅ **Рекомендуемое решение (⚠️ флаг подтвердить):** `TELEGRAM_NOTIFY_APPROVALS=false` по
умолчанию. При `true` отдельный watcher в процессе бота слушает новые события
`approval.created` в БД и отправляет в `ADMIN_CHAT_ID` сообщение только с типом события и
кнопкой открытия Mini App (`APP_BASE_URL`), без ПДн/названий/текстов. Без
`ADMIN_CHAT_ID` при включённом флаге бот не стартует (fail fast). Старые события на
момент старта не рассылаются.

**FR-408/415 — Отдельный процесс и конфиг.**
✅ **Решение:** `TELEGRAM_BOT_ENABLED=false` по умолчанию. При `false` процесс
`python -m app.bot` не запускает polling, логирует `bot.disabled` и завершается с кодом 0.
API-процесс никогда не запускает бота. При `true` бот валидирует:
непустой `BOT_TOKEN`, непустой `ALLOWED_TELEGRAM_IDS`, `APP_BASE_URL` с `https://`,
`1 <= BOT_POLLING_TIMEOUT_SECONDS <= 60`, а при `TELEGRAM_NOTIFY_APPROVALS=true` —
непустой `ADMIN_CHAT_ID`; при ошибке — `bot.config_invalid` и ненулевой код выхода.
Существующий `AlertNotifier` (002) сохраняет свою семантику `TELEGRAM_BOT_ENABLED` без
изменений; включение бота включает и существующую доставку алертов владельцу.

### 4. HTTPS-туннель и локальный стенд

**Q1.2 — Туннель для локального стенда.**
✅ **Решение (⚠️ подтвердить выбор):** Cloudflare Quick Tunnel:
`cloudflared tunnel --url http://127.0.0.1:8000`; скрипт `scripts/dev-tunnel.sh`
проверяет наличие `cloudflared`, поднимает туннель, ждёт URL, проверяет `/healthz` через
HTTPS, печатает URL и подсказку для BotFather. Production-домен/Caddy — P1-006.
Токены и URL не коммитятся; URL/токен — в локальном `.env`.

⚠️ **Найдено через docs-lookup (важно):** официальная документация Cloudflare Quick
Tunnels указывает, что они **не поддерживают Server-Sent Events (SSE)**, дают случайный
`trycloudflare.com` URL без гарантии uptime и ограничение 200 in-flight запросов. Наш UI
имеет polling fallback из P0-003 (≤15 с), поэтому функциональность сохраняется, но в
smoke/документации это надо явно проверить и отметить: при работе через Quick Tunnel
ожидаем обновления по polling, а не по SSE; для SSE-стенда нужен named tunnel/домен
(P1-006) или альтернатива.

**Q1.3/Q2.1 — Тестовый бот и строгий E2E.**
✅ **Решение:** staging- и production-боты имеют разные токены и разные
`ALLOWED_TELEGRAM_IDS`; в репозитории/CI только фиктивный токен `e2e-bot-token`. Строгий
E2E-сервер: `DEV_MODE=false`, `BOT_TOKEN=e2e-bot-token`, `ALLOWED_TELEGRAM_IDS=42`,
`APP_ENV=staging`, `E2E_TEST_MODE=true`, `E2E_RESET_TOKEN=e2e-reset-token`,
`SEED_DEMO=true`, `EXECUTION_MODE=simulated`, отдельные `E2E_STRICT_PORT` (default 8002) и
`E2E_STRICT_DB` (default `./data/e2e-strict.db`). Node-хелпер `frontend/e2e/initData.ts`
генерирует валидный подписанный `initData` (HMAC-SHA256 по алгоритму Telegram, только
синтетические значения). В браузере: `page.addInitScript` задаёт
`window.Telegram.WebApp.initData`, а запрос `telegram-web-app.js` подменяется пустой
заглушкой через `page.route`, чтобы внешний скрипт не перезаписал тестовый `initData`.
Проверяем 200 (валидная подпись, свой ID), 401 (нет/испорчена подпись), 403 (чужой ID),
баннер ошибки UI без падения и наличие security headers/CSP.

### 5. Проверка на реальных устройствах и документация

**Q4.1 — Smoke.**
✅ **Решение:** `docs/TELEGRAM_SETUP.md` — BotFather, `.env` (без секретов в git), запуск
туннеля, запуск API/бота, smoke и ручной чек-лист iOS/Android/Desktop (открытие из
кнопки меню, HTTPS health, `telegram-web-app.js`, светлая/тёмная тема, отказ чужому
аккаунту, approve в симулированном режиме). `scripts/telegram_smoke.sh` — автоматические
проверки health/title/`telegram-web-app.js`/security headers и 401 без `initData` в
строгом режиме. Ручной прогон на устройствах выполняет пользователь после создания
реального бота/токена (в CI не выполняется).

## Docs-lookup: что проверено и что проверить в реализацию

Проверено по официальной документации (2026-12-24):

- Telegram Mini Apps / Bot API:
  - `initData` validation: `secret_key = HMAC_SHA256(key="WebAppData", msg=bot_token)`,
    data-check-string из отсортированных `key=value` без `hash`; существующий
    `backend/app/auth.py` соответствует алгоритму
    (<https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app>,
    <https://docs.telegram-mini-apps.com/platform/init-data>).
  - `sendMessage` (`chat_id`, `text`, `reply_markup`), `getUpdates` (`offset`, `timeout`,
    `allowed_updates`; long polling; метод не работает при установленном webhook).
  - `InlineKeyboardButton.web_app` / `KeyboardButton.web_app` + `WebAppInfo.url`
    (HTTPS URL; `web_app` в кнопках доступен только в private-чатах)
    (<https://core.telegram.org/bots/api#sendmessage>,
    <https://core.telegram.org/bots/api#getupdates>,
    <https://core.telegram.org/bots/api#inlinekeyboardbutton>,
    <https://core.telegram.org/bots/api#keyboardbutton>).
- Cloudflare Quick Tunnels: `cloudflared tunnel --url http://localhost:8080`, случайный
  `trycloudflare.com` URL, нет аккаунта/домена, нет гарантии uptime, лимит 200 in-flight,
  **SSE не поддерживается**
  (<https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/>).
- Playwright 1.66: project-specific `webServer` позволяет запускать strict-сервер только
  при выборе его проекта; общий top-level `webServer` стартует всегда
  (<https://playwright.dev/docs/api/class-testconfig>,
  <https://github.com/microsoft/playwright/releases/tag/v1.66.0>).

Остаётся проверить в handoff/implementation (docs-lookup, без выдумывания API):

1. `httpx` 0.29 (uv.lock, spec `>=0.27,<1.0`): `AsyncClient`, `MockTransport`, таймауты —
   по установленному пакету/официальной документации перед кодом адаптера.
2. Playwright 1.66 в установленном `frontend/package-lock.json`: точный синтаксис
   project-specific `webServer` и `projects.testMatch/testIgnore`; поведение
   `--shard` с двумя проектами.
3. Заголовки origin от Cloudflare Tunnel (`X-Forwarded-Proto`/`CF-Visitor`): проверить на
   реальном туннеле/в docs, чтобы HSTS включался за HTTPS-прокси; при расхождении —
   отдельный TDD-фикс middleware.
4. `cloudflared` install hint/вывод URL: проверить формат URL и куда печатается (stdout/
   stderr), не использовать непроверенные флаги.
5. FastAPI/Starlette (версии из `backend/uv.lock`): порядок middleware и замена
   response-заголовков в ASGI middleware.

## ⚠️ Открытые вопросы (нужно подтвердить на Approve plan)

1. **Имя бота, username и публичный URL/домен.** Рекомендуемый дефолт: создать тестового
   бота в `@BotFather`, использовать локальный Quick Tunnel URL как `APP_BASE_URL`,
   `BOT_TOKEN`/`BOT_NAME`/`APP_BASE_URL` хранить только в локальном `backend/.env` (не в
   git/CI). Production-домен и Caddy — P1-006. Без реального токена автоматические тесты
   и разработка проходят, ручной smoke (SC-402) остаётся pending до действий пользователя.
2. **`TELEGRAM_NOTIFY_APPROVALS`.** Рекомендуемый дефолт: `false`. Если `true` — бот
   отправляет PII-free уведомления о новых `approval.created` в `ADMIN_CHAT_ID` (флаг и
   `ADMIN_CHAT_ID` обязательны). Подтвердить, включать ли push-уведомления.
3. **Туннель.** Рекомендуемый дефолт: `cloudflared` Quick Tunnel для локального стенда
   (учесть: нет SSE → polling fallback; URL меняется; нет uptime-гарантии). Альтернативы:
   `ngrok` или собственный VPS+Caddy (последний — P1-006). Подтвердить.
4. **TTL `initData`.** Рекомендуемый дефолт: `3600` секунд, допуск будущей даты 60 секунд;
   можно уменьшить через `INIT_DATA_TTL_SECONDS` без изменения кода. Подтвердить.
5. **Реализация бота без новой зависимости.** Рекомендуемый дефолт: прямой Telegram Bot API
   через существующий `httpx` за портом `TelegramBotApi` (fake-адаптер в тестах), без
   `aiogram`. Подтвердить или запросить `aiogram`.

## Явные non-goals (вне scope P0-004)

- Production-деплой, домен, Caddy, Docker, бэкапы и HTTPS-конфиг сервера — P1-006.
- Webhook-endpoint для бота и production-режим webhook; на MVP только polling.
- Серверные сессии/cookie/OAuth; third-party Ed25519-валидация `initData` (только HMAC с
  `BOT_TOKEN`).
- Интеграции hh.kz/Telethon/Hunter/Gmail/формы и любые внешние отправки (P1-005); бот не
  отправляет письма и не выполняет approval-действия; `EXECUTION_MODE=simulated`.
- Deep links `startapp=approval_<id>` и навигация из бота на конкретный апрув.
- Изменение API-схем/эндпоинтов, `frontend/src/types.ts`, миграции БД, редизайн фронтенда,
  перенос компонентов в `features/`, обновление `README.md`/`scripts/check.sh`/CI workflow
  (если не потребуется отдельным решением).
- Реальные токены/сессии/ПДн в репозитории, тестах, документации или фикстурах; live-smoke
  в CI.
