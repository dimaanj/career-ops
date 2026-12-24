# Feature Specification: 004 — Настоящий Telegram-бот, HTTPS-туннель и auth-тесты

**Feature Branch**: `004-telegram-real-auth-tunnel`
**Created**: 2026-12-24
**Status**: Implemented (P0-004); T418 manual device smoke остаётся pending за пользователем
**Depends on**: `003-sse-e2e-isolation` (merged into `main`; см. plan.md)
**Input**: "Подключить реального Telegram-бота и HTTPS-туннель; сохранить DEV_MODE и
синтетические initData в тестах, добавить строгие проверки."

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Строгий вход в Mini App (Priority: P1)

Владелец открывает Mini App из Telegram по HTTPS. Frontend отправляет `initData` в
`X-Telegram-Init-Data`; backend проверяет HMAC-SHA256, `auth_date`, TTL, `user.id` и
allowlist на каждом `/api/v1` запросе. Без валидного `initData` доступ закрыт; UI
показывает понятный баннер ошибки с кнопкой повтора, а не белый экран. В
development/тестах по-прежнему поддерживается `DEV_MODE=true`, но staging/production
работают только с `DEV_MODE=false`.

**Independent Test**: Запустить backend в `DEV_MODE=false` с тестовым `BOT_TOKEN`,
открыть Playwright с валидным подписанным `initData` в `window.Telegram.WebApp.initData`
и увидеть «Обзор»; без `initData`, с испорченной подписью и с чужим ID проверить
соответственно 401/401/403 и баннер ошибки в UI.

**Acceptance Scenarios**:

1. **Given** валидный `initData` пользователя из `ALLOWED_TELEGRAM_IDS`, **When** открыт
   Mini App, **Then** API возвращает 200 и UI показывает «Обзор» и «Ждут апрува: 3».
2. **Given** пустой или испорченный `initData`, **When** UI делает запрос, **Then** API
   возвращает 401, UI показывает баннер ошибки с кнопкой «Повторить» без падения.
3. **Given** `auth_date` старше `INIT_DATA_TTL_SECONDS` или из будущего > 60 с, **When**
   запрос пришёл, **Then** API возвращает 401.
4. **Given** валидная подпись, но Telegram ID не в allowlist, **When** запрос пришёл,
   **Then** API возвращает 403 и UI показывает баннер ошибки.
5. **Given** `DEV_MODE=false` и пустой `BOT_TOKEN`, **When** запрос с `initData` пришёл,
   **Then** API возвращает 401 (без 500) и не логирует `initData`/токен.
6. **Given** `APP_ENV=production` и `DEV_MODE=true`, **When** приложение стартует,
   **Then** старт отклоняется (`RuntimeError`); при неизвестном `APP_ENV` — тоже отказ.

### User Story 2 — Бот с кнопкой Mini App и отдельный процесс (Priority: P1)

Владелец пишет боту `/start` или `/app` и получает кнопку `web_app`, открывающую Mini App
по HTTPS `APP_BASE_URL`. `/status` показывает краткую сводку только владельцу, без ПДн.
Бот работает отдельным процессом и выключен по умолчанию (`TELEGRAM_BOT_ENABLED=false`).
Сообщения в группах игнорируются; пустой allowlist закрывает бота для всех.

**Independent Test**: С fake-адаптером `TelegramBotApi` (без сети) обработать `/start`,
`/app`, `/status`; проверить кнопку `web_app` с корректным URL, отказ чужому ID, пустой
allowlist, игнор группы, отсутствие ПДн в `/status` и уведомлениях, отключённый процесс
бота и fail-fast при некорректном конфиге.

**Acceptance Scenarios**:

1. **Given** сообщение `/start` или `/app` от разрешённого ID в private-чате, **When** бот
   обработал, **Then** отправлено сообщение с кнопкой `web_app` на HTTPS `APP_BASE_URL`.
2. **Given** сообщение от ID вне allowlist, **When** бот обработал, **Then** отправлен
   короткий отказ без данных и без кнопки; при пустом allowlist отказ получают все.
