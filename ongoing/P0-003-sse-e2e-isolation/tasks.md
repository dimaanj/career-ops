# Tasks: 003 — SSE-тесты и изоляция E2E

**Input**: `ongoing/P0-003-sse-e2e-isolation/`
**Plan**: [plan.md](./plan.md) (TDD-порядок, test names и interfaces)

## Phase 1 — Backend (TDD: RED → GREEN)

- [ ] T301 `003-backend-tests` (test-writer): `backend/tests/test_sse.py` и
  `test_test_support.py` по плану; RED-вывод приложен. FR-301..FR-308, SC-301, SC-303.
- [ ] T302 `003-backend-core` (implementer): настройки `app_env`, `SSE_POLL_SECONDS`,
  `SSE_HEARTBEAT_SECONDS`, `E2E_TEST_MODE`, `E2E_RESET_TOKEN` в `config.py` и
  `.env.example`; контракт `ResetResponse` в `schemas.py` и синхронный
  `contracts/api.md`/`types.ts` (или `CONTRACTS: none — types.ts не меняется`).
  FR-302, FR-307.
- [ ] T303 `Last-Event-ID` (header/query), clamp, игнор нечислового, `stream.connected`
  с актуальным максимумом. FR-301.
- [ ] T304 Heartbeat по времени и корректный выход при disconnect/`CancelledError`.
  FR-303, FR-304.
- [ ] T305 Реальный lifecycle-тест лимита SSE-соединений (open → 429 → close → слот
  свободен). FR-305, FR-306.
- [ ] T306 `app/routers/test_support.py` (тонкий HTTP-адаптер) с
  `POST /api/v1/test/reset` и `response_model=ResetResponse`, логика сброса в
  сервисе/helper без FastAPI, токен через `hmac.compare_digest`, очистка
  таблиц/`sqlite_sequence`/limiter и `seed_demo`. FR-307, FR-308.
- [ ] T307 Подключение роутера только при `E2E_TEST_MODE=true` и
  `APP_ENV != production`; тесты 404/403/успешного reset. FR-307, FR-308.
- [ ] T308 `backend uv run pytest` полностью зелёный; ADR-заметки и `ADR:`-ссылки.

## Phase 2 — E2E изоляция и новые тесты

- [ ] T309 `playwright.config.ts`: `E2E_PORT`, `E2E_DB`, `E2E_RESET_TOKEN`, env для
  webServer, свежая БД (+wal/shm), alembic upgrade. FR-309.
- [ ] T310 `fixtures.ts`: reset перед каждым тестом; `miniapp.spec.ts` без serial и
  зависимости от порядка. FR-310.
- [ ] T311 `sse-live.spec.ts`: approve через API → `Ждут апрува: 2` ≤5 с без reload.
  FR-311.
- [ ] T312 `polling-fallback.spec.ts`: abort SSE → approve через API → обновление ≤15 с.
  FR-311.
- [ ] T313 `useEventStream.ts`: передавать `Last-Event-ID` при реконнекте. FR-301.
- [ ] T314 `frontend npm run typecheck` и `npm run test:e2e` зелёные дважды подряд.

## Phase 3 — CI и документация

- [ ] T315 CI: jobs `test` и `e2e` matrix `shard: [1, 2]`, отдельные
  `E2E_PORT`/`E2E_DB`, `--shard`, артефакты по shard. FR-312.
- [ ] T316 Проверить прогон одного теста из середины, набор в обратном порядке и shard
  запуск локально. SC-302.
- [ ] T317 Документация/контракты: README/ORCHESTRATION.md — новые env и E2E-тесты;
  `specs/001-telegram-mini-app/contracts/api.md` — SSE и `POST /api/v1/test/reset`.
- [ ] T318 ADR-гейт: проверить ADR-заметки и `ADR:`-ссылки; `git diff --check` чистый.

## Review / Verification

- [ ] T319 Независимое ревью (`003-review`): свежий read-only воркер с
  `requesting-code-review`, `architecture-guidelines`, `security-audit` и
  `test-quality-review`; P0/P1 закрыты, mutation check и edge cases приложены.
- [ ] T319.1 `SIMPLIFY`: implementer проходит `code-simplifier` по зелёным тестам
  (мёртвый код/алиасы, early return, реестры вместо длинных ветвлений, дублирование,
  очевидные комментарии/TODO, преждевременные абстракции) без изменения поведения;
  полный набор остаётся зелёным.
- [ ] T319.2 `DIFF_REVIEW`: свежий read-only воркер проходит `pr-diff-reviewer` по
  `git status`/`git diff`/`git diff --check` (scope, зависимости, контракты/типизация,
  стиль, тесты, ADR, секреты, git-гигиена); PASS или P0/P1 закрыты.
- [ ] T320 `./scripts/check.sh` зелёный; свежие доказательства по
  `verification-before-completion`; пользователь принял результат до commit/push.
