# Спецификация: comprehensive pipeline поиска работы и outreach

**Дата:** 2026-12-23
**Связанные документы:** `remote-job-search-spec.md`, `telegram-mini-app-spec.md`
**Статус:** проект, требует согласования

## 1. Цель

Построить сквозной пайплайн поиска удалённой работы.
Пайплайн находит вакансии на сайтах и в Telegram.
Затем находит контакты компании.
Затем адаптирует CV и готовит сообщение под конкретную вакансию.
Затем показывает пакет пользователю на апрув.
После апрува отправляет письмо, отклик по форме, сообщение в Telegram или готовит ручной шаг для LinkedIn.
Все действия и статусы фиксируются в трекере.

## 2. Принципы

- Human-in-the-loop: ни одно внешнее действие не происходит без явного апрува.
- Честность: CV и письмо используют только факты из базового профиля.
- Минимум риска: rate limits, отдельные аккаунты, do-not-contact list, аудит.
- Идемпотентность: повторный запуск не создаёт дубли вакансий и дубли отправок.
- Модульность: каждый шаг — отдельный адаптер, который можно заменить.

## 3. Полная схема потока

```mermaid
flowchart LR
  A[Источники: job API, RSS, сайты, Telegram] --> B[Scout: сбор вакансий]
  B --> C[Normalizer: парсинг и дедупликация]
  C --> D[Matcher: оценка соответствия]
  D --> E[Enricher: домен, контакты, Hunter.io]
  E --> F[Artifact Generator: CV, письмо, DM]
  F --> G{HUMAN APPROVAL GATE}
  G -->|approve| H[Executor: email / form / TG / LinkedIn assist]
  G -->|edit| F
  G -->|reject / skip| K[Archive]
  H --> I[Tracker / CRM]
  I --> J[Reply detection и follow-up]
  J --> I
  I --> L[Analytics]
```

## 4. Агенты и роли

| Агент | Задача | Инструменты |
|---|---|---|
| Scout | Найти вакансии на сайтах, в ATS и Telegram | hh.ru API, RemoteOK API, RSS, браузер Orca, поисковый API, Telethon |
| Normalizer | Привести вакансию к единой схеме, убрать дубли | Python, SQLite, правила дедупликации |
| Matcher | Оценить совпадение с профилем и приоритет | LLM, правила по ключевым словам |
| Enricher | Найти домен компании и контакты | Hunter.io API, Apollo.io, Snov.io, поиск по сайту |
| CV Tailor | Собрать CV под вакансию без выдумок | LLM, шаблоны, PDF-рендер, валидатор фактов |
| Copywriter | Подготовить письмо, DM и ответы формы | LLM, шаблоны по каналам |
| Compliance Reviewer | Проверить риски, стоп-листы, лимиты | Правила, LLM-ревью, журнал действий |
| Executor | Выполнить одобренное действие | Gmail API/SMTP, браузер, Telethon, LinkedIn handoff |
| Tracker | Вести CRM, follow-up и метрики | SQLite/Postgres, календарь, уведомления |

## 5. Источники вакансий для Scout

### 5.1 API и RSS

| Источник | Доступ | Примечание |
|---|---|---|
| hh.ru | Официальный API | Поиск с фильтром remote, отклики через API |
| RemoteOK | Публичный API | Международный remote |
| WeWorkRemotely | RSS | Международный remote |
| Habr Career | Веб-страницы | Парсинг через браузер или fetch |
| Djinni, DOU | Веб-страницы/RSS | EU/Украина remote |
| Adzuna, JSearch, SerpAPI | Платные API | Агрегаторы, если не хватает источников |
| Greenhouse, Lever, Ashby | Публичные job boards | Прямые вакансии компаний по списку |
| LinkedIn, Wellfound, getmatch | Браузерный агент | Нет удобного API, только через браузер Orca |

### 5.2 Telegram

- Telethon мониторит список каналов и чатов.
- Фильтр по ключевым словам и стоп-словам.
- Парсинг контакта из текста поста: `@username`, email, ссылка на форму.

### 5.3 Добавление нового сайта

1. Определить способ доступа: API, RSS, HTML.
2. Написать адаптер с интерфейсом `search(query) -> list[RawVacancy]`.
3. Добавить тесты на парсинг и дедупликацию.
4. Подключить в конфиг Scout.

## 6. Стадии пайплайна

### 6.1 Discovery

- Вход: профиль поиска, ключевые слова, список источников.
- Выход: сырые вакансии с URL, текстом, датой.
- Запуск: по расписанию каждые 60 минут и по требованию.

### 6.2 Normalization и dedupe

- Вход: сырые вакансии.
- Выход: объект `Vacancy`.
- Правила: канонизация URL, хэш `company + title + URL`, объединение дублей из разных источников.
- Схема `Vacancy`:

```json
{
  "id": "uuid",
  "title": "",
  "company": "",
  "source": "hh|telegram|remoteok|...",
  "url": "",
  "description": "",
  "stack": [],
  "location": "",
  "timezone": "",
  "salary": "",
  "contact_hint": {"type": "email|telegram|form|none", "value": ""},
  "posted_at": "",
  "hash": ""
}
```

