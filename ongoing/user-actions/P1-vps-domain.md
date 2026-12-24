# P1 — VPS и домен для production

**Приоритет:** P1
**Блокирует:** production-деплой `ongoing/P1-006-production-quality/`

## Что сделать

- [ ] Подготовить Linux VPS (Ubuntu 24.04) или решить, что production живёт на
  Cloudflare Tunnel + локальном Mac.
- [ ] Настроить DNS домена на VPS (если выбран VPS).
- [ ] Открыть порты 80/443 и 22 (по необходимости).
- [ ] Решить, нужен ли offsite-бэкап (S3/rclone) и какой провайдер.

## Куда записать

`docs/DEPLOYMENT.md` после реализации 006; значения `APP_BASE_URL`, `BACKUP_DIR`,
опционально S3-настройки — в `.env.production` на сервере.
