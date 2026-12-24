# 0011 — KZ local parsers: jobs-json-v1, bounded fetch и чистые адаптеры

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `007-career-ops-profile-kz`
- **Спека:** `ongoing/P1-007-career-ops-profile-kz/spec.md`

## Контекст

career-ops должен читать KZ-источники (hh.kz, Astana Hub, WorkBench и
нормализованный Telegram-фид) без форка внешнего checkout, без новых
зависимостей и без обхода капчи/логина (FR-705..FR-709, FR-713, FR-708,
SC-702, SC-703). Парсеры запускаются из `career-ops/local/kz/`, но исходники
живут в `career-ops-kz/local/kz/` и копируются setup-скриптом. Тесты должны
быть офлайн, а системный `python3` — 3.9+ без pytest и сторонних пакетов.

## Решение

- `local/kz/kz_jobs.py` — чистая stdlib-библиотека без сети и CLI:
  канонизация URL, нормализация/фильтрация/дедупликация вакансий,
  `jobs-json-v1` сериализация, разбор JSON hh/Telegram и HTML-карточек,
  проверка captcha/blocked-страниц, построение ограниченных URL страниц.
  Она не импортирует FastAPI/SQLAlchemy/модули приложения и `urllib.request`.
- `local/kz/kz_http.py` — тонкий stdlib-адаптер границы ввода-вывода:
  чтение файла, разбор JSON, `urllib.request` с таймаутом, лимитом байт и
  `User-Agent`, проверка границ `--max-pages`/`--timeout`. Токены/cookies не
  передаются и не логируются.
- Четыре CLI-скрипта (`hh-kz-jobs.py`, `astana-hub-jobs.py`,
  `workbench-kz-jobs.py`, `telegram-kz-feed.py`) — тонкие адаптеры: разбирают
  аргументы, читают `--input` (офлайн-фикстура) или делают bounded HTTP fetch,
  вызывают `kz_jobs`, печатают только валидный `jobs-json-v1` в stdout и
  возвращают 0; при любой ошибке — одна строка в stderr, ненулевой exit и
  пустой stdout (никакого частичного JSON/stack trace).
- CLI-контракт: `--input PATH`, `--base-url URL`, `--max-pages N` (1..3,
  hard cap в коде), `--timeout S` (1..60, default 10),
  `--remote-only`/`--all` для WorkBench. hh использует публичный API с
  `area=40`, `host=hh.kz`, `per_page<=20` и `page<=max_pages`; Astana Hub
  ищет ссылки `/ru/vacancy/...`; WorkBench — `/job/...`, по умолчанию
  remote-only + title keywords, `--all` отключает только remote-фильтр.
- Ошибки/капча/логин: HTTP 401/403/429, Cloudflare/challenge-страницы,
  `errors[].type=captcha`, пустой/неожиданный HTML и невалидный JSON
  завершают парсер ненулевым кодом с понятным сообщением; обход капчи и
  повтор с подменой заголовков не выполняется.
- Telegram-фид читается только из файла: `--input` → `$KZ_TELEGRAM_FEED` →
  `backend/data/feeds/telegram-kz.json` относительно корня репозитория;
  поддерживаются массив, `{"items":[...]}` и `{"jobs":[...]}`; поля
  `channel` и `message_url` сохраняются в job-объекте. Live-скрейпинг
  Telegram не делается.
- Вывод детерминирован: нормализованные job-объекты сортируются по
  каноническому URL, JSON сериализуется с `sort_keys=True` и завершается
  переводом строки; дубли внутри запуска схлопываются.

## Альтернативы

- **Provider-модуль в career-ops/providers:** отклонено; меняет внешний
  checkout и требует upstream-вклада, вне scope P1-007.
- **Импортировать backend-парсеры P1-005:** отклонено; создаёт связность с
  backend и запрещёнными файлами; контракт — файл/JSON `jobs-json-v1`.
- **Использовать requests/httpx/BeautifulSoup:** отклонено; новые зависимости
  запрещены, парсеры должны работать на system `python3` 3.9+.
- **Молча возвращать `[]` при капче/ошибке:** отклонено; маскирует сбой
  источника и нарушает FR-708/SC-702.
- **Автоматически обходить Cloudflare/капчу:** отклонено; запрещено
  требованиями и конституцией.

## Последствия

- Новые источники KZ добавляются как отдельный thin CLI + помощь в
  `kz_jobs.py`/`kz_http.py` по тому же контракту `jobs-json-v1` (Taylor.kz/
  Staffing.kz/Young&Junior — P2 follow-up, в 007 не реализуются).
- Живые Astana Hub/WorkBench могут отвечать 403/Cloudflare: парсер завершается
  ошибкой без обхода; пользователь может использовать нормализованный фид
  или обновить селекторы/локальный парсер по мере изменения сайтов.
- Изменения формата `jobs-json-v1` требуют синхронного обновления
  `ongoing/P1-007-career-ops-profile-kz/contracts/jobs-json-v1.md` и тестов.

## Ссылки в коде

- `career-ops-kz/local/kz/kz_jobs.py::ParserError`, `normalize_job`,
  `prepare_jobs`, `emit_jobs`, `parse_hh_payload`,
  `parse_telegram_feed_payload`, `parse_vacancy_cards` — чистая логика и
  контракт вывода.
- `career-ops-kz/local/kz/kz_http.py::fetch_text`, `read_text_file`,
  `parse_json_text`, `validate_limits` — граница ввода-вывода и лимиты.
- `career-ops-kz/local/kz/hh-kz-jobs.py::main`,
  `astana-hub-jobs.py::main`, `workbench-kz-jobs.py::main`,
  `telegram-kz-feed.py::main` — CLI-адаптеры.

## Связанные ADR

- `docs/adr/0010-007-career-ops-kz-templates-and-setup.md` — шаблоны и
  раскладка KZ-пакета.
- `docs/adr/0013-007-kz-canonical-url-dedup.md` — канонический URL, дедуп и
  детерминированный вывод.