### 6.3 Matching и scoring

- Правила матчинга: ключевые слова обязательны, стоп-слова исключают.
- LLM-скор по шкале 0–100: стек, уровень, формат, регион, зарплата.
- Порог по умолчанию: 70. Ниже порога вакансия архивируется.
- Приоритет: прямой контакт в вакансии выше, чем форма на сайте.

### 6.4 Enrichment

- Вход: вакансия с названием компании и доменом или без него.
- Найти домен: ссылка вакансии, сайт компании, поиск, LinkedIn-страница.
- Найти контакты:
  - Hunter.io Domain Search: сотрудники и отделы.
  - Hunter.io Email Finder: email по имени и домену.
  - Hunter.io Email Verifier: проверка доставляемости.
  - Альтернативы: Apollo.io, Snov.io, Findymail, Tomba.
  - Поиск по сайту компании: страницы Contacts, Team, Careers.
- Целевые роли: recruiter, talent acquisition, CTO, VP Engineering, Head of Engineering, founder.
- Приоритет контактов: recruiter по вакансии → hiring manager → founder → общий email.
- Проверка: если нет уверенности в email, не использовать канал.
- Выход: список `Contact` с источником и confidence.

```json
{
  "id": "uuid",
  "vacancy_id": "uuid",
  "name": "",
  "role": "",
  "email": "",
  "telegram": "",
  "linkedin_url": "",
  "source": "hunter.io|site|vacancy|apollo",
  "confidence": 0.9,
  "verified": true
}
```

### 6.5 Генерация артефактов

- **CV под вакансию:**
  - База: структурированный профиль (YAML/JSON) и мастер-CV на RU и EN.
  - LLM меняет summary, порядок навыков и акценты.
  - Запрещено добавлять компании, даты, технологии и достижения вне базы.
  - Валидатор сверяет результат с базой.
  - Рендер в PDF и DOCX.
- **Сопроводительное письмо:**
  - 3–5 предложений под конкретную вакансию и компанию.
  - Ссылка на релевантный опыт и портфолио.
  - Без шаблонной лести и неподтверждённых заявлений.
- **Ответы для формы:**
  - Генерация ответов на стандартные поля: зарплата, срок выхода, легальность работы, английский.
- **Telegram DM:** короткое сообщение с указанием вакансии и ссылкой на профиль.
- **LinkedIn note:** до 300 символов, готовый текст для ручной отправки.
- **Email:** тема, тело, вложение CV, подпись.

### 6.6 Human approval gate

Пользователь видит карточку вакансии и пакет действий:

- вакансия, компания, источник, score;
- контакт, роль, источник и confidence;
- выбранный канал и причина выбора;
- тексты письма/DM и diff CV относительно базы;
- риск-флаги: непроверенный email, лимит канала, стоп-лист;
- кнопки: Approve, Edit, Regenerate, Skip, Snooze.

Правила апрува:

- Пакет нельзя отправить частично без пометки approve.
- Форма и Telegram/LinkedIn требуют отдельного подтверждения.
- Массовый апрув доступен только для email с проверенным контактом.
- Все решения пишутся в журнал с временем и версией артефактов.

### 6.7 Execution adapters

| Канал | Реализация | Ограничения |
|---|---|---|
| Email | Gmail API или SMTP/Resend | Лимит 20–30 писем в день, plain text, opt-out строка |
| Форма | Браузер Orca или Playwright | Prefill полей, upload CV, скриншот подтверждения |
| HH отклик | hh.ru API | Требуется OAuth-токен пользователя |
| Telegram DM | Telethon, отдельный аккаунт | Только явный контакт из вакансии, лимит 5–10 в день |
| Telegram комментарий | Ответ в канале/чате | Только если канал это допускает |
| LinkedIn | Assistant handoff | Открыть профиль и показать текст, отправляет пользователь |

Правила отправки:

- Проверять `do_not_contact` и `already_contacted` перед отправкой.
- Идемпотентный ключ: `vacancy_id + contact_id + channel`.
- Пауза между отправками и соблюдение лимитов канала.
- При CAPTCHA, блокировке или ошибке входа — остановить канал и уведомить пользователя.

### 6.8 Tracking и follow-up

- Статусы: `found`, `matched`, `enriched`, `draft_ready`, `approved`, `sent`, `replied`, `interview`, `rejected`, `skipped`.
- Автоматически определять ответы через Gmail API или IMAP.
- Напоминание о follow-up через 3–5 рабочих дней.
- Максимум 2 follow-up на контакт.
- При ответе или отказе — остановить последовательность.
- Еженедельный отчёт: воронка по источникам и каналам, конверсия ответа.

## 7. Схема данных (MVP, SQLite)

