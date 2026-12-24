# 0016 — Отдельный процесс Telegram-бота и порт Bot API

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `004-backend-core`
- **Спека:** `ongoing/P0-004-telegram-real-auth-tunnel/spec.md`

## Контекст

Бот должен работать отдельным процессом `python -m app.bot`, быть выключен по
умолчанию и не запускаться из API (FR-408). Команды `/start`, `/app` дают
`web_app`-кнопку на HTTPS `APP_BASE_URL`, `/status` — PII-free сводку; доступ
только по allowlist и только в private-чатах (FR-406, FR-407). Polling должен
переживать ошибки API/обработчика и чисто останавливаться по cancellation
(FR-416), а невалидная конфигурация — fail fast без утечки токена (FR-415).
Новые зависимости не добавляются: используется уже установленный `httpx`.

## Решение

- Создан модуль `backend/app/modules/telegram/` с публичным API только через
  `__init__.py`: `port.py` (`TelegramBotApi` Protocol,
  `TelegramBotApiError` без токена/URL в тексте), `handlers.py` (чистые
  `IncomingMessage`/`OutgoingMessage`/`StatusSummary`/`StatusProvider` и
  `BotCommandHandler`), `client.py` (`HttpTelegramBotApi` на `httpx`),
  `status.py` (`SqlAlchemyStatusProvider`), `polling.py` (`poll_once`,
  `run_polling`), `notifications.py` (см. `0017`).
- Чистые файлы `handlers.py`, `port.py`, `polling.py` не импортируют
  FastAPI/SQLAlchemy/httpx/aiogram/starlette. Адаптеры БД/HTTP находятся в
  `status.py`, `client.py`, `notifications.py`.
- `BotCommandHandler`: `/start` и `/app` (включая суффикс `@bot`) отправляют
  inline-кнопку `web_app` с URL `app_base_url`; `/status` отдаёт только
  `approvals_pending`, `sent_actions`, `last_run_status`; группа/не-команда/
  неизвестная команда игнорируются; не-allowlist и пустой allowlist получают
  отказ без кнопки и данных, статус-провайдер не вызывается.
- `HttpTelegramBotApi` использует `httpx.AsyncClient` с явным timeout и
  `transport`-seam (`httpx.MockTransport` в тестах), JSON-вызовы
  `sendMessage` (`chat_id`, `text`, `reply_markup`) и `getUpdates`
  (`offset` только если не `None`, `timeout`, `allowed_updates=["message"]`),
  проверяет HTTP-статус и `ok`, ошибки заворачивает в `TelegramBotApiError` без
  токена/URL. Логгеры `httpx`/`httpcore` принудительно на `WARNING`, чтобы URL
  `/bot<token>/...` не попадал в INFO-логи.
- `poll_once` двигает offset до `update_id + 1` до обработки, изолирует ошибки
  обработчика (`bot.update_failed`) и отправки (`bot.send_failed`), пропускает
  не-message/битые updates. `run_polling` повторяет опрос после ошибки API с
  `bot.polling_failed` и инжектируемым `sleep`, возвращается без исключения по
  `asyncio.CancelledError`, при необходимости вызывает `notification_poll`.
- `backend/app/bot.py`: `run_bot(settings, api_factory=None) -> int`, `main()`,
  `python -m app.bot`. Сначала `configure_logging`, затем runtime guard; при
  `disabled` — `bot.disabled` и код `0` без фабрики/polling; при невалидной
  конфигурации — `bot.config_invalid` без секретов и код `1`; при успехе —
  engine/session factory, handler/status provider, `HttpTelegramBotApi` с
  timeout = polling timeout + 5, watcher уведомлений только при включённом флаге,
  `asyncio.run(run_polling(...))`, `engine.dispose()`, код `0`. API-процесс
  `bot.py` не импортирует.

## Альтернативы

- **`aiogram`/другой SDK:** отклонено; новая зависимость не нужна для MVP,
  порт `TelegramBotApi` позволяет заменить адаптер позже.
- **Webhook в API-процессе:** отклонено; вне scope MVP, требует отдельного
  публичного endpoint и фонового запуска из API.
- **Запускать polling в `create_app`:** отклонено; нарушает FR-408 и усложняет
  жизненный цикл API/тестов.
- **Логировать URL запроса или текст ошибки `httpx`:** отклонено; URL содержит
  `BOT_TOKEN`, а текст исключения может содержать `initData`/PII.
- **Обновлять offset только после успешной обработки:** отклонено; ошибка
  отправки зацикливала бы один и тот же update.

## Последствия

- Бот запускается только явной командой `python -m app.bot`; API не открывает
  Telegram-соединений и не пишет `bot.*` события.
- Проверено по docs-lookup (2026-12-24): Telegram Bot API
  (`https://core.telegram.org/bots/api`, методы `sendMessage`, `getUpdates`,
  `WebAppInfo`, `InlineKeyboardButton`) подтверждает JSON-параметры, `ok`/
  `error_code`/`description`, long polling с `offset`/`timeout`/
  `allowed_updates`, HTTPS URL в `WebAppInfo` и поле `web_app` у
  inline-кнопки; установленный `httpx` 0.29 — сигнатуры
  `AsyncClient(timeout=..., transport=...)`, `MockTransport(handler)` и
  `Timeout`.
- `SqlAlchemyStatusProvider` считает только числа и статус последнего запуска
  (`Run.started_at desc, id desc`) без контактов/вакансий/текстов.
- Внешние вызовы в тестах не выполняются: используется fake-адаптер и
  `MockTransport`; ручной smoke на устройствах остаётся задачей пользователя.
- Ошибка БД/сети в polling логируется фиксированным `event` и не валит процесс.

## Ссылки в коде

- `backend/app/modules/telegram/port.py::TelegramBotApi` — порт Bot API.
- `backend/app/modules/telegram/port.py::TelegramBotApiError` — типизированная
  ошибка без токена.
- `backend/app/modules/telegram/handlers.py::BotCommandHandler` — команды,
  allowlist, private-only, PII-free сводка.
- `backend/app/modules/telegram/client.py::HttpTelegramBotApi` — httpx-адаптер.
- `backend/app/modules/telegram/status.py::SqlAlchemyStatusProvider` — counts/
  status без PII.
- `backend/app/modules/telegram/polling.py::poll_once` — обработка батча и offset.
- `backend/app/modules/telegram/polling.py::run_polling` — цикл polling,
  retry/cancel/notification hook.
- `backend/app/bot.py::run_bot` — entrypoint, guard, disabled/fail-fast, polling.

## Связанные ADR

- `docs/adr/0014-004-strict-runtime-auth-guard.md` — общий runtime guard и
  `validate_bot_config`.
- `docs/adr/0017-004-bot-approval-notifications.md` — опциональные уведомления
  в процессе бота.
- `docs/adr/0004-002-core-alert-dedupe-delivery.md` — существующий
  `AlertNotifier` и семантика `TELEGRAM_BOT_ENABLED`.
