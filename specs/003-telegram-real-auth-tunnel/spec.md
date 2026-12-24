# Feature Specification: 003 — Настоящий Telegram-бот, HTTPS-туннель и auth-тесты

**Feature Branch**: `003-telegram-real-auth-tunnel`
**Created**: 2026-12-24
**Status**: Draft
**Input**: "Подключить реального Telegram-бота и HTTPS-туннель; сохранить DEV_MODE и синтетические initData в тестах, добавить строгие проверки."

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Открытие Mini App из Telegram (Priority: P1)

Пользователь нажимает кнопку меню бота и открывает Mini App по HTTPS. Frontend получает
`initData`, backend проверяет подпись, срок и allowlist, после чего показывает обзор.

**Independent Test**: Запустить backend в `DEV_MODE=false` с тестовым `BOT_TOKEN`, открыть
Playwright с валидным подписанным `initData` в `window.Telegram.WebApp.initData` и увидеть
обзор; без `initData` — ошибка 401.

**Acceptance Scenarios**:

1. **Given** валидный `initData` пользователя из `ALLOWED_TELEGRAM_IDS`, **When** открыт Mini App,
   **Then** API возвращает 200 и UI показывает «Обзор».
2. **Given** пустой или испорченный `initData`, **When** UI делает запрос,
   **Then** API возвращает 401, UI показывает баннер ошибки без падения.
3. **Given** `auth_date` старше `INIT_DATA_TTL_SECONDS` или из будущего > 60 с,
   **When** запрос пришёл, **Then** API возвращает 401.
4. **Given** валидная подпись, но Telegram ID не в allowlist, **When** запрос пришёл,
   **Then** API возвращает 403.

### User Story 2 — Бот с кнопкой Mini App (Priority: P1)

Пользователь пишет боту `/start` или `/app`, получает кнопку `web_app`, которая открывает
Mini App по HTTPS. `/status` показывает краткую сводку только владельцу.

**Independent Test**: С fake Telegram Bot API запустить обработчик `/start` и проверить
отправку кнопки с корректным URL; чужой ID получает отказ, сводка не раскрывает данные.

**Acceptance Scenarios**:

1. **Given** сообщение `/start` от разрешённого ID, **When** бот обработал,
   **Then** отправлено сообщение с кнопкой `web_app` на `APP_BASE_URL`.
2. **Given** сообщение от ID вне allowlist, **When** бот обработал,
   **Then** отправлен отказ, данных нет.
3. **Given** `TELEGRAM_BOT_ENABLED=false`, **When** приложение стартует,
   **Then** процесс бота не запускается, API работает.

### User Story 3 — Локальный HTTPS-стенд (Priority: P2)

Разработчик поднимает backend и frontend, запускает туннель одной командой и получает
HTTPS URL для настройки кнопки в `@BotFather`.

**Independent Test**: Скрипт `scripts/dev-tunnel.sh` проверяет наличие `cloudflared`,
поднимает туннель на `http://127.0.0.1:8000`, печатает URL и подсказку для BotFather.

**Acceptance Scenarios**:

1. **Given** `cloudflared` установлен и backend работает, **When** запущен скрипт,
   **Then** появляется HTTPS URL, `/healthz` отвечает 200 через туннель.
2. **Given** `cloudflared` отсутствует, **When** запущен скрипт,
   **Then** выводится понятная инструкция установки и ненулевой код выхода.

### Edge Cases

- `initData` с отсутствующим `hash` или `user` → 401.
- `initData` с `auth_date` в будущем > 60 секунд → 401.
- `BOT_TOKEN` пуст при `DEV_MODE=false` → 401 на API и ошибка старта бота.
- `DEV_MODE=true` при `APP_ENV=production` → отказ старта.
- Туннель упал → UI показывает ошибку соединения, после восстановления polling/SSE
  возвращает данные без перезагрузки.
- Telegram WebView блокирует сторонний скрипт из-за CSP → тест CSP и ручная проверка на
  iOS/Android/Desktop.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-301**: System MUST запускаться в строгом режиме `DEV_MODE=false` без dev-заглушки.
- **FR-302**: System MUST проверять `initData` HMAC-SHA256, `auth_date`, `user.id` и allowlist на каждом `/api/v1` запросе.
- **FR-303**: System MUST отклонять `initData` старше TTL и из будущего более чем на 60 секунд.
- **FR-304**: System MUST добавлять security headers (CSP, X-Content-Type-Options, Referrer-Policy, HSTS за HTTPS-прокси).
- **FR-305**: System MUST отказывать в старте при `APP_ENV=production` и `DEV_MODE=true`.
- **FR-306**: System MUST предоставлять бота с `/start` и `/app`, отправляющими кнопку `web_app` на `APP_BASE_URL`.
- **FR-307**: Bot MUST обрабатывать только ID из allowlist; `/status` возвращает краткую сводку без ПДн.
- **FR-308**: Bot MUST быть отдельным процессом и отключаться флагом `TELEGRAM_BOT_ENABLED=false`.
- **FR-309**: System MUST поддерживать запуск локального HTTPS-туннеля скриптом `scripts/dev-tunnel.sh`.
- **FR-310**: System MUST иметь документацию `docs/TELEGRAM_SETUP.md` с шагами BotFather, меню, туннеля и проверки на устройствах.
- **FR-311**: E2E MUST проверять строгий режим: валидный подписанный `initData` (200), отсутствие/порча (401), чужой ID (403).
- **FR-312**: Tests MUST NOT содержать реальные токены, сессии или персональные данные.
- **FR-313**: Bot MAY отправлять уведомления о новых апрувах в `ADMIN_CHAT_ID` при `TELEGRAM_NOTIFY_APPROVALS=true`; по умолчанию флаг `false` до решения пользователя.
- **FR-314**: Bot MUST NOT раскрывать в уведомлениях персональные данные контактов и тексты писем; уведомление содержит только тип события и ссылку/кнопку открытия Mini App.

### Key Entities

- **BotConfig**: `bot_token`, `app_base_url`, `allowed_telegram_ids`, `admin_chat_id`, `bot_enabled`.
- **TelegramSession/Auth**: подписанный `initData` и извлечённый `TelegramUser` без хранения тела в логах.

## Success Criteria *(mandatory)*

- **SC-301**: Строгий E2E проходит без `DEV_MODE` и подтверждает 200/401/403 сценарии.
- **SC-302**: Ручной smoke на iOS, Android и Desktop фиксирует успешное открытие Mini App и апрув.
- **SC-303**: В репозитории и CI нет реальных токенов бота и `initData`.
- **SC-304**: Туннель поднимается одной командой; при отсутствии `cloudflared` скрипт даёт инструкцию.

## Assumptions

- Пользователь создаёт бота и получает токен через `@BotFather`.
- Для локального стенда используется Cloudflare Tunnel; production-домен настраивается в фиче 005.
- Бот на MVP только открывает Mini App и присылает сводку; внешние действия через бота не отправляются.
- `DEV_MODE=true` остаётся допустимым только для локальной разработки и тестов.
