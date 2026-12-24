# Оркестрация разработки Telegram Mini App

Документ описывает рабочий флоу от идеи до принятого изменения. Оркестратор координирует
этапы и запускает воркеров через Orca. Реализацию, ревью и тесты делают отдельные
воркеры с чистым контекстом.

## 1. Где лежат скиллы и почему

OpenCode ищет скиллы в двух уровнях:

| Уровень | Путь | Назначение |
|---|---|---|
| Глобальный | `~/.config/opencode/skills/`, `~/.agents/skills/` | Общие скиллы для всех проектов: cmux, gitnexus, asd-ste100, grill-me и др. |
| Проектный | `<repo>/.opencode/skills/` | Скиллы конкретного проекта, версионируются вместе с кодом |
| Команды Spec Kit | `<repo>/.opencode/commands/` | `/speckit.*` ставит `specify init --integration opencode` |

Почему раньше скиллов не было в воркспейсе:

- `grill-me`, `grilling`, `asd-ste100` установлены глобально, чтобы работать в разных проектах.
- Многие глобальные скиллы — симлинки на `work/smn/...`, то есть принадлежат другому проекту.
- `orchestration` — заглушка, которая загружает версионный гайд из Orca.
- `career-ops` — не один SKILL.md, а отдельный workspace с Node-скриптами, поэтому живёт
  в `career-ops/` и не переносится в `.opencode/skills`.

Что сделано для переносимости проекта:

- В `.opencode/skills/` добавлены проектные копии: `grill-me`, `grilling`, `asd-ste100`,
  `orchestration`. Проектная копия имеет приоритет над глобальной.
- Добавлены проектные workflow-скиллы из лучших практик (адаптированы под стек и
  конституцию проекта):
  - `brainstorming` — цель, варианты подхода, дизайн и гейт до плана/кода;
  - `writing-plans` — план с точными файлами, интерфейсами, TDD-шагами и self-review;
  - `test-driven-development` — железное правило RED → GREEN → REFACTOR и правила
    честных тестов;
  - `systematic-debugging` — расследование причины до фикса, после 3 неудач —
    архитектурный вопрос;
  - `requesting-code-review` — свежий read-only ревьюер, точный контекст, severity и
    `Declined to judge`;
  - `code-simplifier` — проход упрощения после зелёных тестов: мёртвый код, early
    return, дублирование, преждевременные абстракции без изменения поведения;
  - `security-audit` — OWASP-проверка изменённого кода: auth/initData, инъекции, XSS,
    секреты/PII, лимиты, test-only роуты, HITL и внешние вызовы;
  - `test-quality-review` — проверка самих тестов: называемая поломка, отсутствие
    mock-only/тавтологий/подгонки, edge cases, mutation check;
  - `pr-diff-reviewer` — финальный read-only проход по `git diff` перед DONE/commit:
    scope и чужие модули, зависимости, стиль/нейминг, тесты, ADR/доки, git-гигиена;
  - `architecture-guidelines` — адаптация Fullstack Engineering Guidelines: contract-first
    через `schemas.py`/`contracts/api.md`/`types.ts`, строгая типизация, реестры вместо
    длинных ветвлений, типизированные ошибки, тонкие роутеры/компоненты,
    ports/adapters для интеграций, вертикальные срезы frontend и verification loop;
  - `verification-before-completion` — свежие доказательства до любых заявлений «готово»;
  - `stack-standards` — актуальные паттерны FastAPI/Pydantic v2/SQLAlchemy 2/Alembic и
    React 19/TS/Vite/Playwright, запрет устаревших идиом;
  - `docs-lookup` — проверка актуальной документации библиотек через Context7 MCP или
    локальные исходники/типы установленных пакетов.
- В корневом `opencode.json` подключён MCP-сервер Context7
  (`https://mcp.context7.com/mcp`). Для повышенных лимитов задайте `CONTEXT7_API_KEY`.
  Если MCP недоступен воркеру DSH, `docs-lookup` требует fallback на официальные доки и
  локальные исходники установленной версии.
