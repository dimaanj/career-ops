# Grilling: 007 — Настройка career-ops под профиль и KZ-адаптеры

**Дата:** 2026-12-24
**Статус:** рекомендуемые решения зафиксированы; ⚠️ пункты требуют подтверждения.

## Раунд 1 — Профиль и приватность

**Q1.1 — Откуда брать факты для `cv.md` и `config/profile.yml`?**
➡️ Только из реального CV и ответов пользователя. Шаблоны и инструкции кладём в
`career-ops-kz/`, реальные файлы — в локальный `career-ops/` (он в `.gitignore`).
**Решение:** CV предоставлен:
`/Users/Dzmitry_Tamashevich/work/smn/career-docs/2026-12-interview-prep/01-cv/cv-fullstack-2026-12-en.md`.
В нашем репозитории лежат только шаблоны; агент не выдумывает компании, даты, метрики и
навыки; пустые места помечаются `TODO`. Персональные контакты из CV не коммитятся.

**Q1.2 — Какой профиль и таргеты?**
➡️ Fullstack (TypeScript, React, Next.js, Node.js, NestJS), Middle+/Senior; рынок Казахстан
(Алматы/Астана, удалённо) и международный remote.
**Решение:** `target_roles.primary`: Fullstack Engineer (TypeScript/React/Node.js),
Senior Frontend Engineer (React/Next.js), Node.js/NestJS Backend Engineer; вторичный
стек — Java/Spring (опыт 2019–2021) как дополнительный бонус. Языки RU/EN.

**Q1.3 — Что писать про гражданство и релокацию?**
➡️ Гражданин Беларуси (ЕАЭС), разрешение на работу в Казахстане не требуется
(ст. 97 Договора о ЕАЭС), готов к релокации в Алматы/Астану или удалённо.
**Решение:** добавить в `cv.md` и `config/profile.yml` блок `authorization`/строку
готовности; в письмах использовать как преимущество, без чувствительных деталей.

**Q1.4 — Какая целевая компенсация?**
➡️ $4 000 net в месяц по трудовому договору в Казахстане.
**Решение:** в `config/profile.yml` зафиксировать:
- цель: `4000 USD net/month`;
- обычная компания: просить ~`5100 USD gross/month` (~2 350 000 ₸);
- резидент Astana Hub: просить ~`4530 USD gross/month` (~2 090 000 ₸);
- основание: гражданство Беларуси (ЕАЭС), трудовой договор без разрешения на работу;
  у Astana Hub льготы по налогам/взносам.

**Q1.4 — Какие файлы обязательны для career-ops?**
➡️ `cv.md`, `config/profile.yml`, `modes/_profile.md`, `portals.yml`.
**Решение:** генерируются/копируются setup-скриптом из `career-ops-kz/templates/`;
проверка `node doctor.mjs --cli opencode` и `node validate-portals.mjs`.

## Раунд 2 — KZ-источники в career-ops

**Q2.1 — Как добавить hh.kz в career-ops?**
➡️ Через local parser (`scan_method: local_parser`), который использует наш backend-адаптер
hh.kz и печатает `jobs-json-v1` в stdout.
**Решение:** `career-ops-kz/local/kz/hh-kz-jobs.py`; запросы `area=40`, `host=hh.kz`,
ключевые слова из профиля; при отсутствии токена — публичный поиск с обработкой капчи
(ошибка/алерт), не обход капчи.

**Q2.2 — Какие ещё KZ-источники добавить?**
➡️ Astana Hub (`astanahub.com/ru/vacancy`), WorkBench.kz, Telegram-лента из backend
(каналы KZ), при необходимости Taylor.kz/Staffing.kz как агрегаторы.
**Решение:** local parsers `astana-hub-jobs.py`, `workbench-kz-jobs.py`,
`telegram-kz-feed.py` (читает нормализованный JSON-фид backend), `taylor-kz-jobs.py`
опционально; все печатают `jobs-json-v1` с `title`, `url`, `company`, `location`,
`postedAt`, `description`.

**Q2.3 — Почему local parser, а не provider-модуль career-ops?**
➡️ Быстрее, не требует форка и переиспользует backend-адаптеры, которые уже умеют
нормализацию, дедупликацию и лимиты.
**Решение:** local parser в `career-ops/local/kz/` (gitignored в career-ops); исходники
храним в нашем репо `career-ops-kz/local/kz/` и копируем setup-скриптом. Provider-модуль
в `career-ops/providers/` — только если захотим upstream-вклад.

**Q2.4 — Как проверять парсеры?**
➡️ Фикстуры + dry-run без сети и живой smoke с ограничением страниц.
**Решение:** unittest/pytest на парсеры с fixture HTML/JSON; `node validate-portals.mjs`;
`node scan.mjs` с ограниченным набором; проверка, что дубли не появляются.

## Раунд 3 — Workflow и интеграция с Mini App

**Q3.1 — Нужно ли синхронизировать KZ-вакансии в нашу SQLite-БД?**
➡️ Да, как единый источник правды для Mini App; career-ops читает/пишет свои markdown/TSV.
**Решение:** backend worker тянет hh.kz/Astana Hub/Telegram и сохраняет `vacancies`;
career-ops scan читает те же источники через local parsers; дедупликация по URL/внешнему id
на обеих сторонах; синхронизация статусов — через export JSON или общий ключ URL
(позже — двусторонний sync, сейчас MVP — независимые представления).

**Q3.2 — Нужны ли отдельные архетипы/резюме под KZ?**
➡️ Да: RU-версия CV для местных компаний и EN-версия для международных/Astana Hub.
**Решение:** `cv.md` — основной RU/EN с двумя summary-блоками или два файла-варианта;
`config/profile.yml` — два target-сегмента: `KZ local` и `International remote`.

**Q3.3 — Какие проверки готовности?**
➡️ `doctor --cli opencode` без незакрытых user-блокеров (кроме optional), `validate-portals`,
пробный scan, проверка отсутствия выдуманных фактов в tailored CV.
**Решение:** чек-лист в `career-ops-kz/README.md`; отчет `doctor` сохраняется в задаче.

## Открытые вопросы

1. ⚠️ Какие KZ-каналы Telegram добавить первыми (кроме `@workitkz`)?
2. ⚠️ Нужен ли Taylor.kz/Staffing.kz/Young&Junior в первой волне?
3. ⚠️ Нужна ли двусторонняя синхронизация статусов с career-ops tracker или достаточно общего URL-дедупа?
4. ⚠️ Нужна ли отдельная RU-версия CV (сейчас есть EN-версия; RU-блок можно собрать из того же CV).

Решено: CV предоставлен (см. Q1.1), стек и вилка компенсации зафиксированы (Q1.2–Q1.4).