3. **Given** `TELEGRAM_BOT_ENABLED=false`, **When** запущен `python -m app.bot`, **Then**
   polling не запускается, процесс завершается с кодом 0; API-процесс бота не запускает.
4. **Given** `TELEGRAM_BOT_ENABLED=true`, **When** отсутствует `BOT_TOKEN`, allowlist пуст
   или `APP_BASE_URL` не HTTPS, **Then** бот не стартует (ненулевой код выхода,
   `bot.config_invalid`, токен не логируется).
5. **Given** сообщение в группе или не-команда, **When** бот получил update, **Then**
   ответ не отправляется.
6. **Given** `TELEGRAM_NOTIFY_APPROVALS=true` и новое событие `approval.created`, **When**
   watcher обработал событие, **Then** в `ADMIN_CHAT_ID` отправлено PII-free уведомление
   только с типом события и кнопкой `web_app`; при `false` (дефолт) отправок нет.

### User Story 3 — Локальный HTTPS-стенд и smoke (Priority: P2)

Разработчик поднимает backend/frontend, запускает туннель одной командой и получает
HTTPS URL для настройки кнопки в `@BotFather`. Smoke-скрипт проверяет HTTPS health,
страницу, `telegram-web-app.js`, security headers и 401 без `initData` в строгом режиме;
документация содержит чек-лист ручной проверки на iOS/Android/Desktop.

**Independent Test**: `scripts/dev-tunnel.sh` при отсутствии `cloudflared` печатает
инструкцию и выходит с ненулевым кодом; с установленным/подменённым `cloudflared`
поднимает туннель, ждёт URL, проверяет `/healthz` и печатает URL + подсказку BotFather.
`scripts/telegram_smoke.sh` проходит против строгого сервера и падает при отсутствии
`telegram-web-app.js`/неверном статусе.

**Acceptance Scenarios**:

1. **Given** `cloudflared` доступен и backend работает, **When** запущен
   `scripts/dev-tunnel.sh`, **Then** печатается HTTPS `trycloudflare.com` URL, `/healthz`
   отвечает 200 через туннель, выводится подсказка для BotFather.
2. **Given** `cloudflared` отсутствует, **When** запущен скрипт, **Then** выводится
   понятная инструкция установки и ненулевой код выхода.
3. **Given** строгий сервер работает, **When** запущен `scripts/telegram_smoke.sh`,
   **Then** проверки health/title/`telegram-web-app.js`/security headers/401 проходят;
   при поломке одной из проверок скрипт падает с понятным сообщением.

### User Story 4 — Безопасные заголовки и совместимость с Telegram WebView (Priority: P1)

Каждый HTTP-ответ (успех, 401/403, 429, статика) получает security headers: строгий CSP,
`X-Content-Type-Options`, `Referrer-Policy`, запрет индексации; HSTS добавляется только
за HTTPS/прокси. CSP разрешает загрузку `https://telegram.org/js/telegram-web-app.js` и
embedding во фрейм Telegram Web, не ломая приложение.

**Independent Test**: Backend-тест проверяет заголовки на 200, 401 и `/healthz`, наличие
HSTS только при HTTPS/`X-Forwarded-Proto: https`, отсутствие `X-Frame-Options: DENY`;
строгий E2E проверяет CSP в ответе страницы; ручной smoke на устройствах подтверждает
работу Telegram WebView.

## Edge Cases

- `initData` без `hash` или без `user` → 401.
- `user` в `initData` — не JSON-объект (массив/строка/число) → 401, не 500.
- `user.id` — `bool`, строка, `0` или отрицательное число → 401; положительное целое вне
  allowlist → 403.
- `auth_date` в будущем > 60 секунд → 401; чуть в будущем (≤60 с) допускается.
- Дополнительные подписанные поля (`signature`, `chat_type`, `query_id`) не вырезаются из
  data-check-string.
- `BOT_TOKEN` пуст при `DEV_MODE=false` → API отвечает 401; бот при включённом флаге не
  стартует.