- Команды Spec Kit уже лежат в `.opencode/commands/`.
- Агенты оркестратора лежат в `.opencode/agents/`.

Важно: если обновить глобальный `grill-me` или `asd-ste100`, проектная копия не обновится
автоматически. Обновляйте обе копии или удалите проектную, если нужна только глобальная.

### 1.1. Внешние источники практик и куда они встроены

| Категория | Источник | Проектный скилл | Где применяется |
|---|---|---|---|
| Процесс и TDD | `obra/superpowers`: brainstorming, writing-plans, test-driven-development | `brainstorming`, `writing-plans`, `test-driven-development` | Этапы GRILL → PLAN → IMPLEMENT → FIX_AND_TESTS |
| Ревью и отладка | `obra/superpowers`: requesting-code-review, systematic-debugging | `requesting-code-review`, `systematic-debugging` | Этапы REVIEW и FIX_AND_TESTS |
| Подтверждение результата | `obra/superpowers`: verification-before-completion | `verification-before-completion` | Отчёты воркеров, этапы VERIFY и DONE |
| Стандарты стека | `anthropics/skills`, `skills.sh` | `stack-standards` | Handoff'ы implementer/reviewer/E2E, ревью-линза «чистота и стиль» |
| Архитектура | Fullstack Engineering & Architecture Guidelines (адаптировано) | `architecture-guidelines` | PLAN, CONTRACTS, IMPLEMENT, REVIEW, SIMPLIFY, DIFF_REVIEW |
| Упрощение кода | практики refactoring/code-simplifier | `code-simplifier` | Этап SIMPLIFY после зелёных тестов, ревью-линза чистоты |
| Безопасность | OWASP-style security-audit | `security-audit` | Self-check implementer'а, этап REVIEW, финальный diff-гейт |
| Качество тестов | test-quality-review | `test-quality-review` | Test-writer, playwright E2E, этап REVIEW, мутационная проверка |
| Финальный diff | pr-diff-reviewer | `pr-diff-reviewer` | Этап DIFF_REVIEW перед VERIFY/DONE и commit |
| Документация | Context7 MCP + локальные доки | `docs-lookup` | Перед использованием незнакомого API; отчёт «Docs checked» |

Проектные копии — источник истины для воркеров. Атрибуция и ссылки на оригиналы лежат в
`.opencode/skills/ATTRIBUTION.md`.

## 2. Схема флоу

```mermaid
flowchart TD
  A[INTAKE: цель и блокеры] --> B[BRAINSTORM + GRILL: варианты, решения]
  B --> C[SPEC: speckit.specify + clarify]
  C --> D[PLAN: writing-plans + speckit.plan/tasks]
  D --> E{Human gate: approve plan?}
  E -->|revise| C
  E -->|approve| E1[BRANCH: worktree + branch + PR base/dependencies]
  E1 --> E2[CONTRACTS: schemas.py + contracts/api.md + types.ts]
  E2 --> F[Orca implementer: TDD RED → GREEN → REFACTOR]
  F --> F2[docs-lookup перед новым API, stack-standards]
  F2 --> G[Fresh reviewer: requesting-code-review]
  G --> H{Verdict}
  H -->|CHANGES_REQUESTED| I[Fix: systematic-debugging + failing test first]
  I --> G
  H -->|APPROVE| J[Playwright E2E + regression gate]
  J --> J1[code-simplifier: рефакторинг после GREEN]
  J1 --> J2[ADR: решения и ссылки в коде]
  J2 --> J3[pr-diff-reviewer: финальный git diff]
  J3 --> K[scripts/check.sh + verification-before-completion]
  K --> L{Human acceptance}
  L -->|accept| M[DONE]
  L -->|changes| I
  M --> M2{PR approved?}
  M2 -->|yes| M3[PR: commit + push + PR + merge queue]
  M2 -->|no| M4[wait / keep local branch]
```

## 3. Роли агентов

