# Tasks: 005 — Интеграции

**Input**: `ongoing/P1-005-integrations-outreach/`

## Phase 1 — Каркас

- [ ] T501 Добавить протоколы адаптеров и режимы `simulated/dry_run/live` в `backend/app/integrations/`
- [ ] T502 Добавить таблицы `source_cursors`, `oauth_tokens`, `provider_cache`, `outreach_threads`, `form_submissions` и миграцию Alembic
- [ ] T503 Расширить `actions`: провайдер, message/thread id, попытки, `next_retry_at`, `error_code`
- [ ] T504 Реализовать worker-loop с обработкой `queued` действий и классификацией ошибок
- [ ] T505 Добавить env-конфиг и `.env.example` для всех интеграций с live-флагами по умолчанию `false`
- [ ] T506 Написать unit-тесты режимов и идемпотентности

## Phase 2 — hh.kz read-only

- [ ] T507 Реализовать `HhKzSourceAdapter` (`api.hh.ru`, `host=hh.kz`, `area=40`, пагинация, нормализация)
- [ ] T508 Добавить дедупликацию по внешнему ID/URL и `source_cursors`
- [ ] T509 Добавить обработку 429/капчи, backoff и частичное сохранение
- [ ] T510 Добавить `POST /api/v1/sources/hh/sync` и ручной запуск из UI/CLI
- [ ] T511 Написать respx-тесты поиска, пагинации, дублей и ошибок

## Phase 3 — Hunter.io

- [ ] T512 Реализовать поиск домена компании (hh employer → сайт → поиск)
- [ ] T513 Реализовать Hunter Domain Search / Email Finder / Verifier с кэшем и счётчиком квоты
- [ ] T514 Добавить порог confidence/verified и риск-флаги в пакет апрува
- [ ] T515 Написать тесты: успех, низкий confidence, quota_exhausted, кэш

## Phase 4 — Gmail

- [ ] T516 Реализовать Gmail OAuth (scopes `gmail.send`, `gmail.readonly`), хранение токенов, refresh
- [ ] T517 Реализовать отправку с вложениями, `message_id`/`thread_id`, лимитом и suppressions
- [ ] T518 Реализовать dry-run и live-режим; блокировку при `EMAIL_LIVE=false`
- [ ] T519 Реализовать синхронизацию ответов и переходы `replied/rejected/interview`
- [ ] T520 Реализовать follow-up cadence и отмену при ответе
- [ ] T521 Написать тесты с моком Gmail API: отправка, идемпотентность, ответ, лимит

## Phase 5 — Формы

- [ ] T522 Реализовать Playwright worker для Greenhouse/Lever/Ashby
- [ ] T523 Сделать маппинг полей из профиля/артефактов; загрузку CV; скриншот
- [ ] T524 Остановку до Submit (`FORMS_SUBMIT_MODE=manual`), `needs_input`, `needs_manual`
- [ ] T525 Добавить локальную тестовую HTML-форму и Playwright-тест заполнения
- [ ] T526 Хранить `form_submissions` и отдавать скриншот в UI апрува

## Phase 6 — Telethon

- [ ] T527 Реализовать `TelegramSourceAdapter` с fake client и кэшем cursor
- [ ] T528 Фильтры ключевых/стоп-слов, извлечение контактов и ссылки на сообщение
- [ ] T529 Реализовать отправку DM только по явному контакту, лимит и FloodWait backoff
- [ ] T530 Написать тесты мониторинга, дедупликации и запрета DM без апрува/контакта

## Phase 7 — hh.kz apply

- [ ] T531 Реализовать OAuth refresh и `POST /negotiations` с `resume_id`
- [ ] T532 Включить только при `HH_APPLY_LIVE=true` и апруве; добавить dry-run
- [ ] T533 Написать тесты с моком hh API и smoke-чек-лист для live

## Phase 8 — TODO пользователя до live

- [ ] T536 Gmail: создать отдельный ящик, настроить OAuth, задать `GMAIL_FROM`; проверить, что `EMAIL_LIVE=false` блокирует отправку до настройки
- [ ] T537 Telegram: получить отдельный номер/аккаунт, `TG_API_ID`, `TG_API_HASH`, сессию; проверить, что `TELEGRAM_LIVE=false` блокирует DM/мониторинг до настройки
- [ ] T538 Hunter.io: зафиксировать тариф (по умолчанию free 25/мес), добавить `HUNTER_PLAN` и алерт при исчерпании квоты

## Verification

- [ ] T534 `./scripts/check.sh` зелёный; live-тесты в CI отсутствуют; секреты не в git
- [ ] T535 Обновить README и `ORCHESTRATION.md` по новым env и ручным smoke-шагам
