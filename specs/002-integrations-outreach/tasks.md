# Tasks: 002 — Интеграции

**Input**: `specs/002-integrations-outreach/`

## Phase 1 — Каркас

- [ ] T201 Добавить протоколы адаптеров и режимы `simulated/dry_run/live` в `backend/app/integrations/`
- [ ] T202 Добавить таблицы `source_cursors`, `oauth_tokens`, `provider_cache`, `outreach_threads`, `form_submissions` и миграцию Alembic
- [ ] T203 Расширить `actions`: провайдер, message/thread id, попытки, `next_retry_at`, `error_code`
- [ ] T204 Реализовать worker-loop с обработкой `queued` действий и классификацией ошибок
- [ ] T205 Добавить env-конфиг и `.env.example` для всех интеграций с live-флагами по умолчанию `false`
- [ ] T206 Написать unit-тесты режимов и идемпотентности

## Phase 2 — hh.kz read-only

- [ ] T207 Реализовать `HhKzSourceAdapter` (`api.hh.ru`, `host=hh.kz`, `area=40`, пагинация, нормализация)
- [ ] T208 Добавить дедупликацию по внешнему ID/URL и `source_cursors`
- [ ] T209 Добавить обработку 429/капчи, backoff и частичное сохранение
- [ ] T210 Добавить `POST /api/v1/sources/hh/sync` и ручной запуск из UI/CLI
- [ ] T211 Написать respx-тесты поиска, пагинации, дублей и ошибок

## Phase 3 — Hunter.io

- [ ] T212 Реализовать поиск домена компании (hh employer → сайт → поиск)
- [ ] T213 Реализовать Hunter Domain Search / Email Finder / Verifier с кэшем и счётчиком квоты
- [ ] T214 Добавить порог confidence/verified и риск-флаги в пакет апрува
- [ ] T215 Написать тесты: успех, низкий confidence, quota_exhausted, кэш

## Phase 4 — Gmail

- [ ] T216 Реализовать Gmail OAuth (scopes `gmail.send`, `gmail.readonly`), хранение токенов, refresh
- [ ] T217 Реализовать отправку с вложениями, `message_id`/`thread_id`, лимитом и suppressions
- [ ] T218 Реализовать dry-run и live-режим; блокировку при `EMAIL_LIVE=false`
- [ ] T219 Реализовать синхронизацию ответов и переходы `replied/rejected/interview`
- [ ] T220 Реализовать follow-up cadence и отмену при ответе
- [ ] T221 Написать тесты с моком Gmail API: отправка, идемпотентность, ответ, лимит

## Phase 5 — Формы

- [ ] T222 Реализовать Playwright worker для Greenhouse/Lever/Ashby
- [ ] T223 Сделать маппинг полей из профиля/артефактов; загрузку CV; скриншот
- [ ] T224 Остановку до Submit (`FORMS_SUBMIT_MODE=manual`), `needs_input`, `needs_manual`
- [ ] T225 Добавить локальную тестовую HTML-форму и Playwright-тест заполнения
- [ ] T226 Хранить `form_submissions` и отдавать скриншот в UI апрува

## Phase 6 — Telethon

- [ ] T227 Реализовать `TelegramSourceAdapter` с fake client и кэшем cursor
- [ ] T228 Фильтры ключевых/стоп-слов, извлечение контактов и ссылки на сообщение
- [ ] T229 Реализовать отправку DM только по явному контакту, лимит и FloodWait backoff
- [ ] T230 Написать тесты мониторинга, дедупликации и запрета DM без апрува/контакта

## Phase 7 — hh.kz apply

- [ ] T231 Реализовать OAuth refresh и `POST /negotiations` с `resume_id`
- [ ] T232 Включить только при `HH_APPLY_LIVE=true` и апруве; добавить dry-run
- [ ] T233 Написать тесты с моком hh API и smoke-чек-лист для live

## Phase 8 — TODO пользователя до live

- [ ] T236 Gmail: создать отдельный ящик, настроить OAuth, задать `GMAIL_FROM`; проверить, что `EMAIL_LIVE=false` блокирует отправку до настройки
- [ ] T237 Telegram: получить отдельный номер/аккаунт, `TG_API_ID`, `TG_API_HASH`, сессию; проверить, что `TELEGRAM_LIVE=false` блокирует DM/мониторинг до настройки
- [ ] T238 Hunter.io: зафиксировать тариф (по умолчанию free 25/мес), добавить `HUNTER_PLAN` и алерт при исчерпании квоты

## Verification

- [ ] T234 `./scripts/check.sh` зелёный; live-тесты в CI отсутствуют; секреты не в git
- [ ] T235 Обновить README и `ORCHESTRATION.md` по новым env и ручным smoke-шагам