Файлы лежат в `.opencode/agents/`. В Orca воркер получает роль через handoff-файл.

| Агент | Режим | Зона ответственности |
|---|---|---|
| `jobsearch-orchestrator` | primary/all | Этапы, гейты, handoff-файлы, ADR-гейт, запуск и контроль Orca-воркеров |
| `jobsearch-implementer` | subagent | Код backend/frontend строго в allowed files, ADR-заметки и ссылки в коде |
| `jobsearch-reviewer` | subagent, read-only | Независимое ревью по спеке, конституции, безопасности, ADR и тестам |
| `jobsearch-test-writer` | subagent | Pytest-регрессии и точечные тесты; не правит production-код |
| `jobsearch-e2e-playwright` | subagent | Playwright E2E, конфиг, стабильные селекторы, отчёты о падениях |

## 4. Этапы работы оркестратора

| Этап | Кто | Инструмент | Артефакт | Гейт |
|---|---|---|---|---|
| 0. INTAKE | Оркестратор | чтение репозитория | формулировка цели, блокеры | нет |
| 1. GRILL / BRAINSTORM | Оркестратор + пользователь | skills `brainstorming`, `grilling` или `/grill-me` в новом чате | варианты и решения в `grill.md` | подтверждение дизайна/ответы пользователя |
| 2. SPEC | Оркестратор | `/speckit.specify`, `/speckit.clarify` | `spec.md`, `plan.md`, `tasks.md` | нет |
| 3. PLAN | Оркестратор | `writing-plans`, `architecture-guidelines`, `/speckit.plan`, `/speckit.tasks`, `speckit.analyze` | план с контрактами, TDD-шагами и self-review, задачи | **Approve plan** от пользователя |
| 3.4. BRANCH | Оркестратор | git worktree/branch, анализ пересечений файлов и зависимостей | ветка/worktree/base, матрица параллельности, PR stack и merge order | у каждой спеки свой worktree; пересечения файлов не идут параллельно |
| 3.5. CONTRACTS | Implementer/test-writer worker | `architecture-guidelines` | `schemas.py` + `contracts/api.md` + `types.ts` (или `none — <reason>`), контрактные тесты | контракт синхронен до реализации |
| 4. IMPLEMENT | Orca worker `--agent dsh` | `orca orchestration worker-start`; skills architecture-guidelines, TDD, stack-standards, docs-lookup | изменения кода + RED/GREEN-отчёт | проверка evidence |
| 5. REVIEW | Новый Orca worker, read-only | `requesting-code-review`, `architecture-guidelines`, `security-audit`, `test-quality-review` + `.opencode/agents/jobsearch-reviewer.md` | P0/P1/P2, architecture/security/test-quality отчёты, `Declined to judge` | вердикт |
| 6. FIX + TESTS | Implementer + test-writer / Playwright worker | `systematic-debugging`, `orca orchestration send`, `worker-start` | причина, падающий тест, фикс, регрессионные тесты | все P0/P1 закрыты |
| 6.2. SIMPLIFY | Implementer (allowed files) | `code-simplifier` | упрощение без изменения поведения; тесты зелёные | рефакторинг не меняет контракт |
| 6.5. ADR | Оркестратор + implementer | проверка `docs/adr/**` и ссылок в коде | ADR-заметки и `ADR:`-ссылки | на каждую задачу есть ADR или `no new decisions` |
| 6.8. DIFF_REVIEW | Новый read-only worker | `pr-diff-reviewer` + чек-лист handoff/AGENTS | отчёт PASS/CHANGES_REQUIRED по git diff | только allowed files, нет новых зависимостей/секретов, ADR/тесты есть |
| 7. VERIFY | Оркестратор | `verification-before-completion`, `./scripts/check.sh` | свежие зелёные проверки | **Human acceptance** |
| 8. DONE | Оркестратор | — | итог: outcome, evidence, blockers | локальный результат принят пользователем |
| 8.5. PR | Оркестратор + воркеры | `gh pr create`, `orchestration/PR_TEMPLATE.md`, `orchestration/PARALLEL_SPECS.md` | PR по спеке/stack, checks, ADR, merge order; PR URL и merge SHA | **Human approval** на commit/push/PR; merge — без отдельного апрува после зелёного merge gate |

