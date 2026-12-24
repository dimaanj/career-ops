# Выбор агентов для поиска работы: Беларусь → Казахстан + международный remote

**Дата:** 2026-12-23
**Профиль:** Fullstack (TypeScript, React, Next.js, Node.js, NestJS), Middle+/Senior.
Вторичный стек: Java/Spring (опыт 2019–2021).
**CV:** `/Users/Dzmitry_Tamashevich/work/smn/career-docs/2026-12-interview-prep/01-cv/cv-fullstack-2026-12-en.md`
**Гражданство:** Беларусь, ЕАЭС
**Цель:** работа в Казахстане (релокация в Алматы/Астану или remote) и международный remote
**Связанные документы:** `remote-job-search-spec.md`, `outreach-pipeline-spec.md`, `telegram-mini-app-spec.md`

## 1. Ключевой контекст для Казахстана

Беларусь входит в ЕАЭС. Граждане ЕАЭС работают в Казахстане по обычному трудовому договору без разрешения на работу и вне квоты (ст. 97 Договора о ЕАЭС). Это сильный аргумент для работодателя.

Что нужно учитывать в поиске и переезде:

- В резюме и письме указывать: «Гражданин Беларуси, ЕАЭС. Разрешение на работу в Казахстане не требуется. Готов к релокации в Алматы/Астану или удалённой работе».
- Работодатель регистрирует трудовой договор в ЕСУТД.
- Для длительного проживания нужны ИИН, уведомление о прибытии, медстраховка, РВП и дактилоскопия.
- Правила миграции меняются. Перед переездом проверить актуальные требования в МВД РК или у миграционного юриста.
- Английский и русский языки: для местных компаний достаточно русского, для международных нужен английский.
- Разница часовых поясов: Казахстан UTC+5/+6, Беларусь UTC+3. Удобно для удалённой работы.

## 1.1. Целевая компенсация

Цель: **$4 000 net в месяц** по трудовому договору в Казахстане.

| Работодатель | Нужно просить gross | В тенге |
|---|---|---|
| Обычная компания | ~$5 100 gross | ~2 350 000 ₸ |
| Резидент Astana Hub | ~$4 530 gross | ~2 090 000 ₸ |

Основание: гражданин Беларуси (ЕАЭС) работает по трудовому договору без разрешения на
работу; у резидентов Astana Hub льготы по налогам/взносам, поэтому gross-запрос ниже.

## 2. Где искать вакансии в Казахстане

| Источник | Тип доступа | Комментарий |
|---|---|---|
| hh.kz | Официальный HeadHunter API (`https://api.hh.ru/`, `host=hh.kz`, регион `area=40`) | Основной источник. Есть поиск вакансий и отклики через OAuth |
| enbek.kz | Государственная электронная биржа труда | Официальные вакансии, в том числе от крупных работодателей |
| Astana Hub | `astanahub.com/ru/vacancy` | Вакансии IT-парка и резидентов, около 400 позиций |
| WorkBench.kz | Веб-сайт | Около 400+ IT-вакансий, есть фильтр «удалённо» |
| Staffing.kz | Веб-сайт | IT-вакансии напрямую с сайтов компаний |
| Taylor.kz | Агрегатор | Собирает 6 000+ вакансий из 12 источников, включая hh.kz и Telegram |
| LinkedIn | Браузер/ручной поиск | Международные компании и рекрутеры в Казахстане |
| Telegram `@workitkz` | Telethon | IT-вакансии Казахстана, 37,5 тыс. подписчиков. Обсуждения: `@itmankz` |
| Карьерные страницы компаний | Браузер/API ATS | Kaspi.kz, Kolesa Group, Halyk, Forte, Beeline, inDrive, Chocofamily и другие |
| Международный remote | API/RSS | RemoteOK, WeWorkRemotely, Wellfound, Greenhouse/Lever/Ashby |

Вывод: ни один готовый западный агент по умолчанию не покрывает hh.kz, enbek.kz, Astana Hub и локальные Telegram-каналы. Нужен собственный адаптер источников.

## 3. Шорт-лист агентов

Оценка по критериям: покрытие международного рынка, пригодность для Казахстана, зрелость, безопасность, human-in-the-loop.

