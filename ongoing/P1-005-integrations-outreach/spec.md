# Feature Specification: 005 — Интеграции hh.kz / Telethon / Hunter.io / Gmail / формы

**Feature Branch**: `005-integrations-outreach`
**Created**: 2026-12-24
**Status**: Draft
**Input**: "Подробная спека интеграций: hh.kz, Telethon, Hunter.io, Gmail, формы; только с апрувом и безопасными режимами."

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Поиск вакансий на hh.kz (Priority: P1)

Пользователь запускает синхронизацию hh.kz. Система получает вакансии Казахстана по
фильтрам профиля, нормализует их, дедуплицирует и добавляет в пайплайн со скорингом.

**Why this priority**: hh.kz — основной источник вакансий для релокации в Казахстан.

**Independent Test**: Запустить `POST /api/v1/sources/hh/sync` с моком HeadHunter API и
проверить, что вакансии появились, дубли не созданы, события записаны.

**Acceptance Scenarios**:

1. **Given** вакансии hh.kz с `area=40` и `host=hh.kz`, **When** синхронизация завершена,
   **Then** новые вакансии имеют статус `found`/`matched` и источник `hh.kz`.
2. **Given** вакансия уже существует с тем же внешним ID, **When** синхронизация
   повторяется, **Then** дубликат не создаётся, обновляется только `updated_at`.
3. **Given** API вернул 429/капчу, **When** синхронизация получает ошибку,
   **Then** источник получает статус `rate_limited`, создаётся алерт, частичные данные
   сохраняются, следующие страницы не запрашиваются до backoff.

### User Story 2 — Обогащение контактов через Hunter.io (Priority: P1)

Для отобранной вакансии система находит домен компании, ищет контакты целевых ролей и
сохраняет email с источником и confidence.

**Why this priority**: Без контакта нельзя отправить адресное письмо.

**Independent Test**: С моком Hunter API вакансия получает контакт `verified=true`, а при
низком confidence контакт помечается риск-флагом.

**Acceptance Scenarios**:

1. **Given** домен компании найден, **When** Hunter возвращает проверенный email
   recruiter'а с confidence 0.9, **Then** контакт сохраняется и предлагается канал email.
2. **Given** confidence 0.5 или `verified=false`, **When** формируется пакет апрува,
   **Then** появляется риск-флаг «Контакт не проверен» и email не отправляется без
   отдельного подтверждения.
3. **Given** квота Hunter исчерпана, **When** нужен новый поиск, **Then** интеграция
   возвращает `quota_exhausted`, вакансия остаётся без контакта, создаётся алерт.

### User Story 3 — Отправка письма через Gmail API (Priority: P1)

Одобренный пакет отправляется через Gmail API с вложением CV. Система сохраняет
`message_id` и `thread_id`, отслеживает ответы и не отправляет дубли.

**Independent Test**: С моком Gmail API approve создаёт отправленное действие, повторный
approve не отправляет второе письмо, входящий ответ переводит вакансию в `replied`.

**Acceptance Scenarios**:

1. **Given** `EMAIL_LIVE=true` и пакет одобрен, **When** worker выполняет действие,
   **Then** письмо отправлено, статус `sent`, сохранены `provider_message_id` и `thread_id`.
2. **Given** `EMAIL_LIVE=false`, **When** пакет одобрен, **Then** действие получает
   `dry_run`/`simulated`, реальный вызов Gmail не выполняется.
3. **Given** получен ответ в том же thread, **When** синхронизация ответов прошла,
   **Then** вакансия переходит в `replied`, follow-up отменяется.

### User Story 4 — Заполнение формы отклика (Priority: P2)

Одобренный пакет для ATS Greenhouse/Lever/Ashby заполняется в браузере. Пользователь
видит скриншот и сам нажимает Submit (MVP), либо подтверждает отправку.

**Independent Test**: На локальной тестовой форме worker заполняет поля, загружает CV,
делает скриншот и останавливается до Submit; повторное заполнение требует нового апрува.

**Acceptance Scenarios**:

1. **Given** пакет `channel=form` одобрен, **When** worker запускает форму,
   **Then** поля заполнены, CV загружен, статус `filled`, скриншот сохранён.
2. **Given** обязательное поле неизвестно, **When** worker дошёл до него,
   **Then** статус `needs_input`, вопрос пользователю, форма не отправлена.
3. **Given** CAPTCHA или логин, **When** worker обнаружил их,
   **Then** статус `needs_manual`, браузер оставлен открытым, алерт пользователю.

### User Story 5 — Мониторинг Telegram и DM по явному контакту (Priority: P2)

Telethon читает новые сообщения из списка публичных каналов/чатов, находит вакансии по
ключевым словам и передаёт их в пайплайн. DM отправляется только по явному контакту из
вакансии после апрува.

**Independent Test**: Fake Telethon client возвращает новые сообщения; создаются вакансии
с `source=telegram`; повторный запуск не дублирует сообщения; DM с `TELEGRAM_LIVE=false` не
отправляется.

**Acceptance Scenarios**:

1. **Given** в канале новое сообщение с ключевыми словами, **When** мониторинг выполнен,
   **Then** создаётся вакансия с ссылкой на сообщение и сохраняется cursor.