## 5. Grill-me

Grill нужен до спецификации, когда идея ещё размыта. Запускайте в новом чате или попросите
оркестратора провести сессию через skill `grilling`.

Правила:

- Вопросы задаются раундами: весь текущий frontier за один раунд, с рекомендованным
  ответом на каждый вопрос.
- Факты о коде и окружении ищет агент, решения принимает пользователь.
- Итог сессии сохраняется в `specs/<feature>/grill.md` или в раздел Assumptions спеки.
- Grill не пишет код и не создаёт план реализации.

## 6. Spec Kit

Команды Spec Kit уже в `.opencode/commands/`. Текущая фича:
`specs/001-telegram-mini-app/`.

Порядок для фичи:

1. `/speckit.specify` — требования, истории, критерии успеха.
2. `/speckit.clarify` — закрыть неоднозначности до плана.
3. `/speckit.plan` — архитектура и контракты.
4. `/speckit.tasks` — упорядоченные задачи с трассировкой на `FR-*`/`SC-*`.
5. `/speckit.analyze` — проверка согласованности артефактов.

Перед стартом реализации задачи в `tasks.md` должны быть закрыты или явно отложены.

## 7. Orca-оркестрация

Гайд версии Orca загружается командой:

```bash
orca skills get orchestration
```

Запуск воркера для одной спеки в текущем workspace:

```bash
orca orchestration worker-start \
  --environment local \
  --spec-file orchestration/tasks/<task-id>.md \
  --worktree current \
  --agent dsh \
  --task-title "Implement <task-id>: <short title>" \
  --json
```

Для параллельной спеки — отдельный worktree и ветка:

```bash
orca orchestration worker-start \
  --environment local \
  --spec-file orchestration/tasks/<feature>-<task>.md \
  --worktree new-child --name <feature-id> \
  --agent dsh \
  --task-title "Implement <task-id>: <short title>" \
  --json
```

Правила:

- `--agent dsh` используется для воркеров, потому что выбрана модель DeepSeek.
- Handoff-файл создаётся по шаблону `orchestration/HANDOFF_TEMPLATE.md`.
- Одна спека = отдельная ветка/worktree/PR. Параллельные спеки не пишут в один worktree.
- Перед параллельным запуском проверяется пересечение файлов и зависимостей; общие hotspots
  (`config.py`, `main.py`, `schemas.py`, `types.ts`, CI, `scripts/check.sh`, `README.md`,
  `docs/adr/README.md`, миграции, `pyproject.toml`, `package.json`) требуют волны или
  stacked PR.
- После запуска воркеров оркестратор завершает ход. Orca сам разбудит по сообщению.
- Чтение результата: `orca orchestration worker-read --dispatch <dispatch_id>`.
- Правки и ответы: `orca orchestration send --to dispatch:<dispatch_id> --subject '<title>' --body '<message>'`.
- Независимое ревью и тесты — всегда новые воркеры, не тот же implementer.
- При падении `worker-start` следовать recovery из гайда Orca, не повторять вслепую.
- Коммит/push/PR — только после явного подтверждения пользователя. Merge открытого PR
  выполняется без отдельного апрува, если merge gate зелёный.

## 8. Review → правки → регрессионные тесты

1. Reviewer получает diff, base/head SHAs или список файлов и ссылки на `spec.md`,
   `plan.md`, `tasks.md`, `contracts/api.md`, конституцию, ADR; историю сессии не получает.
2. Reviewer — свежий read-only воркер, не диспатчит субагентов и не правит файлы.
   Проверяет спеку, безопасность через `security-audit`, HITL, тесты через
   `test-quality-review`, архитектуру через `architecture-guidelines` (контракты,
   типизация, реестры, ошибки, границы модулей/порты, срезы frontend), чистоту кода
   через `code-simplifier` и `stack-standards`, ADR-ссылки; отдельно перечисляет
   `Declined to judge`.
