# Implementation Plan: 003 — SSE-тесты и изоляция E2E

**Branch**: `003-sse-e2e-isolation` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)
**Grill**: [grill.md](./grill.md)

## Summary

Доработать SSE (`Last-Event-ID`, конфигурируемые poll/heartbeat, корректное завершение),
добавить test-only reset endpoint и fixture сброса БД перед каждым Playwright-тестом,
добавить браузерные SSE и polling-тесты, поддержать шардинг в CI.

## Backend changes

1. `config.py`: `sse_poll_seconds=1.0`, `sse_heartbeat_seconds=15.0`,
   `e2e_test_mode=false`, `e2e_reset_token=""`.
2. `routers/events.py`:
   - `last_id`: из заголовка `Last-Event-ID` (если валидный int) или query, иначе максимум;
   - clamp: если `last_id > max_id`, использовать `max_id` (события после клиента);
   - `yield ": heartbeat\n\n"` по интервалу;
   - `request.is_disconnected()` и `asyncio.CancelledError` → clean exit.
3. `routers/test_support.py` (подключается только если
   `settings.e2e_test_mode and settings.app_env != "production"`):
   - `POST /api/v1/test/reset`; проверка `X-E2E-Token` (`hmac.compare_digest`);
   - очистка таблиц и повторный `seed_demo`;
   - без заголовка/неверный токен → 403; флаг выключен → 404.
4. Тесты SSE: `backend/tests/test_sse.py` с `httpx.AsyncClient` + ASGITransport,
   `SSE_POLL_SECONDS=0.05`, `SSE_HEARTBEAT_SECONDS=0.1`; таймауты и отмена чтения.
5. Тесты reset: выключен → 404; production → 404; неверный токен → 403; успех → 3 pending.

## Frontend / Playwright changes

`frontend/playwright.config.ts`:

```ts
const port = Number(process.env.E2E_PORT ?? 8001)
const db = process.env.E2E_DB ?? './data/e2e.db'
const resetToken = process.env.E2E_RESET_TOKEN ?? 'e2e-reset-token'
webServer: {
  command: `cd ../backend && rm -f data/${...} && DEV_MODE=true E2E_TEST_MODE=true E2E_RESET_TOKEN=${resetToken} DATABASE_URL=sqlite:///${db} SEED_DEMO=true uv run uvicorn app.main:app --host 127.0.0.1 --port ${port}`,
  url: `http://127.0.0.1:${port}/healthz`,
  reuseExistingServer: false,
}
use.baseURL = `http://127.0.0.1:${port}`
```

Fixture `frontend/e2e/fixtures.ts`: `resetDb` вызывает `request.post('/api/v1/test/reset', { headers: { 'X-E2E-Token': resetToken } })`; подключить как `test.beforeEach`.

Новые тесты:

- `sse-live.spec.ts`: открыть дашборд; через `request.post('/api/v1/approvals/1/decision', ...)`
  создать апрув; ожидать `Ждут апрува: 2` за ≤5 с.
- `polling-fallback.spec.ts`: `page.route('**/api/v1/events/stream', route => route.abort())`;
  approve через API; ожидать обновление за ≤15 с.

Убрать `test.describe.configure({ mode: 'serial' })`; каждый тест независим благодаря reset.

## CI

Matrix по shard:

```yaml
strategy:
  matrix:
    shard: [1, 2]
steps:
  - run: npx playwright test --shard=${{ matrix.shard }}/2
    env:
      E2E_PORT: ${{ matrix.shard == 1 && 8101 || 8102 }}
      E2E_DB: ./data/e2e-${{ matrix.shard }}.db
```

## Testing

- Backend SSE: 401; событие после подключения; `Last-Event-ID`; heartbeat; отмена чтения.
- Reset: 404 disabled/production, 403 bad token, 200 reset.
- E2E: порядок тестов не важен; SSE-тест и polling-тест проходят; шардинг CI.
