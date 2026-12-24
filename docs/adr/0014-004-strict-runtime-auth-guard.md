# 0014 — Строгий runtime guard и ужесточение границ initData

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `004-backend-core`
- **Спека:** `ongoing/P0-004-telegram-real-auth-tunnel/spec.md`

## Контекст

Staging и production должны работать без dev-заглушки (FR-401), а опечатка в
`APP_ENV` не должна обходить защиту от `DEV_MODE=true` в production (FR-405).
Текущий `create_app` не проверяет окружение и успевает создать БД/seed до любых
проверок. `validate_init_data` падает с `AttributeError` (500) на не-объектном
`user`, принимает `bool` и неположительный `user.id` как валидный `int` и
использует литерал `60` вместо явной константы (FR-402, FR-403, FR-412).

## Решение

- В `Settings` добавлены `app_base_url=""`, `bot_polling_timeout_seconds=25`,
  `telegram_notify_approvals=False` с дефолтами и описанием в
  `backend/.env.example`.
- `validate_runtime_settings(settings)` разрешает только
  `development|staging|production` и запрещает `production` + `DEV_MODE=true`;
  ошибка — `RuntimeError` без значений секретов. Вызов — первым в `create_app`
  (до `configure_logging`, engine, seed и alerts) и в процессе бота.
- `validate_bot_config(settings)` — no-op при `TELEGRAM_BOT_ENABLED=false`; при
  включённом боте требует непустые `BOT_TOKEN` и `allowed_ids`, `https://`
  `APP_BASE_URL` с хостом, `1 <= BOT_POLLING_TIMEOUT_SECONDS <= 60` и
  `ADMIN_CHAT_ID` при включённых уведомлениях. Тексты ошибок не содержат значений
  секретов.
- `auth.validate_init_data`: `FUTURE_TOLERANCE_SECONDS = 60`; `user` обязан быть
  JSON-объектом, `user.id` — положительным `int` (не `bool`); нарушения дают
  `InitDataError` → `401`. HMAC, TTL, дополнительные подписанные поля и отсутствие
  логирования `initData`/токена сохранены.

## Альтернативы

- **Проверять окружение только в `main()`/CLI:** отклонено; тесты и другие
  entrypoint'ы вызывают `create_app` напрямую, guard должен жить в фабрике
  приложения и в `run_bot`.
- **Поднимать `502`/`500` на кривой `user` или `user.id`:** отклонено; FR-402
  требует `401` и отсутствие необработанных исключений.
- **Оставлять `APP_ENV` открытым набором строк:** отклонено; опечатка `prod`
  обходила бы запрет `DEV_MODE=true` в production.

## Последствия

- Невалидная конфигурация API и бота падает до создания файла БД и побочных
  эффектов; `runtime_guard` проверяется и при выключенном боте.
- `user.id` со строкой/булевым значением/нулём теперь получает `401`, а не
  проходит в allowlist-проверку.
- Ошибки конфигурации не раскрывают токен и другие секреты в логах и ответах.
- Процесс бота использует тот же guard и отдельную проверку `validate_bot_config`
  (см. `0016`).

## Ссылки в коде

- `backend/app/config.py::Settings` — поля `app_base_url`,
  `bot_polling_timeout_seconds`, `telegram_notify_approvals`.
- `backend/app/config.py::validate_runtime_settings` — запрет неизвестного
  `APP_ENV` и production + `DEV_MODE`.
- `backend/app/config.py::validate_bot_config` — fail-fast конфигурации бота.
- `backend/app/main.py::create_app` — вызов guard до любых side effects.
- `backend/app/auth.py::FUTURE_TOLERANCE_SECONDS` — фиксированный допуск будущей
  `auth_date`.
- `backend/app/auth.py::validate_init_data` — строгая проверка `user`/`user.id`.

## Связанные ADR

- `docs/adr/0015-004-security-headers.md` — заголовки безопасности для всех
  ответов, включая `401`/`403`.
- `docs/adr/0016-004-telegram-bot-process-port.md` — отдельный процесс бота и
  fail-fast запуск.
