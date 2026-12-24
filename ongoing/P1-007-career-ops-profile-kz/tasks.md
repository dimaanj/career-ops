# Tasks: 007 — career-ops профиль и KZ-адаптеры

**Input**: `ongoing/P1-007-career-ops-profile-kz/`

## Phase 1 — Шаблоны и setup

- [ ] T701 Создать `career-ops-kz/templates/profile.yml` с Fullstack (TS/React/Node/NestJS) архетипами, вторичным Java/Spring, KZ/remote сегментами, блоком ЕАЭС и компенсацией ($4 000 net; gross $5 100/$4 530)
- [ ] T702 Создать `career-ops-kz/templates/cv.md` с fact-lock правилами и `TODO`-плейсхолдерами; источник фактов — `cv-fullstack-2026-12-en.md`
- [ ] T703 Создать `career-ops-kz/templates/_profile.md` с адаптивным фреймингом под KZ/Fullstack
- [ ] T704 Создать `career-ops-kz/templates/portals.kz.snippet.yml` с фильтрами и local parser записями
- [ ] T705 Написать `scripts/setup-career-ops.sh` (идемпотентно, `--force`, маркер в portals.yml)
- [ ] T706 Написать `career-ops-kz/README.md`: заполнение, проверки, обновление career-ops

## Phase 2 — KZ local parsers

- [ ] T707 Реализовать `local/kz/hh-kz-jobs.py` (area=40, host=hh.kz, jobs-json-v1)
- [ ] T708 Реализовать `local/kz/astana-hub-jobs.py` с ограничением страниц и фикстурой HTML
- [ ] T709 Реализовать `local/kz/workbench-kz-jobs.py` + фильтр remote
- [ ] T710 Реализовать `local/kz/telegram-kz-feed.py` (чтение фида backend)
- [ ] T711 Опционально: `local/kz/taylor-kz-jobs.py`
- [ ] T712 Тесты парсеров на фикстурах: схема jobs-json-v1, дедупликация, ошибки без сети

## Phase 3 — Валидация и документация

- [ ] T713 Запустить setup на локальном `career-ops/`, проверить `doctor --cli opencode`
- [ ] T714 Проверить `node validate-portals.mjs` и ограниченный `node scan.mjs`
- [ ] T715 Проверить, что реальные CV/контакты/токены не попадают в git
- [ ] T716 Добавить чек-лист smoke и заполнения реальных данных в README
- [ ] T719 Заполнить локальный `career-ops/cv.md` и `config/profile.yml` фактами из `cv-fullstack-2026-12-en.md` и вилкой $4 000 net; не коммитить ПДн
- [ ] T720 Проверить, что ни один сгенерированный CV/оффер не содержит выдуманных фактов и ПДн в git

## Verification

- [ ] T717 `python3 -m pytest career-ops-kz/tests` зелёный
- [ ] T718 `./scripts/check.sh` зелёный; документация обновлена
