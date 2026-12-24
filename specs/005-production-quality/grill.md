# Grilling: 005 — Production-деплой, бэкапы, lint/coverage-гейты

**Дата:** 2026-12-24
**Статус:** рекомендуемые решения зафиксированы; ⚠️ пункты требуют подтверждения.

## Раунд 1 — Где и как деплоить

**Q1.1 — Какой таргет для production?**
➡️ Один Linux VPS (Ubuntu 24.04) с Docker Compose: `api` + reverse proxy `caddy` с
автоматическим HTTPS, данные в volume на хосте.
**Решение:** Caddy как основной вариант для постоянного домена; Cloudflare Tunnel остаётся
для локального стенда (фича 003). ⚠️ Подтвердить, есть ли VPS и домен.

**Q1.2 — Можно ли несколько реплик API?**
➡️ Нет. SQLite и in-process rate limiter предполагают один процесс API.
**Решение:** один контейнер `api`; масштабирование — позже с Postgres+Redis.

**Q1.3 — Как собирать frontend?**
➡️ Multi-stage Dockerfile: Node собирает `frontend/dist`, backend-образ копирует dist и
раздаёт статику.
**Решение:** один образ; production-сборка `vite build`, без dev-сервера.

**Q1.4 — Что с секретами?**
➡️ Только env-файл на хосте с правами `0600` (или Docker secrets), не в образе и не в git.
**Решение:** `.env.production` на сервере; `DEV_MODE=false`, `APP_ENV=production`,
`SEED_DEMO=false`; проверка на старте.

## Раунд 2 — Бэкапы

**Q2.1 — Как бэкапить SQLite?**
➡️ Онлайн-бэкап через `sqlite3 .backup`/`VACUUM INTO` в отдельный файл, затем
`PRAGMA integrity_check`, gzip и ротация.
**Решение:** `scripts/backup.sh`: timestamped `app-YYYYMMDD-HHMMSS.db.gz`, ротация 7 дневных
и 4 недельных, лог и алерт при ошибке; артефакты (CV, скриншоты) — tar.gz.

**Q2.2 — Куда складывать бэкапы?**
➡️ Локально вне контейнера + опционально offsite (S3-совместимый/rclone) через env.
**Решение:** каталог `BACKUP_DIR` (по умолчанию `/var/backups/jobsearch`); offsite
выключен по умолчанию. ⚠️ Нужен ли offsite и какой провайдер?

**Q2.3 — Как проверять восстановление?**
➡️ Скрипт `scripts/restore.sh` с подтверждением + тест восстановления в CI/чек-листе.
**Решение:** CI-тест: создать БД, сделать бэкап, восстановить в temp, сравнить число строк;
ручной restore-тест фиксируется в runbook раз в квартал.

**Q2.4 — Когда запускать бэкап?**
➡️ Ежедневно по cron/systemd timer на хосте; перед миграцией — обязательный бэкап.
**Решение:** `backup` timer в 03:00; deploy-скрипт делает pre-migration backup.

## Раунд 3 — Качество кода

**Q3.1 — Какие гейты для backend?**
➡️ `ruff check`, `ruff format --check`, `mypy app`, `pytest --cov=app` с порогом 80%.
**Решение:** конфиг в `pyproject.toml`; порог 80% line coverage; новые модули обязаны
покрываться тестами.

**Q3.2 — Какие гейты для frontend?**
➡️ ESLint 9 flat config (typescript-eslint, react-hooks), `tsc --noEmit`, `vite build`,
Playwright E2E.
**Решение:** unit-покрытие frontend не вводим на этом этапе; E2E обязательны.

**Q3.3 — Где всё запускать?**
➡️ В `scripts/check.sh` локально и в GitHub Actions на каждый push/PR.
**Решение:** CI job: backend lint/type/test/coverage; frontend lint/type/build/e2e;
security audit (`pip-audit`, `npm audit` — не блокирующий на первом этапе, потом
блокирующий по high). ⚠️ Нужен ли блокирующий аудит зависимостей сразу?

## Раунд 4 — Rollback и эксплуатация

**Q4.1 — Как откатывать релиз?**
➡️ Тег образа предыдущего релиза + восстановление БД из pre-migration бэкапа при
несовместимой миграции.
**Решение:** runbook `docs/DEPLOYMENT.md`: backup → build → migrate → health/ready → smoke;
rollback: previous image, restore backup если нужно.

**Q4.2 — Что мониторить?**
➡️ `/healthz`, `/readyz`, логи контейнера с ротацией, ошибки бэкапа и миграции.
**Решение:** Docker healthcheck, log rotation `json-file max-size=10m max-file=5`.

## Открытые вопросы

1. ⚠️ Есть ли домен и VPS для production? Или деплой на Cloudflare Tunnel + локальный Mac?
2. ⚠️ Нужен ли offsite-бэкап (S3/rclone) и какой?
3. ⚠️ Блокирующий ли `pip-audit`/`npm audit` на high-уязвимости?