3. Findings: `P0` блокер, `P1` обязателен до merge, `P2` follow-up.
4. P0/P1 уходят implementer'у с точными файлами, строками и ожидаемым поведением.
5. Для бага и любого падающего теста — `systematic-debugging`: воспроизведение,
   доказательства по слоям, корневая причина `file:line`, падающий тест до фикса, один
   минимальный фикс, зелёный полный прогон. После 3 неудачных фиксов — вопрос архитектуры.
6. После существенных правок — повторное ревью свежим воркером.
7. Когда полный набор зелёный — этап `SIMPLIFY` по `code-simplifier`: мёртвый код,
   early return, дублирование, реестры вместо длинных ветвлений, преждевременные
   абстракции, очевидные комментарии/TODO/проглоченные ошибки; поведение не меняется,
   тесты после каждого шага остаются зелёными.
8. На этапе `ADR` оркестратор проверяет ADR-заметки и ссылки в коде. Недостающие заметки
   добавляет implementer, а не оркестратор.
9. На этапе `DIFF_REVIEW` свежий read-only воркер проходит `pr-diff-reviewer` по
   `git status`/`git diff`/`git diff --check`: scope и чужие модули, новые зависимости,
   стиль/нейминг, тесты и RED/GREEN-доказательства, безопасность, ADR/доки, git-гигиена.
10. Перед любым «готово» и `commit`/`push` — `verification-before-completion`: свежий
    запуск нужной команды и точный вывод, а не прошлый прогон или отчёт воркера.
    Verification loop по `architecture-guidelines`: `uv run pytest`,
    `npm run typecheck`, `npm run build`, `npm run test:e2e`, `./scripts/check.sh`,
    `git diff --check` (плюс lint/type-гейты, когда появятся в P1-006).
11. Definition of Done: все P0/P1 закрыты, контракты синхронны
    (`schemas.py`/`contracts/api.md`/`types.ts`), `architecture-guidelines` соблюдены,
    RED/GREEN-доказательства есть, `SIMPLIFY` не изменил поведение, `security-audit` и
    `test-quality-review` без P0/P1, `pr-diff-reviewer` PASS, ADR-заметки и ссылки есть,
    `./scripts/check.sh` зелёный, пользователь принял результат, задачи в `tasks.md`
    отмечены.

## 8.1. Параллельные спеки, worktree и PR

Полный чек-лист: [`orchestration/PARALLEL_SPECS.md`](orchestration/PARALLEL_SPECS.md),
шаблон PR: [`orchestration/PR_TEMPLATE.md`](orchestration/PR_TEMPLATE.md).

- Одна спека = отдельная ветка (`Feature Branch` из `spec.md` или `spec/<feature-id>`),
  отдельный git worktree и один PR; разбиение спеки на несколько PR оформляется как
  stack с явной базой (`base = parent branch`).
- Параллельно запускаются только спеки с непересекающимися owned files и без зависимости
  друг от друга. Пересекающиеся hotspots и зависимости идут волнами.
- Перед стартом оркестратор фиксирует в handoff ветку, worktree, base, PR base, другие
  owned files, диапазон ADR-номеров. Воркер не выходит за свой worktree и allowed files.
- После `DONE` и явного апрува пользователя оркестратор коммитит, пушит ветку и открывает
  PR по шаблону (summary, spec, FR/SC, contracts, checks, ADR, risks, merge order).
- Merge queue: PR мержатся автоматически в порядке зависимостей без отдельного апрува,
  если merge gate зелёный (свежие `./scripts/check.sh` и `git diff --check` на head PR,
  P0/P1 закрыты, контракты синхронизированы). После merge родителя дочерняя ветка
  rebase/update, конфликты решает implementer-воркер в allowed files, затем свежие проверки.
