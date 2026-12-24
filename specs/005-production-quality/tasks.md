# Tasks: 005 — Production, бэкапы, lint/coverage

**Input**: `specs/005-production-quality/`

## Phase 1 — Backend quality gates

- [ ] T501 Настроить `ruff` (check/format) и `mypy` в `backend/pyproject.toml`, исправить нарушения
- [ ] T502 Добавить `pytest-cov` и порог покрытия 80%; исправить/добавить тесты до прохождения
- [ ] T503 Добавить команды `uv run ruff check .`, `format --check`, `mypy app`, `pytest --cov` в `scripts/check.sh`

## Phase 2 — Frontend quality gates

- [ ] T504 Добавить ESLint 9 flat config и `npm run lint`; исправить нарушения
- [ ] T505 Добавить lint/typecheck/build/e2e в `scripts/check.sh` и CI

## Phase 3 — Docker и deploy

- [ ] T506 Написать multi-stage `Dockerfile` и `backend/entrypoint.sh` (alembic + uvicorn)
- [ ] T507 Написать `docker-compose.prod.yml`, `Caddyfile`, `.env.production.example`
- [ ] T508 Запретить production-старт с `DEV_MODE=true`/`SEED_DEMO=true`/пустым `BOT_TOKEN`
- [ ] T509 Написать `scripts/deploy.sh` (backup → build → migrate → health/ready → smoke)
- [ ] T510 Написать `docs/DEPLOYMENT.md` и `docs/RUNBOOK.md` (откат, restore, smoke)

## Phase 4 — Бэкапы

- [ ] T511 Написать `scripts/backup.sh` (online backup, integrity, gzip, ротация, ошибка→alert)
- [ ] T512 Написать `scripts/restore.sh` с подтверждением и проверкой integrity
- [ ] T513 Добавить тест backup/restore на временной БД
- [ ] T514 Добавить pre-migration бэкап в deploy-скрипт

## Phase 5 — CI и безопасность

- [ ] T515 Обновить `.github/workflows/ci.yml`: ruff, mypy, coverage, eslint, e2e, docker build, pip-audit/npm audit, gitleaks
- [ ] T516 Проверить, что `.env`, ключи и БД не попадают в образ и git
- [ ] T517 Добавить healthcheck и ротацию логов контейнеров

## Verification

- [ ] T518 `./scripts/check.sh` и CI зелёные; негативные проверки lint/type падают
- [ ] T519 Пройти чек-лист деплоя на тестовом стенде; зафиксировать время и результат