- `DEV_MODE=true` при `APP_ENV=production` или неизвестный `APP_ENV` → отказ старта
  API и бота.
- Бот выключен → `python -m app.bot` завершается 0 без polling; API не стартует бота.
- Бот включён, но нет токена/allowlist/HTTPS URL/`ADMIN_CHAT_ID` (при уведомлениях) →
  fail-fast, без утечки токена в лог.
- Пустой allowlist → бот отказывает всем; сообщения в группах и не-команды игнорируются.
- Ошибка Telegram API/сети в polling → структурированный лог без токена, retry без
  падения процесса; offset обновляется, чтобы не зацикливать один update.
- Ошибка обработчика/провайдера статуса → лог `bot.update_failed`, polling продолжается.
- `TELEGRAM_NOTIFY_APPROVALS=false` → уведомления не отправляются; старые события
  `approval.created` на старте не рассылаются; повторный poll не дублирует событие.
- Туннель Quick Tunnel не поддерживает SSE → UI обновляется через polling fallback
  (≤15 с); ссылка/URL меняется при перезапуске; нет uptime-гарантии; URL публичный, но
  API защищён `initData`/allowlist.
- CSP блокирует `telegram-web-app.js` или inline-стили → тест заголовков и ручной smoke
  на iOS/Android/Desktop; Swagger `/docs` исключён из CSP, чтобы не ломать документацию.
- HSTS за HTTPS-прокси: `X-Forwarded-Proto: https` (или прямой `https`) → заголовок есть;
  plain HTTP в development → заголовка нет.
- Внешний `telegram-web-app.js` в E2E перезаписывает тестовый `initData` → в strict E2E
  запрос скрипта подменяется пустой заглушкой через `page.route` до `addInitScript`.
- 401 в UI сопровождается баннером с кнопкой «Повторить»; polling/reconnect не должен
  приводить к белому экрану или необработанному падению.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-401**: System MUST запускаться и работать в строгом режиме `DEV_MODE=false` без
  dev-заглушки; `DEV_MODE=true` остаётся допустимым только вне production.
- **FR-402**: System MUST проверять `initData` HMAC-SHA256, `auth_date`, `user.id` и
  allowlist на каждом `/api/v1` запросе; `user` обязан быть объектом, `user.id` —
  положительным целым (`bool` отклоняется); ошибки дают 401/403, не 500.
- **FR-403**: System MUST отклонять `initData` старше `INIT_DATA_TTL_SECONDS` и из будущего
  более чем на 60 секунд; дополнительные подписанные поля входят в data-check-string.
- **FR-404**: System MUST добавлять security headers (CSP, `X-Content-Type-Options`,
  `Referrer-Policy`, `X-Robots-Tag`; HSTS за HTTPS-прокси) на все HTTP-ответы, включая
  ошибки 401/403/429 и статику; `/docs`, `/redoc`, `/openapi.json` исключаются из CSP.
- **FR-405**: System MUST отказывать в старте API и бота при `APP_ENV=production` и
  `DEV_MODE=true`, а также при неизвестном `APP_ENV`.
- **FR-406**: System MUST предоставлять бота с `/start` и `/app`, отправляющими кнопку
  `web_app` на HTTPS `APP_BASE_URL`.
- **FR-407**: Bot MUST обрабатывать команды только пользователей из
  `ALLOWED_TELEGRAM_IDS` и только в private-чатах; пустой allowlist = отказ всем;
  `/status` возвращает краткую сводку (счётчики/статус последнего запуска) без ПДн.
- **FR-408**: Bot MUST быть отдельным процессом `python -m app.bot`, не запускаться из
  API и отключаться флагом `TELEGRAM_BOT_ENABLED=false` (дефолт) без polling.
- **FR-409**: System MUST поддерживать запуск локального HTTPS-туннеля скриптом
  `scripts/dev-tunnel.sh` (cloudflared Quick Tunnel): проверка наличия бинарника,
  ожидание URL, проверка `/healthz`, подсказка BotFather, ненулевой выход при ошибке.