- `pr-diff-reviewer`/CI на актуальном head PR — финальный гейт перед merge;
  непройденные P0/P1 блокируют merge, P2 уходят в follow-up.

## 9. Playwright E2E в пайплайне

Playwright уже добавлен:

- `frontend/playwright.config.ts` поднимает backend на `127.0.0.1:8001` с
  `DEV_MODE=true`, `SEED_DEMO=true`, `DATABASE_URL=sqlite:///./data/e2e.db`.
- Backend раздаёт `frontend/dist`, поэтому тест проверяет собранный Mini App.
- Тесты лежат в `frontend/e2e/miniapp.spec.ts`: обзор, вакансии, апрув с правкой и
  одобрением, экран агента.
- Запуск: `cd frontend && npm run test:e2e` (сборка + Chromium, viewport 390×844).
- Артефакты падений: `frontend/test-results/` (screenshot, trace).

В пайплайне агента E2E-воркер получает роль `jobsearch-e2e-playwright`: добавляет тест
на каждый пользовательский сценарий и на каждый исправленный баг, если он воспроизводим
в браузере. Тесты обязательны до ревью-вердикта `APPROVE`.

Полный локальный гейт:

```bash
./scripts/check.sh
```

Он запускает `backend uv run pytest`, `frontend npm run typecheck` и
`frontend npm run test:e2e`.

## 9.1. Спеки по пробелам (002–007)

Порядок реализации: **002 → 003 → 004 → 005 → 006 → 007**.
Приоритеты и действия пользователя: [`ongoing/README.md`](ongoing/README.md).

| № | Пробел | Спека | Grill / решения |
|---|---|---|---|
| 002 | Alembic, rate limiting, логи, алерты | `ongoing/P0-002-db-observability/` | `grill.md`: миграции, in-memory лимиты, JSON-логи, dedupe алертов |
| 003 | SSE-тесты и изоляция E2E | `ongoing/P0-003-sse-e2e-isolation/` | `grill.md`: Last-Event-ID, test reset endpoint, CI shards |
| 004 | Реальный Telegram-бот, HTTPS-туннель, строгий auth | `ongoing/P0-004-telegram-real-auth-tunnel/` | `grill.md`: strict E2E, security headers, cloudflared, DEV_MODE |
| 005 | Интеграции hh.kz, Telethon, Hunter.io, Gmail, формы | `ongoing/P1-005-integrations-outreach/` | `grill.md`: режимы simulated/dry_run/live, апрув, лимиты, ошибки |
| 006 | Production-деплой, бэкапы, ruff/mypy/ESLint/coverage | `ongoing/P1-006-production-quality/` | `grill.md`: VPS + Docker + Caddy, backup/restore, 80% coverage |
| 007 | career-ops профиль и KZ-адаптеры | `ongoing/P1-007-career-ops-profile-kz/` | `grill.md`: шаблоны cv/profile/portals, local parsers KZ |

## 9.2. ADR заметки и ссылки в коде

ADR (Architecture Decision Record) фиксирует одно значимое решение задачи. Правила и
шаблон лежат в [`docs/adr/README.md`](docs/adr/README.md) и
[`docs/adr/TEMPLATE.md`](docs/adr/TEMPLATE.md).

- Имя файла: `docs/adr/NNNN-<task-id>-<slug>.md`.
- На каждую задачу implementer создаёт ADR для не-тривиальных решений. Если решений нет,
  в отчёте пишется `ADR: no new decisions`.
- Над классом, методом, функцией, компонентом или важной константой ставится короткая
  ссылка: `# ADR: docs/adr/NNNN-...md`, `// ADR: docs/adr/NNNN-...md` или SQL
  `-- ADR: ...`.
- Оркестратор на этапе `ADR` проверяет наличие файлов, соответствие решению и ссылки в
  коде. Недостающее добавляет implementer через follow-up.
- Reviewer проверяет ADR как часть ревью. Отсутствие ADR или неверная ссылка — finding P1.

## 10. Что упускается сейчас

