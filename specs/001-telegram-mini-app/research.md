# Research: Telegram Mini App

## Decisions

### Backend: FastAPI + SQLAlchemy + SQLite

FastAPI даёт Pydantic-валидацию и автодокументацию OpenAPI. SQLAlchemy 2.x упрощает
переход на PostgreSQL. SQLite достаточно для одного пользователя и локального запуска.

### Authentication: HMAC validation of initData

`initData` проверяется по алгоритму Telegram WebApp: `secret_key = HMAC_SHA256("WebAppData", bot_token)`,
затем `HMAC_SHA256(secret_key, data_check_string)`. Дополнительно проверяется `auth_date`
и allowlist Telegram ID. `initDataUnsafe` не используется для авторизации.

### Realtime: SSE with polling fallback

SSE проще WebSocket для односторонних обновлений. Браузерный `EventSource` не умеет
передавать заголовок `X-Telegram-Init-Data`, поэтому frontend читает поток через `fetch`
и `ReadableStream`. При обрыве включается polling раз в 10 секунд.

### Execution: simulated mode for MVP

Реальная отправка email, формы и Telegram DM требует внешних адаптеров. На MVP решение
`approve` создаёт действие и переводит его в `sent` в симулированном режиме. Гейт апрува,
идемпотентность и аудит реализованы по-настоящему.

### Frontend: React + Vite without UI kit

Небольшой набор компонентов и CSS-переменные Telegram дают лёгкий бандл и полный контроль
над темой. Внешние UI-библиотеки не нужны для четырёх вкладок.

### Testing

`pytest` с `TestClient` покрывает auth, API-контракт, переходы статусов и идемпотентность.
Frontend проверяется `tsc --noEmit` и `vite build`.
