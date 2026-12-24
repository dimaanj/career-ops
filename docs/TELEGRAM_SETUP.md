# Telegram Mini App: локальный HTTPS-стенд

Этот документ описывает запуск реального Telegram Mini App через локальный
HTTPS-туннель Cloudflare Quick Tunnel. Он также содержит smoke-проверки и ручной
чек-лист для iOS, Android и Desktop.

**Статус ручного чек-листа (SC-402, T418): PENDING.** Его выполняет пользователь
с реальным тестовым ботом. Автоматические проверки в CI не подтверждают ручной
прогон на устройствах.

Архитектурное решение по туннелю: `docs/adr/0019-004-local-tunnel-cloudflared.md`.

## 1. Требования

- Telegram-аккаунт и доступ к `@BotFather`.
- `uv`, Python 3.12+ и Node.js/npm.
- `cloudflared` для HTTPS-туннеля.
- `curl` для smoke-скрипта.

Установите `cloudflared` по официальной инструкции:
<https://developers.cloudflare.com/tunnel/downloads/>.

## 2. Создание бота в @BotFather

1. Откройте `@BotFather` в Telegram.
2. Отправьте команду `/newbot`.
3. Задайте отображаемое имя и username бота.
4. Скопируйте токен бота в локальный `backend/.env` как `BOT_TOKEN`.
5. Не коммитьте `backend/.env` в git. Файл `.env` уже в `.gitignore`.
6. Не вставляйте токен в docs, issues, скриншоты, логи и сообщения в чатах.
7. Узнайте свой числовой Telegram ID и запишите его в
   `ALLOWED_TELEGRAM_IDS`. Несколько ID разделяйте запятой.
8. При желании запишите username бота как `BOT_NAME` в локальный `.env`.
   Приложение не читает `BOT_NAME`. Это заметка для документации, а не
   настройка авторизации.

Пустой `ALLOWED_TELEGRAM_IDS` закрывает доступ в строгом режиме API и в боте.

## 3. Переменные окружения

Скопируйте шаблон и заполните локальный файл:

```bash
cd backend
cp .env.example .env
```

| Переменная | Пример или дефолт | Назначение |
|---|---|---|
| `APP_ENV` | `staging` | Допустимы `development`, `staging`, `production`. Неизвестное значение или `production` с `DEV_MODE=true` ломают старт API и бота. |
| `DEV_MODE` | `false` | Реальный стенд работает без dev-заглушки. `true` допустим только для локальной разработки и тестов. |
| `BOT_TOKEN` | `<token-from-BotFather>` | Только локальный `backend/.env`. Нужен для HMAC-проверки `initData` и для Bot API. Не логируется и не коммитится. |
| `ALLOWED_TELEGRAM_IDS` | `<your-telegram-id>` | Список разрешённых Telegram ID через запятую. Пустой список = отказ всем в строгом режиме и в боте. |
| `APP_BASE_URL` | `https://<random>.trycloudflare.com` | Публичный HTTPS URL Mini App для кнопки `web_app`. При включённом боте должен начинаться с `https://`. |
| `ADMIN_CHAT_ID` | `<your-chat-id>` | Chat id владельца для существующих алертов и опциональных уведомлений об апрувах. |
| `TELEGRAM_BOT_ENABLED` | `false` | Дефолт `false`. При `true` отдельный процесс бота запускает polling. Флаг также включает Telegram-доставку существующих алертов. |
| `TELEGRAM_NOTIFY_APPROVALS` | `false` | Дефолт `false`. При `true` бот шлёт PII-free уведомления о новых `approval.created` в `ADMIN_CHAT_ID`. Нужен непустой `ADMIN_CHAT_ID`. |
| `BOT_POLLING_TIMEOUT_SECONDS` | `25` | Таймаут `getUpdates` в секундах. При включённом боте допустим диапазон `1..60`. |
| `INIT_DATA_TTL_SECONDS` | `3600` | Срок жизни `initData`. Более старый `auth_date` даёт 401. `auth_date` из будущего дальше 60 секунд тоже даёт 401. |
| `EXECUTION_MODE` | `simulated` | В симулированном режиме Approve не отправляет реальные письма и сообщения. Не меняйте это значение в P0-004. |
| `DATABASE_URL` | `sqlite:///./data/app.db` | Локальная SQLite БД. |
| `SEED_DEMO` | `true` | Создать демонстрационные данные при первом старте. |
| `BOT_NAME` | `<bot-username>` | Только заметка для документации. Приложение не читает это поле. Не используйте его для авторизации. |

