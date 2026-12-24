# 0019 — Локальный HTTPS-туннель через Cloudflare Quick Tunnel (cloudflared)

- **Статус:** Accepted
- **Дата:** 2026-12-24
- **Задача:** `004-scripts-docs`
- **Спека:** `ongoing/P0-004-telegram-real-auth-tunnel/spec.md`

## Контекст

Mini App вне localhost должен работать по HTTPS. Кнопка `web_app` в Telegram
принимает только HTTPS URL. Локальный backend слушает `http://127.0.0.1:8000`
(FR-409, FR-410, SC-404). Разработчику нужен HTTPS URL одной командой, без
аккаунта Cloudflare и без покупки домена. Production-домен, Caddy и стабильный
HTTPS вынесены в P1-006.

Официальная документация Cloudflare Quick Tunnels от 2026-12-24
(<https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/>)
подтверждает команду `cloudflared tunnel --url http://localhost:8080` и
следующие ограничения:

- Quick Tunnel не поддерживает Server-Sent Events (SSE).
- Hostname меняется при каждом создании туннеля.
- Нет гарантии uptime. Ограничение — 200 одновременных запросов.
- URL перестаёт работать после остановки процесса.

## Решение

- Использовать Cloudflare Quick Tunnel через `cloudflared tunnel --url
  "$BACKEND_URL"` как локальный HTTPS-стенд.
- `scripts/dev-tunnel.sh` проверяет наличие `cloudflared`. При отсутствии он
  печатает ссылку на установку
  <https://developers.cloudflare.com/tunnel/downloads/> и выходит с
  ненулевым кодом.
- Скрипт принимает env `BACKEND_URL` (дефолт `http://127.0.0.1:8000`),
  `CLOUDFLARED_BIN` (дефолт `cloudflared`) и `HEALTH_TIMEOUT_SECONDS` (дефолт
  `30`).
- Скрипт пишет лог `cloudflared` во временный каталог, удаляет его в trap
  cleanup и останавливает дочерний процесс при выходе или по Ctrl-C.
- Скрипт ждёт URL вида `https://<id>.trycloudflare.com`, проверяет
  `$URL/healthz` через `curl` до HTTP 200 или таймаута и печатает
  `HTTPS URL:`, подсказку `/setmenubutton` и строку `APP_BASE_URL=$URL`.
- После проверки скрипт держит туннель в переднем плане. Пользователь
  останавливает его клавишами Ctrl-C.
- `scripts/telegram_smoke.sh` проверяет локальный или туннельный сервер:
  `/healthz` 200 с JSON `ok`, `/` с `<title>Job Search Mini App</title>` и
  `telegram-web-app.js`, security headers (CSP с `https://telegram.org`, без
  `unsafe-eval`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, HSTS
  для `https://`) и ровно 401 на `/api/v1/summary` без `initData` в строгом
  режиме.
- Smoke-скрипт использует `bash`, `curl`, `sed` и `grep`. Зависимость `jq`
  не добавляется. Любая ошибка печатает конкретную проверку и даёт
  ненулевой код выхода.
- `docs/TELEGRAM_SETUP.md` описывает BotFather, таблицу env без секретов,
  миграции, сборку frontend, запуск API и отдельного процесса бота, smoke,
  безопасность, ограничения Quick Tunnel и ручной чек-лист устройств.
- Скрипты и документация не содержат токенов, `initData` и ПДн. URL
  Quick Tunnel публичен, но API защищён `initData`, allowlist и security
  headers.

## Альтернативы

- **ngrok:** требует аккаунт или authtoken и дополнительную зависимость.
  Для одноразового локального стенда это лишняя настройка.
- **Named Cloudflare Tunnel или собственный VPS с Caddy:** дают стабильный
  домен и uptime, но требуют аккаунт, домен и обслуживание. Это задача
  P1-006, а не P0-004.
- **SSH reverse proxy или другой сторонний туннель:** добавляет внешний
  сервис и ручную поддержку. Не даёт преимущества для локального стенда.
- **Самоподписанный сертификат или `http://localhost`:** Telegram WebApp
  требует HTTPS URL для кнопки `web_app`. Браузер и Telegram не примут
  самоподписанный сертификат без ручного исключения.
- **Только локальный HTTP без туннеля:** не позволяет открыть Mini App из
  Telegram и не проверяет HSTS/HTTPS-поведение.

## Последствия

- Локальный стенд поднимается одной командой без аккаунта и домена.
  Отсутствие `cloudflared` или недоступный `/healthz` дают понятную ошибку и
  ненулевой код.
- Quick Tunnel не поддерживает SSE. UI использует polling fallback из
  P0-003 и обновляется с задержкой до 15 секунд. Для проверки live SSE нужен
  локальный backend без туннеля или стабильный домен из P1-006.
- URL меняется при каждом перезапуске. Пользователь обновляет
  `APP_BASE_URL` и повторяет `/setmenubutton` в `@BotFather`.
- Нет гарантии uptime и есть лимит 200 одновременных запросов. Временный URL
  не подходит для production.
- Тесты скриптов используют stub `cloudflared`, stub `curl` и локальный
  HTTP-сервер. Сетевые вызовы и реальные токены в тестах не нужны.
- Ручной smoke на iOS, Android и Desktop (T418) остаётся задачей
  пользователя. Автоматические проверки не подтверждают SC-402.
- Новых зависимостей нет. Нужны только `cloudflared`, `curl` и `bash`.

## Ссылки в коде

- `scripts/dev-tunnel.sh` — запуск Quick Tunnel, ожидание URL, проверка
  `/healthz`, подсказка BotFather и cleanup.
- `scripts/telegram_smoke.sh` — проверки health, страницы, security headers,
  HSTS и строгого 401.
- `docs/TELEGRAM_SETUP.md` — инструкция запуска и ручной чек-лист устройств.

## Связанные ADR

- `docs/adr/0009-003-frontend-e2e-sse-reconnect-last-event-id.md` — SSE и
  polling fallback в UI, на который опирается работа через Quick Tunnel.