- **FR-410**: System MUST иметь документацию `docs/TELEGRAM_SETUP.md` с шагами BotFather,
  меню, `.env`, туннеля, запуска API/бота, smoke и чек-листом проверки на iOS/Android/
  Desktop.
- **FR-411**: E2E MUST проверять строгий режим: валидный подписанный `initData` (200),
  отсутствие/порча подписи (401), чужой ID (403), отображение баннера ошибки в UI и
  security headers/CSP на странице.
- **FR-412**: Tests, docs, fixtures и CI MUST NOT содержать реальные токены, реальные
  `initData`, Telegram-сессии или персональные данные; использовать фиктивный
  `e2e-bot-token` и синтетических пользователей.
- **FR-413**: Bot MAY отправлять уведомления о новых событиях `approval.created` в
  `ADMIN_CHAT_ID` только при `TELEGRAM_NOTIFY_APPROVALS=true`; дефолт — `false` до решения
  пользователя; при включённом флаге `ADMIN_CHAT_ID` обязателен.
- **FR-414**: Bot MUST NOT раскрывать в уведомлениях и логах ПДн контактов, названия
  вакансий/компаний, тексты писем/артефактов, `BOT_TOKEN` или `initData`; уведомление
  содержит только тип события и кнопку/ссылку открытия Mini App.
- **FR-415**: Bot MUST валидировать конфиг на старте при `TELEGRAM_BOT_ENABLED=true`:
  непустые `BOT_TOKEN`, `ALLOWED_TELEGRAM_IDS`, HTTPS `APP_BASE_URL`,
  `1 <= BOT_POLLING_TIMEOUT_SECONDS <= 60`, `ADMIN_CHAT_ID` при уведомлениях; при ошибке —
  fail fast с ненулевым кодом и структурированным `bot.config_invalid` без секретов.
- **FR-416**: Bot MUST игнорировать сообщения в группах и не-команды; polling MUST
  переживать ошибки API/обработчика, обновлять offset и останавливаться чисто по
  cancellation/SIGINT.
- **FR-417**: Security headers MUST NOT ломать Telegram WebView: CSP разрешает скрипт
  `https://telegram.org`, inline-стили и `frame-ancestors` Telegram Web; middleware не
  выставляет `X-Frame-Options: DENY`.
- **FR-418**: `scripts/telegram_smoke.sh` MUST проверять `/healthz` (200), HTML-заголовок
  страницы, наличие `telegram-web-app.js`, security headers (CSP/`nosniff`/`Referrer-Policy`,
  HSTS для HTTPS) и 401 на `/api/v1/summary` без `initData` в строгом режиме; падать с
  понятным сообщением при любой ошибке.

### Key Entities

- **BotConfig**: runtime-настройки бота `bot_token`, `allowed_telegram_ids`,
  `app_base_url`, `admin_chat_id`, `telegram_bot_enabled`, `telegram_notify_approvals`,
  `bot_polling_timeout_seconds`, `app_env`, `dev_mode`.
- **TelegramUser/Auth**: подписанный `initData` и извлечённый `TelegramUser` (id, имя,
  username) без хранения тела `initData` в логах.
- **StatusSummary**: PII-free сводка для `/status`: `approvals_pending`, `sent_actions`,
  `last_run_status`.
- **OutgoingMessage**: `chat_id`, `text`, опциональный `reply_markup` (для web_app кнопки).
- **ApprovalNotification**: событие `approval.created` → PII-free сообщение владельцу.

## Success Criteria *(mandatory)*

- **SC-401**: Строгий Playwright-проект проходит без `DEV_MODE` и подтверждает 200/401/403,
  баннер ошибки UI и CSP/security headers на странице; dev-проект из 003 остаётся зелёным.
- **SC-402**: Ручной smoke на iOS, Android и Desktop фиксирует успешное открытие Mini App из
  кнопки меню, темы, отказ чужому аккаунту и approve в симулированном режиме (выполняет
  пользователь с реальным тестовым ботом; в CI не входит и остаётся pending до действий
  пользователя).
