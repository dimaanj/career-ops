# Tasks: 006 — SSE-тесты и изоляция E2E

**Input**: `specs/006-sse-e2e-isolation/`

## Phase 1 — SSE backend

- [ ] T601 Добавить `SSE_POLL_SECONDS`, `SSE_HEARTBEAT_SECONDS`, `E2E_TEST_MODE`, `E2E_RESET_TOKEN` в `config.py` и `.env.example`
- [ ] T602 Реализовать `Last-Event-ID` (заголовок/query), clamp и досылку пропущенных событий
- [ ] T603 Реализовать heartbeat по интервалу и корректное завершение при disconnect/cancel
- [ ] T604 Ограничить число SSE-соединений на пользователя (совместно с 004)
- [ ] T605 Написать `backend/tests/test_sse.py`: 401, событие, Last-Event-ID, heartbeat, cancel

## Phase 2 — Test-only reset

- [ ] T606 Реализовать `app/routers/test_support.py` с `POST /api/v1/test/reset`
- [ ] T607 Подключать роутер только при `E2E_TEST_MODE=true` и `APP_ENV != production`
- [ ] T608 Проверка `X-E2E-Token` через `compare_digest`; 403/404 сценарии
- [ ] T609 Тесты reset: disabled, production, bad token, успешный сброс (3 pending)

## Phase 3 — E2E изоляция и новые тесты

- [ ] T610 Обновить `playwright.config.ts`: `E2E_PORT`, `E2E_DB`, `E2E_RESET_TOKEN`, env для webServer
- [ ] T611 Добавить fixture `resetDb` и подключить `beforeEach`; убрать зависимость от порядка
- [ ] T612 Переписать существующие E2E-тесты без serial-зависимостей
- [ ] T613 Добавить SSE live-тест (обновление ≤5 с без reload)
- [ ] T614 Добавить polling fallback тест (abort SSE, обновление ≤15 с)

## Phase 4 — CI шардинг

- [ ] T615 Обновить GitHub Actions: matrix shard, отдельные `E2E_PORT`/`E2E_DB`, `--shard`
- [ ] T616 Проверить прохождение тестов в обратном порядке/по одному

## Verification

- [ ] T617 `./scripts/check.sh` зелёный; SSE-тесты стабильны при повторных прогонах
- [ ] T618 Обновить README/ORCHESTRATION.md по E2E-переменным
