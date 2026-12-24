# 0017 — PII-free уведомления бота о новых approval.created

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `004-backend-core`
- **Спека:** `ongoing/P0-004-telegram-real-auth-tunnel/spec.md`

## Контекст

При `TELEGRAM_NOTIFY_APPROVALS=true` владелец должен узнавать о новом событии
`approval.created` в `ADMIN_CHAT_ID` (FR-413), но уведомление не должно содержать
ПДн контактов, названия вакансий/компаний, тексты писем/артефактов, токен или
`initData` (FR-414, SC-403). По умолчанию флаг выключен. Старые события на
момент старта не должны рассылаться, повторный poll не должен дублировать
отправки, а ошибка отправки или отсутствие `approval_id` не должны зацикливать
обработку.

## Решение

- `ApprovalNotificationWatcher(session_factory, api, *, enabled, admin_chat_id,
  app_base_url)`:
  - `initialize()` ставит курсор на текущий максимум `Event.id`.
  - `poll_once()` при `enabled=False`, пустом/невалидном `admin_chat_id` не
    делает отправок и логирует `bot.notification_skipped` без ПДн.
  - Выбираются только `Event.id > cursor` и только колонки `id`/`type`, без
    загрузки `message`/`payload`; отправляются только события
    `type == "approval.created"`.
  - Текст уведомления содержит только тип события (`approval.created`) и
    inline-кнопку `web_app` на `app_base_url`; `chat_id` — числовой
    `ADMIN_CHAT_ID`.
  - Курсор сдвигается после каждого обработанного события, в том числе при
    ошибке отправки (`bot.notification_failed`) и при отсутствии
    `approval_id`; старые события и уже отправленные не повторяются.
  - Успешная отправка логируется `bot.notification_sent` без chat id и ПДн.
- В `backend/app/bot.py` watcher создаётся и инициализируется только при
  `settings.telegram_notify_approvals=True`; иначе watcher/poll hook не
  создаются. Ошибка `poll_once` изолируется в `run_polling`
  (`bot.notification_failed`) и не останавливает polling.

## Альтернативы

- **Отправлять текст `Event.message`/`payload`:** отклонено; содержит ПДн,
  контакты и названия вакансий, нарушает FR-414.
- **Deep link `startapp=approval_<id>`:** отклонено; вне scope MVP и не требует
  `approval_id`, поэтому отсутствие поля безопасно.
- **Хранить курсор в БД/отдельной таблице:** отклонено; YAGNI для одного
  процесса, миграции БД не меняются, курсор живёт в памяти процесса.
- **Не двигать курсор при ошибке отправки:** отклонено; зациклило бы одно
  событие и могло бы бесконечно слать/логировать ошибку.
- **Включить уведомления по умолчанию:** отклонено; FR-413 требует дефолт
  `false` до решения пользователя.

## Последствия

- Уведомления приходят только владельцу в `ADMIN_CHAT_ID` и не раскрывают ПДн
  в тексте, кнопке или логах.
- События, созданные до старта бота или до `initialize()`, не рассылаются.
- Курсор in-memory: при перезапуске бота старые события снова не рассылаются
  (cursor ставится на текущий максимум); при недоступности Telegram событие
  теряется, но polling не падает.
- Требуется мигрированная БД для `initialize()`; процесс бота запускается после
  `alembic upgrade head` (см. `docs/TELEGRAM_SETUP.md`).

## Ссылки в коде

- `backend/app/modules/telegram/notifications.py::ApprovalNotificationWatcher` —
  курсор, выбор событий, PII-free отправка и логи.
- `backend/app/bot.py::run_bot` — создание/инициализация watcher только при
  `TELEGRAM_NOTIFY_APPROVALS=true` и передача `notification_poll`.
- `backend/app/modules/telegram/polling.py::run_polling` — изоляция ошибок
  notification hook в цикле polling.

## Связанные ADR

- `docs/adr/0016-004-telegram-bot-process-port.md` — порт `TelegramBotApi`,
  процесс бота и отсутствие утечки токена.
- `docs/adr/0004-002-core-alert-dedupe-delivery.md` — существующая доставка
  алертов в `ADMIN_CHAT_ID` без изменения семантики.