| Агент | Тип | Сильные стороны | Ограничения | Вердикт |
|---|---|---|---|---|
| [career-ops](https://github.com/career-ops-hq/career-ops) | Agent Skill + CLI, MIT, 90k+ звёзд | Поддержка OpenCode/Codex/Claude Code, скоринг 1–5, ATS-CV, cover letter, охота за контактами, трекер, truth-check, не отправляет без вас | Нет hh.kz и KZ-бордов по умолчанию; нужен кастомный provider | **Основной движок** |
| [ScoutJobs](https://github.com/ZoolCoder/scoutjobs) | Agent Skills + Go CLI + локальный дашборд, MIT | 33 навыка, дашборд, Kanban, e-mail отклик с подтверждением, календарь, inbox-sync, learning loop, импорт любых JSON/RSS | Мало звёзд (7), проект молодой; e-mail только через SMTP | **Сильный второй кандидат** |
| [OpenApply](https://github.com/nturl/openapply) | MCP-сервер, MIT | 8 700+ бордов, truth guard и voice guard, approval-код на отправку, заполнение Greenhouse/Lever/Ashby, локальный дашборд | Очень новый (10 звёзд, 4 коммита), нет KZ-источников, Node 22.13+ | **Подключить как MCP для global remote** |
| [JobFoundry](https://github.com/Covai-Labs/JobFoundry) | Локальный сервис + расширение браузера, AGPL-3.0 | Захват вакансий из 42+ бордов, дедупликация, скоринг локальными LLM (Ollama), Kanban, MCP, PDF | AGPL, мало звёзд (13), основной сценарий — браузерный захват, не API | **Опционально: захват сайтов без API** |
| [ResumeSkills](https://github.com/Paramchoudhary/ResumeSkills) | 20 инструкций-навыков, MIT, 3.7k звёзд | ATS-оптимизация, tailor, cover letter, LinkedIn, интервью, зарплата; без кода и сетевых вызовов | Нужен факт-контроль: часть навыков предлагает «оценивать» метрики; запретить выдумки | **Обязательный аддон к CV** |
| [ai-job-search](https://github.com/ai-job-search-dev/ai-job-search) | Python + LaTeX, MIT, ~67k звёзд | Скоринг 0–100 по измерениям, PDF-CV, cover letter, интервью | По умолчанию датские борды, тяжёлые зависимости, LinkedIn-гость нарушает ToS | Запасной вариант |
| [Roleflow](https://github.com/Deveshu04/roleflow) | Open-source агент + браузер | LinkedIn public + Greenhouse/Lever/Ashby, tailor CV, заполнение форм, approve-and-submit | Молодой проект, браузерная автоматизация хрупкая | Не первый выбор |
| [auto-apply-bot](https://github.com/Marcus-TG/auto-apply-bot) | Node + Claude + n8n | Двухэтапный скоринг, банк заранее одобренных буллетов, ATS-API | Сложнее в настройке, авто-отправка через браузер | Только как референс |
| [ApplyPilot](https://github.com/Pickle-Pixel/ApplyPilot) | Автономный 6-этапный пайплайн | Массовый поиск и отправка | Отправляет без явного апрува, нарушает ToS и риск бана | **Не использовать как есть** |
| [alvaro-martin/job-search](https://github.com/alvaro-martin/job-search) | LangGraph + Streamlit + SQLite | Русский язык, dealbreakers, скоринг, локальный запуск | Меньше функций, чем career-ops | Для простого RU-сценария |
| [spacecorps/open-apply](https://github.com/SpaceCorps/open-apply) | Rust CLI | Система учёта откликов, трекинг ответов, не отправляет за вас | Только учёт, без скоринга и CV | Опциональный трекер |

## 4. Рекомендуемая сборка

### 4.1 Основной контур

1. **career-ops** — скоринг вакансий, генерация CV и писем, трекер, поиск контактов.
2. **ResumeSkills** — точечно взять `job-description-analyzer`, `resume-tailor`, `resume-ats-optimizer`, `cover-letter-generator`, `linkedin-profile-optimizer`, `interview-prep-generator`.
3. **Собственный KZ-адаптер** (из наших спек) — hh.kz API, enbek.kz, Astana Hub, WorkBench.kz, Taylor.kz, Telegram через Telethon.
4. **OpenApply MCP** — для международного remote по ATS-бордам и как референс approval gate.
5. **Telegram Mini App / локальная панель** — единый экран статусов и апрувов.

### 4.2 Что даёт связка

| Шаг | Кто выполняет |
|---|---|
| Поиск KZ-вакансий | Наш Scout: hh.kz API (`host=hh.kz`, `area=40`), enbek.kz, Astana Hub, WorkBench, Taylor, Telegram |
| Поиск global remote | career-ops scanner + OpenApply MCP + RemoteOK/WeWorkRemotely RSS |
| Скоринг и gap-анализ | career-ops + `job-description-analyzer` |
| Tailor CV и письмо | career-ops + ResumeSkills с fact-lock |
| Поиск контактов | career-ops + Hunter.io (из `outreach-pipeline-spec.md`) |
| Апрув | Telegram Mini App / бот + локальная панель |
| Отправка | Gmail/SMTP, формы Greenhouse/Lever/Ashby, hh.kz отклик через OAuth |
| Трекинг и follow-up | career-ops tracker / ScoutJobs / наша SQLite |

### 4.3 Чего избегать

- Не использовать авто-отправку без апрува (ApplyPilot и подобные).
- Не автоматизировать LinkedIn массово: только ручной handoff или публичные списки.
- Не запускать 20 CV-скиллов вслепую: брать 5–6 и зафиксировать запрет на выдуманные факты.
- Не указывать в CV «готов к релокации» без гражданства/правового статуса: для Казахстана это преимущество ЕАЭС.

## 5. Правовая памятка для резюме и писем

Формулировка для CV/cover letter:

> Citizen of Belarus (EAEU). No work permit required in Kazakhstan under Article 97 of the EAEU Treaty. Ready to relocate to Almaty/Astana or work remotely.

Что подготовить до оффера:

1. Паспорт и ИИН.
2. Уведомление о прибытии (работодатель или принимающая сторона, в установленный срок).
3. Трудовой договор и регистрация в ЕСУТД работодателем.
4. Медстраховка.
5. РВП при пребывании дольше 90 дней.
6. Дактилоскопия для иностранцев старше 16 лет.

Источники: egov.kz, gov.kz, kazimmigration.kz, hr.enbek.kz. Проверять актуальность перед подачей.

## 6. План внедрения

| Этап | Срок | Результат |
|---|---|---|
| 1. Установить career-ops и ResumeSkills в OpenCode | 1 день | Рабочий скоринг и tailor CV |
| 2. Добавить KZ-провайдеры в Scout | 2–3 дня | hh.kz, Astana Hub, Telegram, WorkBench |
| 3. Настроить факт-лок и шаблоны CV RU/EN | 1–2 дня | Два мастер-CV и запрет выдумок |
| 4. Подключить OpenApply MCP для global remote | 1 день | 8 700+ бордов и approval gate |
| 5. Собрать дашборд апрувов | по `telegram-mini-app-spec.md` | Статусы и решения в одном месте |
| 6. Запустить пилот на 20 вакансиях | 1 неделя | Замер конверсии и правка фильтров |

## 7. Итоговая рекомендация

**Берём career-ops как основной агент.**
**Добавляем ResumeSkills для CV и интервью.**
**Пишем свой KZ-адаптер под hh.kz, enbek.kz, Astana Hub, WorkBench, Taylor и Telegram.**
**OpenApply MCP подключаем для международного remote и approval gate.**
**ScoutJobs и JobFoundry оставляем как альтернативы и источники идей.**
**Авто-отправку без подтверждения не используем.**

## 8. Источники

- career-ops: https://github.com/career-ops-hq/career-ops
- ScoutJobs: https://github.com/ZoolCoder/scoutjobs
- OpenApply: https://github.com/nturl/openapply
- JobFoundry: https://github.com/Covai-Labs/JobFoundry
- ResumeSkills: https://github.com/Paramchoudhary/ResumeSkills
- ai-job-search: https://github.com/ai-job-search-dev/ai-job-search
- Обзор агентов: https://devtoollab.com/blog/ai-job-search-agents
- hh.kz API: https://dev.hh.kz/
- HeadHunter API: https://api.hh.ru/openapi/en/redoc
- Astana Hub вакансии: https://astanahub.com/ru/vacancy
- WorkBench.kz: https://workbench.kz/
- Taylor.kz: https://taylor.kz/jobs
- Telegram IT Вакансии Казахстан: https://t.me/workitkz
- ЕАЭС и работа в Казахстане: https://egov.kz/cms/ru/articles/workpermit
- Миграционный статус ЕАЭС: https://kazimmigration.kz/rabota-eaes-bez-razresheniya-kz
