# 0004 — Алерты: dedupe/cooldown, правила и выключенная по умолчанию доставка

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `002-core`
- **Спека:** `ongoing/P0-002-db-observability/spec.md`

## Контекст

Нужны алерты о проблемах пайплайна с дедупликацией по `dedupe_key` и cooldown 15 минут
(FR-211, FR-212, SC-204), хранением в БД и API активных/подтверждённых алертов
(FR-213), доставкой в Telegram/webhook только при включённой доставке и безопасным
поведением при выключенных каналах или ошибках доставки (FR-214). Тесты не должны
отправлять реальные сообщения. Внешние каналы по умолчанию выключены, а при
выключенных каналах алерт остаётся в БД и логе.

## Решение

- Добавлена модель `Alert` и миграция `0002_alerts`: `id`, `type`, `severity`,
  `dedupe_key`, `message`, `payload`, `created_at`, `delivered_at`, `ack_at`, с
  индексами по `dedupe_key`, `created_at`, `ack_at`.
- `AlertService.raise_alert(type, severity, message, dedupe_key, payload)` под
  in-process lock ищет последний алерт с тем же `dedupe_key`; если он создан менее
  15 минут назад (`ALERT_COOLDOWN`), новый не создаётся и не доставляется. Иначе
  алерт сначала сохраняется и коммитится, затем логируется `alert.raised` без
  секретов, затем вызывается notifier. `delivered_at` выставляется только при
  успешной доставке; исключение/`False` от notifier оставляют `delivered_at = null`
  и логируют только класс ошибки/канал без токенов и URL.
- Правила: при старте приложения и по запросу `evaluate_rules()` проверяются
  статусы каналов (`limit_reached`/`error`/`paused`) и источников
  (`rate_limited`/`error`), а также события `action.failed` за 15 минут
  (`>= 3`). `record_action_failure()` добавляет событие `action.failed`;
  `record_auth_failure()` считает неудачные авторизации в скользящем окне 5 минут
  (`>= 20`) и вызывается из auth-ошибок. Публичные хелперы
  `raise_backup_failed_alert` / `raise_migration_failed_alert` и методы сервиса
  создают алерты `backup.failed` и `migration.failed`.
- `AlertNotifier` отправляет Telegram через Bot API `httpx` только если
  `TELEGRAM_BOT_ENABLED=true` и заданы `BOT_TOKEN` и `ADMIN_CHAT_ID`; webhook —
  только если `ALERT_WEBHOOK_URL` непустой. По умолчанию оба канала выключены.
  Таймаут 5 секунд, успех — 2xx; ошибки не пробрасываются наружу. При выключенных
  каналах `send()` возвращает `False`, алерт остаётся в БД и логе с `delivered_at =
  null`.
- API `/api/v1/alerts` аутентифицирован: `GET ?active=true` возвращает
  `{"items": [...]}` только с `ack_at IS NULL` (полные поля `AlertRecordOut`),
  `POST /{id}/ack` выставляет `ack_at` идемпотентно, `404` если алерта нет.

## Альтернативы

- **Отправлять до сохранения:** отклонено; при сбое БД или гонке можно потерять
  дедупликацию и/или отправить лишнее уведомление.
- **Хранить cooldown только в памяти:** отклонено; рестарт процесса сбрасывал бы
  cooldown, поэтому проверяется последняя запись в БД.
- **Включить Telegram/webhook по умолчанию:** отклонено из-за приватности и
  запрета реальных отправок в тестах.
- **Очередь ретраев/outbox доставки:** отложено; текущая реализация делает одну
  попытку доставки на канал и не ломает основной запрос при ошибке.

## Последствия

- Lock дедупликации действует в пределах процесса (как и rate limiting MVP);
  при нескольких процессах возможна гонка, потребуется БД-уникальность/очередь.
- После cooldown правило может создать новый алерт с тем же `dedupe_key`, даже если
  старый активен; summary дедуплицирует такие записи по ключу/форме (ADR 0005).
- Секреты Telegram/webhook никогда не попадают в БД/логи; ошибки доставки видны
  только как тип ошибки/канал и не ломают запрос.
- API и тесты работают с fake notifier или выключенной доставкой; ретраи и
  внешняя очередь — возможное развитие позже.

## Ссылки в коде

- `backend/app/alerts.py::ALERT_COOLDOWN` — 15-минутный cooldown дедупликации.
- `backend/app/alerts.py::AlertNotifier` — Telegram/webhook, выключенные по
  умолчанию, безопасные ошибки.
- `backend/app/alerts.py::AlertService` — persist-first, dedupe/cooldown, правила,
  auth/action burst, хелперы backup/migration.
- `backend/app/alerts.py::raise_backup_failed_alert` — публичный хелпер
  `backup.failed`.
- `backend/app/alerts.py::raise_migration_failed_alert` — публичный хелпер
  `migration.failed`.
- `backend/app/models.py::Alert` — ORM-модель таблицы `alerts`.
- `backend/alembic/versions/0002_alerts.py::upgrade` — создание таблицы и индексов.
- `backend/app/routers/alerts.py::list_alerts` — `GET /api/v1/alerts?active=`.
- `backend/app/routers/alerts.py::ack_alert` — `POST /api/v1/alerts/{id}/ack`.
- `backend/app/schemas.py::AlertRecordOut` — контракт полного алерта в API.
- `backend/app/main.py::_safe_evaluate_rules` — стартовая оценка правил после
  миграций/seed.
- `backend/app/deps.py::_authentication_failure` — запись auth-неудач для burst-алерта.
- `backend/app/config.py::Settings.telegram_bot_enabled` — дефолты доставки
  (`TELEGRAM_BOT_ENABLED=false`, `ALERT_WEBHOOK_URL=""`).

## Связанные ADR

- `docs/adr/0001-002-core-alembic-schema-migrations.md` — ревизия `0002_alerts` и
  безопасный старт без схемы.
- `docs/adr/0002-002-core-in-memory-rate-limit.md` — лимит auth-неудач.
- `docs/adr/0005-002-core-summary-alert-merge.md` — отображение активных алертов в
  summary.