- **SC-403**: В репозитории, тестах, документации, фикстурах и CI нет реальных токенов
  бота, `initData`, сессий или ПДн; логи не содержат токен/`initData`/ПДн.
- **SC-404**: Туннель поднимается одной командой; при отсутствии `cloudflared` скрипт даёт
  инструкцию и ненулевой код; smoke-скрипт проходит против строгого сервера.
- **SC-405**: Backend- и E2E-тесты подтверждают security headers на 200/401/статие, HSTS
  только для HTTPS/прокси, CSP с `https://telegram.org` и без `unsafe-eval`, отсутствие
  `X-Frame-Options: DENY`; Swagger `/docs` не ломается CSP.
- **SC-406**: Backend-тесты с fake `TelegramBotApi` подтверждают: web_app кнопку, отказ
  чужому ID и при пустом allowlist, игнор групп/не-команд, PII-free `/status` и
  уведомления, disabled-режим, fail-fast валидацию конфига, устойчивость polling и
  отсутствие утечек токена/`initData` в логах.
- **SC-407**: `npm run test:e2e` (и `./scripts/check.sh`) запускает strict-проект вместе с
  dev-проектом на изолированных порту/БД без зависимости от порядка тестов.

## Assumptions

- Пользователь создаёт тестового бота в `@BotFather` и получает токен; до этого
  автоматические тесты используют фиктивный `e2e-bot-token`, а ручной smoke (SC-402)
  остаётся pending.
- Для локального стенда используется Cloudflare Quick Tunnel; production-домен/Caddy
  настраивается в P1-006. Quick Tunnel не поддерживает SSE; UI опирается на polling
  fallback из P0-003 (≤15 с).
- Бот на MVP только открывает Mini App, отвечает `/status` и (опционально) присылает
  PII-free уведомления владельцу; внешние действия через бота не отправляются.
- `DEV_MODE=true` остаётся допустимым только для локальной разработки и dev-тестов;
  `APP_ENV` принимает только `development|staging|production` (поле приходит из P0-003).
- P0-003 уже предоставляет `POST /api/v1/test/reset`, `E2E_PORT`/`E2E_DB`/
  `E2E_RESET_TOKEN` и `frontend/e2e/fixtures.ts`; P0-004 наследует их в stack.
- Реализация бота не добавляет новых Python-зависимостей: используется существующий
  `httpx` (Telegram Bot API) и стандартная библиотека; при желании пользователя можно
  заменить адаптер на `aiogram` без изменения порта/тестов (решение на Approve plan).

## Privacy & Security Constraints

- Конституция: HITL обязателен; никаких внешних отправок без approval; `EXECUTION_MODE=simulated`
  на MVP; `initData` HMAC и allowlist не ослабляются; секреты только из env/Keychain, не из
  git; логи без тел сообщений/ПДн/секретов.
- `initData` передаётся только в заголовке `X-Telegram-Init-Data`, не пишется в URL,
  localStorage, логи или сообщения об ошибках; `initDataUnsafe` не используется для
  авторизации.
- `BOT_TOKEN` никогда не логируется и не возвращается в ошибках; URL вида `/bot<token>/...`
  не попадает в исключения/логи; ошибки адаптера содержат только код/тип.
- Бот обрабатывает только allowlist + private chats; пустой allowlist = fail closed; отказ
  не раскрывает данные и не даёт кнопку; уведомления только владельцу и PII-free.
- Security headers не ослабляют CSP (`unsafe-eval` запрещён), не добавляют CORS-origin'ы,
  не включают HSTS на plain HTTP; `X-Frame-Options: DENY` не используется.
- Rate limiting/alerts/observability из 002 и reset/SSE из 003 сохраняются; существующий
  `AlertNotifier` не меняет поведение; никаких новых внешних сетевых вызовов в тестах
  (fake-адаптер/`MockTransport`).
- Артефакты, вакансии, контакты и тексты писем не попадают в `/status`, уведомления и
  логи бота; в тестах и документации — только синтетические данные.
