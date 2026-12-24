---
name: pr-diff-reviewer
description: "Use as the final read-only git diff pass before completion/commit: verify scope, style, dependencies, untouched modules, tests, ADR and secrets against the project checklist."
---

# PR Diff Reviewer

Финальный проход по `git diff` перед завершением задачи/коммитом/PR. Скилл сверяет
изменения строго с правилами репозитория (`AGENTS.md`, конституция, handoff,
`docs/adr/README.md`) и не обсуждает архитектуру заново. Read-only: ничего не правит,
не коммитит и не пушит.

## Вход

- `git status --short`, `git diff --stat`, `git diff`, `git diff --check`.
- Handoff-файл(ы) задачи: allowed files, forbidden actions, FR/SC, ADR-ожидания.
- Спека/план/задачи и записи проверок implementer'а/ревьюера.

Если коммитов ещё нет — проверяй рабочее дерево (`git diff` + untracked files).
Если есть base/head SHA — проверяй диапазон `git diff <base>..<head>`.

## Чек-лист

### 1. Scope и чужие модули

- [ ] Изменены только файлы из allowed files handoff; каждое изменение относится к
      задаче и имеет понятную причину.
- [ ] Не затронуты `.specify/**`, `.opencode/**`, `career-ops/**`, `secrets`/`.env`,
      `backend/data/app.db`, чужие модули/спеки без разрешения.
- [ ] Нет случайных правок форматирования, переименований и «заодно» рефакторинга
      несвязанных файлов.
- [ ] Нет временных/отладочных файлов, `test-results/`, `dist/`, логов, бэкапов,
      `__pycache__`, `.DS_Store` в изменениях (проверь untracked files).

### 2. Зависимости и конфигурация

- [ ] Новые зависимости (`pyproject.toml`, `package.json`, lock-файлы) добавлены
      только с явным разрешением и обоснованием; нет лишних пакетов.
- [ ] Новые env-переменные имеют дефолт, описаны в `.env.example` и не содержат
      секретов; production-дефолты безопасны (`DEV_MODE=false`, live-режимы выключены).
- [ ] CI/конфиги не ослабляют проверки, права и секреты; изменения workflow
      соответствуют задаче.

### 2.1. Архитектура и контракты (см. `architecture-guidelines`)

- [ ] При изменении API/формы данных синхронны `backend/app/schemas.py`,
      `specs/.../contracts/api.md` и `frontend/src/types.ts`; новые/изменённые
      эндпоинты имеют явную Pydantic-схему/`response_model` (не `dict`).
- [ ] Нет новых `any`/`@ts-ignore`/`@ts-expect-error`/небезопасных `as`; backend-типы
      явные; ошибки не проглатываются (`except Exception: pass`, пустой `catch`,
      `console.log`), доменные ошибки маппятся в HTTP на границе.
- [ ] Нет длинных `if/elif/switch` по типам, где нужен типизированный реестр/стратегия.
- [ ] Роутеры тонкие; нет импортов приватных хелперов другого роутера; ORM-модели не
      отдаются наружу; чистая логика не зависит от FastAPI/SQLAlchemy/SDK; интеграции —
      через порт+адаптер с fake в тестах.
- [ ] Frontend: новый код в `features/<feature>/` с `index.ts`, нет кросс-импортов
      между фичами, общее — в `shared/` по rule of three, `app/` только композиция,
      компоненты тонкие, запросы в хуках.
- [ ] Нет очевидных комментариев, `TODO`/`FIXME`-заглушек, закомментированного и
      мёртвого кода; YAGNI/KISS соблюдены.

### 3. Стиль, нейминг и чистота

- [ ] Имена файлов/символов соответствуют конвенциям проекта (см.
      `stack-standards`): FastAPI routers/schemas, React components/hooks, env в
      `Settings`.
- [ ] Нет мёртвого кода, неиспользуемых импортов/переменных/алиасов, отладочных
      `print`/`console.log`, закомментированного кода, `TBD`/`FIXME` без причины.
- [ ] Нет устаревших идиом (Pydantic v1, SQLAlchemy 1.x, `@app.on_event`,
      `datetime.utcnow()`, `requests` в async и т.п.).
- [ ] Комментарии объясняют неочевидное; нет дублирования длинного обоснования из ADR.

### 4. Тесты и доказательства

- [ ] Изменения поведения покрыты тестами; для багов есть падающий регрессионный тест
      и RED/GREEN-доказательство.
- [ ] Тесты не ослаблены, не замокано то, что проверяется, нет `waitForTimeout` и
      зависимости от порядка; новые E2E изолированы.
- [ ] Указаны точные команды проверок и свежие результаты (`pytest`, `typecheck`,
      `test:e2e`, `./scripts/check.sh`); `git diff --check` чистый.
- [ ] Тесты не трогают реальные внешние сервисы/секреты и не отправляют сообщения.

### 5. Безопасность и приватность

- [ ] Нет секретов/токенов/`initData`/PII в коде, тестах, логах, ADR и diff.
- [ ] Не ослаблены auth/allowlist/approval/idempotency/rate limiting/CORS; test-only
      код закрыт условиями и токеном.
- [ ] Нет новых опасных конструкций (SQL-конкатенация, `eval/exec`, `shell=True`,
      `dangerouslySetInnerHTML`, path traversal). При сомнении — прогнать линзу
      `security-audit`.

### 6. ADR и документация

- [ ] На каждое нетривиальное решение есть ADR в `docs/adr/NNNN-<task-id>-<slug>.md`
      или явное `ADR: no new decisions`.
- [ ] `ADR:`-ссылки стоят над затронутыми классами/методами/функциями/компонентами/
      константами, ведут на существующие файлы и совпадают с кодом.
- [ ] Обновлены нужные доки (`README`, `.env.example`, `ORCHESTRATION.md`), если
      изменились env/запуск/поведение.

### 7. Git-гигиена

- [ ] `git status` не содержит неожиданных staged/untracked файлов; миграции
      согласованы со схемой; lock-файлы обновлены вместе с зависимостями.
- [ ] Коммит/пуш/PR не сделаны без отдельного подтверждения пользователя.
- [ ] Diff не содержит конфликтных маркеров, пустых файлов и случайных удалений.

## Выход

```text
Verdict: PASS | CHANGES_REQUIRED

Scope: <files changed / allowed files> — ok or список лишних
Checklist:
- Scope/chужие модули: ok / finding
- Dependencies/config: ok / finding
- Style/cleanliness: ok / finding
- Tests/evidence: ok / finding
- Security/privacy: ok / finding
- ADR/docs: ok / finding
- Git hygiene: ok / finding

Findings (P0/P1/P2):
- [file:line or file] Проблема. Почему блокирует/не блокирует. Что сделать.

Checks run:
- git diff --check — <result>
- ...
```

`PASS` только если нет P0/P1. Если менялись только рабочие файлы без коммита —
явно напиши, что коммит/пуш не выполнялись.
