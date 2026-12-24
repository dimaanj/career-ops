# Implementation Plan: 006 — Production, бэкапы, lint/coverage

**Branch**: `006-production-quality` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)
**Grill**: [grill.md](./grill.md)

## Summary

Собрать production-образ (frontend+backend), поднять Compose с Caddy, добавить бэкапы и
restore, включить ruff/mypy/coverage/ESLint/Playwright гейты в `scripts/check.sh` и CI.

## Artifacts

```text
Dockerfile                     # multi-stage: node build → python runtime
docker-compose.prod.yml        # api + caddy + volumes
Caddyfile                      # reverse proxy, HTTPS
backend/entrypoint.sh          # alembic upgrade head + uvicorn
scripts/backup.sh
scripts/restore.sh
scripts/deploy.sh
docs/DEPLOYMENT.md
docs/RUNBOOK.md
backend/pyproject.toml         # ruff, mypy, pytest-cov config
frontend/eslint.config.js      # ESLint 9 flat config
.github/workflows/ci.yml       # lint + type + test + coverage + e2e + audit
```

## Backend quality config

```toml
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.mypy]
python_version = "3.12"
ignore_missing_imports = true
warn_unused_ignores = true

[tool.coverage.run]
source = ["app"]

[tool.coverage.report]
fail_under = 80
```

Команды: `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy app`,
`uv run pytest --cov=app --cov-report=term-missing`.

## Frontend quality config

- `eslint` + `typescript-eslint` + `eslint-plugin-react-hooks` + `eslint-plugin-react-refresh`
- `npm run lint` = `eslint .`
- `npm run typecheck`, `npm run test:e2e`.

## Docker

```dockerfile
FROM node:24-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
RUN useradd --create-home appuser
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN pip install --no-cache-dir uv && uv sync --frozen --no-dev
COPY backend/ ./
COPY --from=frontend /app/frontend/dist /app/frontend/dist
USER appuser
EXPOSE 8000
ENTRYPOINT ["./entrypoint.sh"]
```

## Backups

`scripts/backup.sh`:

- `sqlite3 "$DB" ".backup '$TMP'"` или `VACUUM INTO`;
- `PRAGMA integrity_check`;
- `gzip -9`, имя `app-YYYYMMDD-HHMMSS.db.gz`;
- ротация: 7 daily, 4 weekly; атомарная запись; лог/алерт при ошибке.

`scripts/restore.sh <file> --yes`: проверка gzip, integrity, остановка API, замена БД,
запуск, smoke.

## Deploy flow

```text
backup → docker compose build → docker compose up -d api (entrypoint: alembic upgrade head) → caddy → /readyz → smoke → tag release
```

## CI additions

- job `backend-quality`: ruff, format-check, mypy, pytest-cov (80%).
- job `frontend-quality`: npm lint, typecheck, build, e2e.
- job `security`: pip-audit, npm audit --audit-level=high (non-blocking initially), gitleaks.
- job `docker-build`: docker build (no push) + smoke health.

## Testing

- CI: intentionally broken lint/type/test checks fail (manual/negative tests).
- Backup/restore integration test in pytest or shell test using temp SQLite.
- Docker smoke locally/CI: run container, curl `/healthz` `/readyz`.