Для локального строгого стенда используйте `APP_ENV=staging` и
`DEV_MODE=false`. Для production обязателен `DEV_MODE=false`.

## 4. Подготовка frontend и базы данных

Примените миграции:

```bash
cd backend
uv sync --extra dev
uv run alembic upgrade head
```

Из корня репозитория миграции можно применить через `./scripts/db_migrate.sh`.

Соберите frontend:

```bash
cd frontend
npm install
npm run build
```

Backend раздаёт собранный `frontend/dist` на `/`, если каталог существует.

## 5. Запуск API

Запустите API отдельным процессом:

```bash
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

API не запускает процесс бота.

Проверьте готовность:

```bash
curl -sS http://127.0.0.1:8000/healthz
curl -sS http://127.0.0.1:8000/readyz
```

`/healthz` возвращает `{"status":"ok"}`. `/readyz` возвращает 200 только после
применения миграций.

В строгом режиме (`DEV_MODE=false`) прямой заход в браузере на
`http://127.0.0.1:8000/` без Telegram покажет баннер ошибки. Это ожидаемо:
браузер вне Telegram не передаёт подписанный `initData`.

## 6. HTTPS-туннель и кнопка меню

В отдельном терминале из корня репозитория запустите:

```bash
./scripts/dev-tunnel.sh
```

Переменные скрипта:

| Переменная | Дефолт | Назначение |
|---|---|---|
| `BACKEND_URL` | `http://127.0.0.1:8000` | Локальный адрес API для туннеля. |
| `CLOUDFLARED_BIN` | `cloudflared` | Путь или имя бинарника `cloudflared`. |
| `HEALTH_TIMEOUT_SECONDS` | `30` | Ожидание URL и ответа `/healthz` через туннель. |

Скрипт проверяет наличие `cloudflared`. Если бинарника нет, скрипт печатает
ссылку на установку и выходит с ненулевым кодом.

Скрипт запускает `cloudflared tunnel --url "$BACKEND_URL"` и ждёт URL вида
`https://<random>.trycloudflare.com`. Затем он проверяет `$URL/healthz` через
`curl`. При успехе скрипт печатает `HTTPS URL:`, подсказку `/setmenubutton` и
строку `APP_BASE_URL=$URL`. Процесс остаётся в переднем плане. Нажмите Ctrl-C,
чтобы остановить туннель и удалить временный лог.

Если `/healthz` не отвечает 200 за отведённое время, скрипт печатает ошибку и
подсказку запустить backend. Код выхода будет ненулевым.

После получения URL:

1. Запишите URL в локальный `backend/.env` как `APP_BASE_URL=https://...`.
2. Перезапустите API и процесс бота, если они уже запущены.
3. Откройте `@BotFather` и отправьте `/setmenubutton`.
4. Выберите бота.
5. Вставьте HTTPS URL.
6. Задайте понятный заголовок кнопки, если нужно.
7. При желании настройте Main Mini App в `@BotFather` на тот же URL.

Quick Tunnel меняет URL при каждом перезапуске. После перезапуска туннеля
обновите `APP_BASE_URL` и повторите `/setmenubutton`.

## 7. Smoke-проверка

Запустите скрипт из корня репозитория:

```bash
./scripts/telegram_smoke.sh http://127.0.0.1:8000
```

Или через туннель:

```bash
./scripts/telegram_smoke.sh https://<random>.trycloudflare.com
```

Можно задать адрес через окружение:

```bash
BASE_URL=http://127.0.0.1:8000 EXPECT_STRICT_AUTH=true ./scripts/telegram_smoke.sh
```

Параметры:

| Параметр | Дефолт | Назначение |
|---|---|---|
| аргумент `[BASE_URL]` или env `BASE_URL` | `http://127.0.0.1:8000` | Адрес проверяемого сервера. Аргумент имеет приоритет над env. |
| `EXPECT_STRICT_AUTH` | `true` | При `true` скрипт требует ровно 401 на `/api/v1/summary` без `initData`. Для `DEV_MODE=true` задайте `false`. |

Скрипт использует только `bash`, `curl` и `grep`. Зависимость `jq` не нужна.

Проверки:

- `/healthz` возвращает 200 и JSON со статусом `ok`.
- `/` возвращает 200, содержит `<title>Job Search Mini App</title>` и
  загружает `telegram-web-app.js`.