2. **Given** сообщение без совпадений или со стоп-словом, **When** мониторинг выполнен,
   **Then** вакансия не создаётся, cursor сдвигается.
3. **Given** FloodWait, **When** клиент получил ошибку, **Then** backoff и статус
   `rate_limited`, без потери cursor.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-501**: System MUST реализовать единый интерфейс адаптеров для источников, контактов, каналов, форм и ответов.
- **FR-502**: System MUST поддерживать режимы `simulated`, `dry_run`, `live` и отдельные live-флаги каналов; по умолчанию `simulated`.
- **FR-503**: System MUST читать вакансии hh.kz через `api.hh.ru` с `host=hh.kz` и `area=40`, с пагинацией и дедупликацией по внешнему ID/URL.
- **FR-504**: System MUST поддерживать OAuth hh.kz и отклик `POST /negotiations` только при `HH_APPLY_LIVE=true` и апруве.
- **FR-505**: System MUST находить домен компании и контакты целевых ролей через Hunter.io с кэшем и учётом квоты.
- **FR-506**: System MUST помечать email как проверенный только при `verified=true` и confidence ≥ 0.85.
- **FR-507**: System MUST отправлять письма через Gmail API с вложениями, сохранять `message_id` и `thread_id`, соблюдать дневной лимит и suppressions.
- **FR-508**: System MUST синхронизировать ответы Gmail и переводить вакансию в `replied`/`rejected`/`interview` по классификации.
- **FR-509**: System MUST заполнять формы Greenhouse/Lever/Ashby в отдельном worker-процессе и по умолчанию останавливаться до Submit.
- **FR-510**: System MUST возвращать `needs_input`/`needs_manual` при неизвестных полях, CAPTCHA или логине и не обходить их.
- **FR-511**: System MUST мониторить Telegram-каналы через Telethon с cursor на чат, фильтром ключевых/стоп-слов и сохранением ссылки на сообщение.
- **FR-512**: System MUST отправлять Telegram DM только по явному контакту из вакансии, при апруве и `TELEGRAM_LIVE=true`, с лимитом 5–10 в день.
- **FR-513**: System MUST классифицировать ошибки провайдеров (`auth`, `rate_limit`, `transient`, `permanent`, `needs_manual`) и применять backoff/паузу канала.
- **FR-514**: System MUST гарантировать идемпотентность внешних действий и запрещать повторную отправку при неопределённом результате без ручной проверки.
- **FR-515**: System MUST логировать события интеграций без токенов, текстов писем и персональных данных.
- **FR-516**: System MUST хранить OAuth-токены и сессии Telethon вне git с правами доступа не шире владельца.
- **FR-517**: System MUST предоставлять ручной запуск синхронизации источников и просмотр статуса интеграций через API/UI.
- **FR-518**: System MUST не скрейпить LinkedIn и не обходить CAPTCHA, логины и запреты провайдеров.
- **FR-519**: System MUST использовать отдельный Gmail-ящик и отдельный Telegram-аккаунт; live-флаги этих каналов MUST оставаться `false`, пока соответствующие аккаунты не настроены.
- **FR-520**: System MUST по умолчанию работать в пределах free-тарифа Hunter.io (25 поисков/мес) и показывать алерт при исчерпании квоты; переключение на платный тариф — только через явную конфигурацию.

### Key Entities

- **SourceCursor**: `source`, `channel`, `last_external_id`/`last_message_id`, `updated_at`.
- **OAuthToken**: `provider`, `access_token`, `refresh_token`, `expires_at`, `scopes`, `updated_at`.
- **ProviderCache**: `provider`, `key`, `payload`, `expires_at`.
- **OutreachThread**: `action_id`, `provider`, `thread_id`, `message_id`, `last_reply_at`, `status`.
- **FormSubmission**: `action_id`, `ats`, `url`, `status`, `screenshot_path`, `answers`, `error`.
- **Campaign/Suppression**: домены/email, которым нельзя писать.

## Success Criteria *(mandatory)*

- **SC-501**: При `simulated`/`dry_run` ни один адаптер не делает реальных внешних отправок (проверяется моками и live-флагами).
- **SC-502**: Повторный запуск синхронизации hh.kz/Telegram не создаёт дублей вакансий в 100% тестов.
- **SC-503**: Все внешние отправки требуют recorded approval и идемпотентный ключ.
- **SC-504**: Тесты с моками проходят без сети и секретов; live-smoke не входит в CI.
- **SC-505**: Ошибка провайдера не теряет уже полученные данные и создаёт событие/алерт.

## Assumptions

- Пользователь даёт OAuth-доступ к hh.kz и Gmail только для отдельного рабочего аккаунта.
- Отдельный Gmail-ящик и отдельный номер/аккаунт Telegram — обязательные TODO до включения live-режима.
- Hunter.io: до решения пользователя используется free-тариф (25 поисков/мес); при исчерпании квоты деградируем до формы/ручного контакта.
- Формы ATS имеют публичные страницы без обязательного логина; при логине/капче — ручной шаг.
- MVP не отправляет письма без ревью текста пользователем и не делает авто-отправку форм.
