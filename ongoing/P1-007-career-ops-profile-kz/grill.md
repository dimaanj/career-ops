# Grilling: 007 — Настройка career-ops под профиль и KZ-адаптеры

**Дата:** 2026-12-24
**Статус:** решения и рекомендуемые дефолты зафиксированы; подтверждаются на гейте
**Approve plan**.

## Раунд 1 — Профиль и приватность

**Q1.1 — Откуда брать факты для `cv.md` и `config/profile.yml`?**
➡️ Только из реального CV и ответов пользователя. Шаблоны и инструкции кладём в
`career-ops-kz/`, реальные файлы — в локальный `career-ops/` (он в `.gitignore`).
**Решение:** CV предоставлен:
`/Users/Dzmitry_Tamashevich/work/smn/career-docs/2026-12-interview-prep/01-cv/cv-fullstack-2026-12-en.md`
(рядом есть RU-версия `cv-fullstack-2026-12-ru.md`, но её чтение/заполнение — действие
пользователя T719). В репозитории только шаблоны; агент не выдумывает компании, даты,
метрики и навыки; пустые места помечаются `TODO`. Персональные контакты из CV не
коммитятся и не передаются implementer-воркеру.

**Q1.2 — Какой профиль и таргеты?**
➡️ Fullstack (TypeScript, React, Next.js, Node.js, NestJS), Middle+/Senior; рынок
Казахстан (Алматы/Астана, удалённо) и международный remote.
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

**Q1.5 — Какие файлы обязательны для career-ops?**
➡️ `cv.md`, `config/profile.yml`, `modes/_profile.md`, `portals.yml`.
**Решение:** создаются setup-скриптом из `career-ops-kz/templates/`; проверки:
`node doctor.mjs --cli opencode` и `node validate-portals.mjs`.

## Раунд 2 — KZ-источники в career-ops

**Q2.1 — Как добавить hh.kz в career-ops?**
➡️ Через local parser (`scan_method: local_parser`), который печатает `jobs-json-v1` в
stdout.
**Решение:** `career-ops-kz/local/kz/hh-kz-jobs.py`; публичный поиск
`area=40`, `host=hh.kz`, ключевые слова из профиля; при отсутствии токена — публичный
поиск с обработкой капчи (ошибка/ненулевой выход), не обход капчи; в первой волне
парсер не зависит от backend-модулей P1-005 и использует только stdlib.

**Q2.2 — Какие ещё KZ-источники добавить?**
➡️ Astana Hub (`astanahub.com/ru/vacancy`), WorkBench.kz, Telegram-лента из backend
(каналы KZ).
**Решение:** local parsers `astana-hub-jobs.py`, `workbench-kz-jobs.py`,
`telegram-kz-feed.py` (читает нормализованный JSON-фид backend по пути из аргумента
или env); все печатают `jobs-json-v1` с `title`, `url`, `company`, `location`,
`postedAt` (опционально), `description` (опционально). Taylor.kz/Staffing.kz/Young&Junior
в первую волну не входят (см. решения ниже).

**Q2.3 — Почему local parser, а не provider-модуль career-ops?**
➡️ Быстрее, не требует форка и не меняет сам `career-ops/`.
**Решение:** local parser в `career-ops/local/kz/` (gitignored в career-ops); исходники
храним в нашем репо `career-ops-kz/local/kz/` и копируем setup-скриптом. Provider-модуль
в `career-ops/providers/` — только если захотим upstream-вклад (вне scope).

**Q2.4 — Как проверять парсеры?**
➡️ Фикстуры + dry-run без сети и живой smoke с ограничением страниц.
**Решение:** pytest-тесты на парсеры с fixture HTML/JSON, запуск через `--input` без сети;
`node validate-portals.mjs` на сгенерированном `portals.yml`; ограниченный `node scan.mjs`
— smoke на временном career-ops root (без реальных ПДн); проверка, что дубли не
появляются.

## Раунд 3 — Workflow и интеграция с Mini App

**Q3.1 — Нужно ли синхронизировать KZ-вакансии в нашу SQLite-БД?**
➡️ Да, как единый источник правды для Mini App; но в P1-007 backend не меняется.
**Решение:** 007 даёт local parsers и контракт нормализованного Telegram JSON-фида;
backend-интеграции и запись в SQLite остаются в P1-005. Дедупликация в career-ops — по
каноническому URL/внешнему id; двусторонняя синхронизация статусов в 007 не делается.

**Q3.2 — Нужны ли отдельные архетипы/резюме под KZ?**
➡️ Да: RU-версия CV для местных компаний и EN-версия для международных/Astana Hub.
**Решение:** в шаблоне `profile.yml` и `cv.md` два сегмента/блока (KZ local и
International remote, RU/EN); отдельный закоммиченный файл CV с реальными данными не
создаём. Реальное заполнение локального `career-ops/cv.md`/`profile.yml` — T719/T720,
действие пользователя, не воркера.

**Q3.3 — Какие проверки готовности?**
➡️ `doctor --cli opencode` без незакрытых user-блокеров (кроме optional),
`validate-portals`, пробный scan, проверка отсутствия выдуманных фактов в tailored CV.
**Решение:** чек-лист в `career-ops-kz/README.md`; для воркера обязательны unit-тесты на
фикстурах, `python3 -m pytest career-ops-kz/tests`, `./scripts/check.sh`,
`git diff --check`; проверка `doctor`/`validate-portals` выполняется на временном
disposable root или существующем checkout без изменения пользовательских данных.

## Итоговые решения grill (рекомендуемые, подтверждаются Approve plan)

1. **Telegram-каналы первой волны:** `@workitkz` + локальный нормализованный JSON-фид
   (путь по `--input`/`KZ_TELEGRAM_FEED`); остальные каналы добавляются в фид/конфиг
   пользователем без изменения кода. Live-скрейпинг Telegram не делаем.
2. **Taylor.kz / Staffing.kz / Young&Junior:** вне первой волны; добавляются как
   отдельные local parser по тому же контракту `jobs-json-v1` при появлении стабильных
   публичных страниц (P2 follow-up).
3. **Синхронизация статусов:** MVP — только одностороннее чтение источников и дедуп по
   каноническому URL/внешнему id; двусторонний sync с tracker — P2 follow-up.
4. **RU/EN CV:** один шаблон `cv.md` с RU/EN секциями и два сегмента в профиле; реальные
   значения пользователь заполняет локально (T719/T720).
5. **Зависимости:** local parsers — только Python stdlib (совместимо с system
   `python3` 3.9+), без импорта backend и без сетевых вызовов в тестах.
6. **Приватность:** `career-ops/` остаётся gitignored; в репо только шаблоны/фикстуры
   без ПДн; реальные CV, контакты и токены не коммитятся и не передаются воркеру.
7. **Границы файлов:** 007 меняет только `career-ops-kz/**`,
   `scripts/setup-career-ops.sh`, `ongoing/P1-007-career-ops-profile-kz/**` и новые
   ADR `docs/adr/NNNN-007-*.md`; `backend/**`, `frontend/**`, `.github/**`,
   `scripts/check.sh`, `README.md`, `ORCHESTRATION.md`, `docs/HOW_TO_RUN_SPECS.md`,
   `docs/adr/README.md` не меняются.
