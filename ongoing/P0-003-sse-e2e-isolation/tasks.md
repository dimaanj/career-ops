# Tasks: 003 — SSE-тесты и изоляция E2E

**Input**: `ongoing/P0-003-sse-e2e-isolation/`

## Phase 1 — SSE backend

- [ ] T301 Добавить `SSE_POLL_SECONDS`, `SSE_HEARTBEAT_SECONDS`, `E2E_TEST_MODE`, `E2E_RESET_TOKEN` в `config.py` и `.env.example`
- [ ] T302 Реализовать `Last-Event-ID` (заголовок/query), clamp и досылку пропущенных событий
- [ ] T303 Реализовать heartbeat по интервалу и корректное завершение при disconnect/cancel
- [ ] T304 Ограничить число SSE-соединений на пользователя (совместно с 002)
- [ ] T305 Написать `backend/tests/test_sse.py`: 401, событие, Last-Event-ID, heartbeat, cancel

## Phase 2 — Test-only reset

- [ ] T306 Реализовать `app/routers/test_support.py` с `POST /api/v1/test/reset`
- [ ] T307 Подключать роутер только при `E2E_TEST_MODE=true` и `APP_ENV != production`
- [ ] T308 Проверка `X-E2E-Token` через `compare_digest`; 403/404 сценарии
- [ ] T309 Тесты reset: disabled, production, bad token, успешный сброс (3 pending)

## Phase 3 — E2E изоляция и новые тесты

- [ ] T310 Обновить `playwright.config.ts`: `E2E_PORT`, `E2E_DB`, `E2E_RESET_TOKEN`, env для webServer
- [ ] T311 Добавить fixture `resetDb` и подключить `beforeEach`; убрать зависимость от порядка
- [ ] T312 Переписать существующие E2E-тесты без serial-зависимостей
- [ ] T313 Добавить SSE live-тест (обновление ≤5 с без reload)
- [ ] T314 Добавить polling fallback тест (abort SSE, обновление ≤15 с)

## Phase 4 — CI шардинг

- [ ] T315 Обновить GitHub Actions: matrix shard, отдельные `E2E_PORT`/`E2E_DB`, `--shard`
- [ ] T316 Проверить прохождение тестов в обратном порядке/по одному

## Verification

- [ ] T317 `./scripts/check.sh` зелёный; SSE-тесты стабильны при повторных прогонах
- [ ] T318 Обновить README/ORCHESTRATION.md по E2E-переменным