- Security headers: CSP разрешает `https://telegram.org` и не содержит
  `unsafe-eval`, есть `X-Content-Type-Options: nosniff` и `Referrer-Policy`.
- Для `https://` есть `Strict-Transport-Security` с `max-age=`.
- В строгом режиме `/api/v1/summary` без `initData` возвращает ровно 401.

При любой ошибке скрипт печатает `FAIL: <проверка>` и выходит с ненулевым
кодом. При успехе он напоминает пройти ручной чек-лист для устройств.

## 8. Отдельный процесс бота

Бот работает только отдельным процессом. При `TELEGRAM_BOT_ENABLED=false` он
не запускает polling.

Проверка выключенного режима:

```bash
cd backend
uv run python -m app.bot
```

При `TELEGRAM_BOT_ENABLED=false` процесс пишет событие `bot.disabled` и
завершается с кодом 0.

Чтобы включить бота, задайте в локальном `backend/.env`:

```dotenv
TELEGRAM_BOT_ENABLED=true
```

Перед запуском проверьте обязательные условия:

- `BOT_TOKEN` не пуст.
- `ALLOWED_TELEGRAM_IDS` не пуст.
- `APP_BASE_URL` начинается с `https://`.
- `BOT_POLLING_TIMEOUT_SECONDS` в диапазоне `1..60`.
- При `TELEGRAM_NOTIFY_APPROVALS=true` задан непустой `ADMIN_CHAT_ID`.

Запустите бота в отдельном терминале:

```bash
cd backend
uv run python -m app.bot
```

Остановите бота клавишами Ctrl-C. Процесс завершает polling чисто. API,
туннель и бот останавливаются независимо друг от друга.

При некорректной конфигурации бот пишет событие `bot.config_invalid` и
выходит с кодом 1. Логи не содержат значений `BOT_TOKEN` и других секретов.

Поведение бота:

- `/start` и `/app` присылают кнопку `web_app` на `APP_BASE_URL`.
- `/status` присылает только счётчики и статус последнего запуска без ПДн.
- Бот отвечает только пользователям из `ALLOWED_TELEGRAM_IDS` в private-чатах.
- Сообщения в группах и не-команды игнорируются.
- Пустой allowlist закрывает бота для всех.
- `TELEGRAM_NOTIFY_APPROVALS=false` по умолчанию отключает уведомления об
  апрувах. При `true` бот отправляет в `ADMIN_CHAT_ID` только тип события
  `approval.created` и кнопку открытия Mini App. Старые события не
  рассылаются, повторы не дублируются.

## 9. Безопасность и приватность

- Храните токен только в локальном `backend/.env` или Keychain. Не
  добавляйте токен в git, docs, tests, скриншоты, issues и логи.
- Каждый запрос `/api/v1` проверяет `X-Telegram-Init-Data` по HMAC-SHA256 с
  `BOT_TOKEN`, срок `auth_date`, допуск будущей даты 60 секунд и allowlist.
- Серверных сессий и cookies нет. `initData` не пишется в URL,
  `localStorage`, логи или тексты ошибок.
- CSP разрешает `https://telegram.org`, inline-стили и встраивание в Telegram
  Web. CSP не содержит `unsafe-eval`. Заголовок `X-Frame-Options: DENY` не
  выставляется.
- Security headers есть на успешных ответах, ошибках и статике. HSTS
  выставляется только за HTTPS или доверенным HTTPS-прокси. `/docs`, `/redoc`
  и `/openapi.json` исключены из CSP для локальной документации.
- Уведомления бота и `/status` не содержат ПДн контактов, названий вакансий,
  компаний и текстов писем. `BOT_TOKEN` не попадает в ошибки и логи.
- Внешние действия по-прежнему требуют записанного approval. На P0-004
  действует `EXECUTION_MODE=simulated`. Approve не отправляет реальные
  письма и сообщения.
- Для реального стенда держите `E2E_TEST_MODE=false` и пустой
  `E2E_RESET_TOKEN`. Тестовый reset endpoint выключен вне E2E.
- URL Quick Tunnel публичен. Любой человек с URL может открыть `/`, но API
  защищён `initData` и allowlist. Останавливайте туннель после проверки. Не
  публикуйте URL в открытых каналах.

## 10. Ограничения Cloudflare Quick Tunnel