Приоритет `P0` — без этого нельзя считать процесс и продукт готовыми к реальной работе.

1. **Git-репозиторий и remote настроены** (`main`, GitHub). Стратегия веток/worktree/PR
   описана в разделе 8.1; оркестратор ведёт параллельные спеки в отдельных worktree и
   готовит mergeable PR после подтверждения пользователя.
2. **GitHub Actions добавлен** (`.github/workflows/ci.yml`): backend pytest, frontend
   typecheck/build/Playwright, артефакты падений. Остаётся push в GitHub и расширение
   гейтов из `ongoing/P1-006-production-quality/` (ruff/mypy/coverage/ESLint/audit).
3. **Реальные интеграции не подключены.** `EXECUTION_MODE=simulated`: нет Gmail/SMTP,
   Telegram Telethon, форм, Hunter.io, hh.kz API, Astana Hub, парсинга вакансий. Email
   и сообщения реально не отправляются.
4. **Нет проверки с настоящим Telegram.** Тесты используют синтетический `initData` и
   dev-режим. Нужны бот, `BOT_TOKEN`, `ALLOWED_TELEGRAM_IDS`, HTTPS-туннель и проверка
   на iOS/Android/Desktop.
5. **Alembic добавлен (P0-002).** Есть `0001_initial`, `0002_alerts`, `/readyz` и
   `scripts/db_migrate.sh`. Остаётся подключить миграции к production-entrypoint из
   P1-006.
6. **Rate limiting добавлен (P0-002).** In-memory token bucket работает в одном процессе;
   для нескольких процессов нужен Redis. Остаются P2 follow-ups: eviction и trusted proxy.
7. **Структурированные логи и алерты добавлены (P0-002).** Есть JSON access-log с
   `request_id`, таблица `alerts`, dedupe 15 минут и Telegram/webhook по флагам. Остаются
   отдельная audit-таблица и метрики.
8. **Нет production-деплоя.** Нет Dockerfile/systemd/туннеля, HTTPS-конфига, бэкапов
   SQLite и инструкции по секретам на сервере.

Приоритет `P1` — качество и полнота MVP.

9. **Нет lint/format/coverage-гейтов:** нет `ruff`, `mypy`, ESLint для frontend,
   порога покрытия.
10. **SSE не покрыт автоматическими тестами** на уровне backend и E2E (есть только
    проверка 401).
11. **Редактирование CV ограничено текстом.** Нет PDF-превью, визуального diff CV,
    настроек профиля в UI (settings endpoint есть, экрана нет).
12. **Нет очереди исполнения и follow-up.** `approve` создаёт `sent` синхронно; нет
    статусов `sending/failed`, ретраев, чтения ответов и напоминаний.
13. **E2E-тесты серийные и мутируют общую демо-БД.** Нужна изоляция по тестам или reset
    endpoint, иначе параллельный запуск будет нестабильным.
14. **Нет матрицы устройств/тем.** Не проверены dark/light, safe-area, BackButton,
    MainButton Telegram, accessibility.
15. **`career-ops` не настроен под профиль.** `cv.md`, `profile.yml`, `portals.yml`
    отсутствуют; KZ-адаптеры источников не подключены.
16. **Нет бюджета/лимитов на воркеров Orca** и учёта стоимости токенов по задачам.

## 11. Быстрый старт оркестрации

```bash
cd /Users/Dzmitry_Tamashevich/work/orca/tg
opencode
```

1. Выберите агента `jobsearch-orchestrator`.
2. Опишите задачу.
3. Пройдите `GRILL` → `SPEC` → `PLAN`.
4. Подтвердите план.
5. Оркестратор создаст/проверит ветку и worktree, запустит Orca-воркеров и проведёт
   `REVIEW → FIX_AND_TESTS → SIMPLIFY → ADR → DIFF_REVIEW → VERIFY`.
6. После приёмки и отдельного апрува оркестратор откроет PR по шаблону; merge идёт
   автоматически после зелёного merge gate, затем merge queue для параллельных спек.