```sql
CREATE TABLE vacancies (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  company TEXT,
  source TEXT NOT NULL,
  url TEXT NOT NULL,
  description TEXT,
  score INTEGER,
  status TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE contacts (
  id TEXT PRIMARY KEY,
  vacancy_id TEXT NOT NULL REFERENCES vacancies(id),
  name TEXT,
  role TEXT,
  email TEXT,
  telegram TEXT,
  linkedin_url TEXT,
  source TEXT,
  confidence REAL,
  verified INTEGER DEFAULT 0
);

CREATE TABLE artifacts (
  id TEXT PRIMARY KEY,
  vacancy_id TEXT NOT NULL,
  contact_id TEXT,
  type TEXT NOT NULL,
  path TEXT NOT NULL,
  version INTEGER NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE approvals (
  id TEXT PRIMARY KEY,
  artifact_id TEXT NOT NULL,
  decision TEXT NOT NULL,
  decided_at TEXT NOT NULL,
  comment TEXT
);

CREATE TABLE actions (
  id TEXT PRIMARY KEY,
  vacancy_id TEXT NOT NULL,
  contact_id TEXT,
  channel TEXT NOT NULL,
  idempotency_key TEXT UNIQUE NOT NULL,
  status TEXT NOT NULL,
  sent_at TEXT,
  response_at TEXT,
  error TEXT
);

CREATE TABLE suppressions (
  email TEXT PRIMARY KEY,
  reason TEXT,
  created_at TEXT NOT NULL
);
```

## 8. Технологический стек

- Python 3.12+ как основной язык пайплайна.
- Telethon для Telegram.
- httpx + Pydantic для API и валидации.
- SQLite на MVP, Postgres при масштабировании.
- Gmail API с OAuth, минимальные scopes.
- Браузерная автоматизация: Orca browser CLI или Playwright.
- LLM: текущая модель через внутренний провайдер.
- Планировщик: cron или APScheduler.
- Апрув: локальная веб-панель или Telegram-бот с кнопками.

## 9. Воронка и лимиты

| Метрика | Цель |
|---|---|
| Найдено вакансий в день | 20–50 |
| Прошли матчинг (score ≥ 70) | 5–15 |
| Готово пакетов на апрув в день | 5–10 |
| Email-откликов в день | до 20–30 |
| Форм в день | до 5–10 |
| Telegram DM в день | до 5–10 |
| LinkedIn | вручную, 10–20 в неделю |
| Follow-up | 1–2 на контакт |
| Цель откликов в неделю | 10–15 на рынок |

## 10. Безопасность и комплаенс

- Секреты в `.env` или macOS Keychain, не в git.
- OAuth-токены с минимальными правами.
- Журнал всех действий и апрувов.
- Стоп-лист компаний, контактов и доменов.
- В письмах: кто отправитель, почему пишет, как отказаться.
- Не покупать и не пересылать базы контактов.
- Учитывать GDPR и локальные правила при холодных письмах.
- LinkedIn: ручная отправка, без авто-кликов и массовых DM.
- Telegram: отдельный аккаунт, только явные контакты, без рассылок.
- Не выдумывать опыт и навыки в CV.

## 11. Этапы внедрения

| Этап | Срок | Результат |
|---|---|---|
| 1. Discovery MVP | Неделя 1–2 | hh.ru, RemoteOK, RSS, Telegram-мониторинг, SQLite, скоринг |
| 2. Approval + Email | Неделя 2–3 | Карточки на апрув, генерация CV и письма, Gmail API |
| 3. Enrichment | Неделя 3–4 | Hunter.io, домены, контакты, верификация |
| 4. Forms + Tracking | Неделя 4–5 | Автозаполнение форм, CRM, follow-up, отчёты |
| 5. TG + LinkedIn assist | Неделя 5–6 | Telegram DM по явным контактам, ручной LinkedIn handoff |
| 6. Масштабирование | Неделя 6+ | Новые источники, A/B, оптимизация конверсии |

## 12. Стоимость

| Статья | Ориентир |
|---|---|
| Hunter.io | Free 25 поисков/мес; платный старт ~$34–49/мес |
| Apollo.io | Free tier, платные планы дороже |
| Gmail API / SMTP | Бесплатно в пределах лимитов |
| HH API, RemoteOK, RSS | Бесплатно |
| LLM | По токенам, на потоке 5–10 пакетов в день незначительно |
| Telegram | Бесплатно, нужен номер для аккаунта |
| TGStat | Один месяц для подбора каналов |

Рекомендация: начать с бесплатных лимитов Hunter и Apollo, платный тариф подключить при нехватке квоты.

## 13. Риски и ограничения

- Hunter.io не находит контакты в маленьких компаниях и закрытых доменах.
- Часть форм закрыта CAPTCHA или антибот-защитой.
- LinkedIn ограничивает автоматизацию и может заблокировать аккаунт.
- Telegram ограничивает незнакомые DM и рассылки.
- Холодные письма влияют на репутацию домена при высокой частоте.
- Качество CV-адаптации требует проверки на первых 10–20 примерах.
- Апрув каждого действия может стать узким местом при больших объёмах.

## 14. Открытые вопросы

1. Какой почтовый провайдер: Gmail или отдельный домен?
2. Нужен ли авто-отклик на hh.ru через OAuth?
3. Готовы ли использовать отдельный номер для Telegram-аккаунта агента?
4. Какой стартовый лимит писем в день комфортен?
5. Нужен ли трекер в Notion или достаточно локальной веб-панели?
6. Какие компании и роли добавить в стоп-лист?