- Quick Tunnel не поддерживает Server-Sent Events (SSE). UI использует
  polling fallback из P0-003. Обновления приходят с задержкой до 15 секунд.
- URL вида `https://<random>.trycloudflare.com` меняется при каждом
  перезапуске. Обновляйте `APP_BASE_URL` и кнопку меню в `@BotFather`.
- Quick Tunnel не даёт гарантии uptime. URL перестаёт работать при остановке
  процесса `cloudflared`.
- Официальная документация ограничивает Quick Tunnel 200 одновременными
  запросами.
- Временный URL не подходит для production. Production-домен, Caddy и
  стабильный HTTPS относятся к P1-006.

Источник: официальная документация Cloudflare Quick Tunnels,
<https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/>.

## 11. Ручной чек-лист iOS, Android и Desktop (T418)

**Статус: PENDING.** Этот чек-лист не отмечается выполненным автоматически.
Его заполняет пользователь после создания реального тестового бота и запуска
стенда.

Записывайте только дату, тип устройства, результат и короткое примечание.
Не записывайте `BOT_TOKEN`, `initData`, телефоны, email, реальные Telegram ID,
имена контактов и другие ПДн.

| Платформа | Дата | Устройство и ОС (без серийного номера) | Результат | Примечание (без ПДн и секретов) |
|---|---|---|---|---|
| iOS |  |  | pending |  |
| Android |  |  | pending |  |
| Desktop |  |  | pending |  |

Отметьте каждый пункт для каждой платформы:

- [ ] `/healthz` через HTTPS возвращает 200.
- [ ] `./scripts/telegram_smoke.sh <https-url>` проходит без ошибок.
- [ ] Mini App открывается из кнопки меню `@BotFather`. Белого экрана нет.
- [ ] `telegram-web-app.js` загружается. В консоли нет ошибок CSP.
- [ ] Светлая тема читаема.
- [ ] Тёмная тема читаема.
- [ ] Approve в симулированном режиме завершается успешно. Реальная отправка
  не выполняется.
- [ ] После изменения данных UI обновляется. За Quick Tunnel обновление
  приходит по polling не позже 15 секунд.
- [ ] Чужой Telegram-аккаунт вне allowlist получает отказ. Данные не
  показываются.
- [ ] `/start` и `/app` присылают кнопку `web_app`.
- [ ] `/status` присылает только счётчики и статус без ПДн.
- [ ] Сообщение в групповом чате игнорируется.
- [ ] Логи не содержат `BOT_TOKEN`, `initData` и ПДн.
- [ ] Результат записан без ПДн и секретов.

После ручного прогона запишите статус в строке таблицы как `PASS` или `FAIL`.
При `FAIL` добавьте короткое описание симптома без ПДн и секретов.

## 12. Типовые ошибки

| Симптом | Причина | Действие |
|---|---|---|
| `cloudflared binary not found` | Бинарник не установлен или не в `PATH`. | Установите `cloudflared` и при необходимости задайте `CLOUDFLARED_BIN=/path/to/cloudflared`. |
| `/healthz did not return HTTP 200` в скрипте туннеля | Backend не запущен или порт неверен. | Запустите API и проверьте `BACKEND_URL`. |
| Бот пишет `bot.config_invalid` и выходит с кодом 1 | Не заданы обязательные env или `APP_BASE_URL` не HTTPS. | Проверьте список из раздела 8. Логи не показывают токен. |
| Бот пишет `bot.disabled` и выходит с кодом 0 | `TELEGRAM_BOT_ENABLED=false`. | Задайте `TELEGRAM_BOT_ENABLED=true` и перезапустите бота. |
| Mini App не открывается из кнопки меню | URL туннеля изменился или меню указывает на старый URL. | Скопируйте новый `HTTPS URL:` и повторите `/setmenubutton`. |
| Smoke ожидает 401, но получает 200 на `/api/v1/summary` | API работает в `DEV_MODE=true`. | Задайте `DEV_MODE=false` с `BOT_TOKEN` и `ALLOWED_TELEGRAM_IDS` или используйте `EXPECT_STRICT_AUTH=false` для dev-стенда. |
| API или бот не стартует из-за `APP_ENV` | `APP_ENV=production` с `DEV_MODE=true` или неизвестное значение. | Используйте `APP_ENV=staging` с `DEV_MODE=false` или `APP_ENV=development` с `DEV_MODE=false`. |
