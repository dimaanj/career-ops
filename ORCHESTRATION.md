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
    локальные исходники/типы установленных пакетов;
  - `spec-github-issue` — создание и обновление GitHub issue по спеке: таблица
    before → after, целевая Mermaid-диаграмма архитектуры, scope, требования, acceptance
    checklist и delivery-статус; текст проходит через `asd-ste100` (STE-flavored);
  - `pr-description` — создание и обновление тела PR по спеке: реальная таблица
    before → after, актуальная Mermaid-диаграмма архитектуры на head PR, проверки, ADR,
    риски; текст проходит через `asd-ste100` (STE-flavored);
  - `spec-visualization` — визуальные блоки для спек, issue и PR: KPI-таблица, Mermaid
    волны и таймлайн, сворачиваемые `<details>`-таблицы, GitHub alert-выноски и правила
    GitHub-safe Markdown; опциональный self-contained HTML-отчёт из JSON.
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
| Визуальные доказательства | `docs/evidence/README.md` | E2E worker + `pr-description`/`spec-github-issue` | 2–5 скриншотов ключевых флоу в PR и issue для UI-изменений |
| Визуальные сводки | `orchestration/REPORT_TEMPLATE.json`, `scripts/build_spec_report.py` | `spec-visualization` + `codemie-html-report` | KPI-таблицы, Mermaid-волны/таймлайн, `<details>`, alert и опциональный HTML-отчёт |
| GitHub issue спеки | проектный шаблон `orchestration/ISSUE_TEMPLATE.md` | `spec-github-issue` | Этап BRANCH, обновления статуса/PR/merge |
| Описание PR | проектный шаблон `orchestration/PR_TEMPLATE.md` | `pr-description` | Этап PR, обновления после rebase/merge/новых проверок |
| Язык доставки | ASD-STE100 (STE-flavored) | `asd-ste100` | Тексты issue и PR, README/ADR/отчёты для человека |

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
| 3.4. BRANCH | Оркестратор | `spec-github-issue` + `orchestration/ISSUE_TEMPLATE.md`, git worktree/branch, анализ пересечений файлов и зависимостей | GitHub issue с `spec`+`priority:*`, before/after и Mermaid-архитектурой; ветка/worktree/base, матрица параллельности, PR stack и merge order; обновлён `orchestration/STATUS.md` | у каждой спеки свой issue/worktree/PR; пересечения файлов не идут параллельно |
| 3.5. CONTRACTS | Implementer/test-writer worker | `architecture-guidelines` | `schemas.py` + `contracts/api.md` + `types.ts` (или `none — <reason>`), контрактные тесты | контракт синхронен до реализации |
| 4. IMPLEMENT | Orca worker `--agent dsh` | `orca orchestration worker-start`; skills architecture-guidelines, TDD, stack-standards, docs-lookup | изменения кода + RED/GREEN-отчёт | проверка evidence |
| 5. REVIEW | Новый Orca worker, read-only | `requesting-code-review`, `architecture-guidelines`, `security-audit`, `test-quality-review` + `.opencode/agents/jobsearch-reviewer.md` | P0/P1/P2, architecture/security/test-quality отчёты, `Declined to judge` | вердикт |
| 6. FIX + TESTS | Implementer + test-writer / Playwright worker | `systematic-debugging`, `orca orchestration send`, `worker-start` | причина, падающий тест, фикс, регрессионные тесты | все P0/P1 закрыты |
| 6.2. SIMPLIFY | Implementer (allowed files) | `code-simplifier` | упрощение без изменения поведения; тесты зелёные | рефакторинг не меняет контракт |
| 6.5. ADR | Оркестратор + implementer | проверка `docs/adr/**` и ссылок в коде | ADR-заметки и `ADR:`-ссылки | на каждую задачу есть ADR или `no new decisions` |
| 6.8. DIFF_REVIEW | Новый read-only worker | `pr-diff-reviewer` + чек-лист handoff/AGENTS | отчёт PASS/CHANGES_REQUIRED по git diff | только allowed files, нет новых зависимостей/секретов, ADR/тесты есть |
| 7. VERIFY | Оркестратор | `verification-before-completion`, `./scripts/check.sh`, `docs/evidence/README.md`, `spec-visualization` | свежие зелёные проверки, скриншоты ключевых флоу и актуальные visual summary/report или `Visual evidence: none — <reason>` | **Human acceptance** |
| 8. DONE | Оркестратор | — | итог: outcome, evidence, blockers | локальный результат принят пользователем |
| 8.5. PR | Оркестратор + воркеры | `pr-description`, `spec-github-issue`, `orchestration/PR_TEMPLATE.md`, `orchestration/ISSUE_TEMPLATE.md`, `orchestration/PARALLEL_SPECS.md` | PR по спеке/stack с `Closes #<issue>`, таблицей before → after, актуальной Mermaid-архитектурой, checks, ADR, merge order; обновлённый issue; PR URL и merge SHA | **Human approval** на commit/push/PR; merge — без отдельного апрува после зелёного merge gate |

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
- Одна спека = GitHub issue + отдельная ветка/worktree/PR. Параллельные спеки не пишут в один worktree.
- GitHub issue обязателен для каждой активной спеки; PR начинается с `Closes #<issue>`.
- `orchestration/STATUS.md` обновляется оркестратором после каждого `[STATE: ...]` маркера;
  смотреть статус: `./scripts/orchestrator-status.sh` или `watch -n 3 ./scripts/orchestrator-status.sh`.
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
    скриншоты ключевых флоу есть для UI-изменений или записано
    `Visual evidence: none — <reason>`, `./scripts/check.sh` зелёный, пользователь принял
    результат, задачи в `tasks.md` отмечены.

## 8.1. Параллельные спеки, worktree и PR

Полный чек-лист: [`orchestration/PARALLEL_SPECS.md`](orchestration/PARALLEL_SPECS.md),
шаблон PR: [`orchestration/PR_TEMPLATE.md`](orchestration/PR_TEMPLATE.md), шаблон issue:
[`orchestration/ISSUE_TEMPLATE.md`](orchestration/ISSUE_TEMPLATE.md), скиллы
[`spec-github-issue`](.opencode/skills/spec-github-issue/SKILL.md) и
[`pr-description`](.opencode/skills/pr-description/SKILL.md).

- Одна спека = отдельная ветка (`Feature Branch` из `spec.md` или `spec/<feature-id>`),
  отдельный git worktree и один PR; разбиение спеки на несколько PR оформляется как
  stack с явной базой (`base = parent branch`).
- Параллельно запускаются только спеки с непересекающимися owned files и без зависимости
  друг от друга. Пересекающиеся hotspots и зависимости идут волнами.
- Перед стартом оркестратор фиксирует в handoff ветку, worktree, base, PR base, другие
  owned files, диапазон ADR-номеров. Воркер не выходит за свой worktree и allowed files.
- После `DONE` и явного апрува пользователя оркестратор коммитит, пушит ветку и открывает
  PR через `pr-description` по шаблону `orchestration/PR_TEMPLATE.md`: summary, реальная
  таблица before → after, актуальная Mermaid-диаграмма архитектуры, скриншоты ключевых
  флоу, spec/FR/SC, grouped files, contracts, verification table с RED/GREEN, ADR, risks,
  merge order.
- Визуальные доказательства: для UI-изменений E2E-воркер или задача захвата сохраняет 2–5
  скриншотов ключевых флоу в `docs/evidence/<spec-id>/` по `docs/evidence/README.md`.
  Оркестратор проверяет их на текущем head, вставляет в PR и issue через raw URL с SHA и
  следит, чтобы на изображениях были только seeded/synthetic данные. Если UI не менялся,
  в PR и issue пишется `Visual evidence: none — <reason>`.
- Визуальные сводки для issue, spec и PR строятся по `spec-visualization`: 3–5 ключевых
  цифр в таблице, Before → After, Mermaid для волн/таймлайна, короткая таблица
  достигнуто/доработать, длинные таблицы под `<details>`, callout через GitHub alert.
  В GitHub не вставляются кастомные HTML-карточки, CSS, шрифты и Chart.js.
- Для большой спеки или многоволновой поставки можно вести `docs/evidence/<spec-id>/report.json`.
  `python3 scripts/build_spec_report.py .../report.json` создаёт `report.md` и
  `report.src.html`. HTML собирается в self-contained `report.html` через глобальный скилл
  `codemie-html-report` и открывается офлайн. В issue и PR даётся ссылка с SHA; основные
  факты остаются в тексте issue/PR.
- Issue спеки создаётся и обновляется через `spec-github-issue` по
  `orchestration/ISSUE_TEMPLATE.md`: проблема, outcome, таблица before → after, целевая
  Mermaid-архитектура, scope, requirements, acceptance checklist, delivery table и ссылки.
  Оркестратор обновляет issue при смене статуса, появлении PR и после merge.
- Тексты PR и issue пишутся на STE-flavored English по `asd-ste100`. Перед отправкой
  оркестратор прогоняет `.opencode/skills/asd-ste100/scripts/ste-lint.py` по prose-части и
  убирает hard findings. Диаграммы и таблицы сверяются с текущим diff и кодом.
- Merge queue: PR мержатся автоматически в порядке зависимостей без отдельного апрува,
  если merge gate зелёный (свежие `./scripts/check.sh` и `git diff --check` на head PR,
  P0/P1 закрыты, контракты синхронизированы, описание PR соответствует head). После merge
  родителя дочерняя ветка rebase/update, конфликты решает implementer-воркер в allowed
  files, затем свежие проверки и обновление before/after, диаграммы и evidence в PR.
- `pr-diff-reviewer`/CI на актуальном head PR — финальный гейт перед merge;
  непройденные P0/P1 блокируют merge, P2 уходят в follow-up.
- GitHub-трекинг: issue на спеку (labels `spec`, `priority:P0`/`priority:P1`), PR с
  `Closes #<issue>`, человекочитаемый статус в `orchestration/STATUS.md`; GitHub Project
  опционален и не блокирует флоу. Если GitHub не закрыл issue после merge, оркестратор
  закрывает его и ставит статус `Merged`.

## 9. Playwright E2E в пайплайне

Playwright поднимает отдельный backend и изолированную БД на прогон
(`frontend/playwright.config.ts`, ADR 0008):

- Env-контракт: `E2E_PORT` (по умолчанию `8001`), `E2E_DB` (по умолчанию
  `./data/e2e.db`, относительно `backend/`) и `E2E_RESET_TOKEN` (по умолчанию
  `e2e-reset-token`, только для E2E). `webServer` удаляет выбранную БД
  (+`-wal`/`-shm`), выполняет `alembic upgrade head` и запускает uvicorn с
  `DEV_MODE=true`, `APP_ENV=development`, `E2E_TEST_MODE=true`, `E2E_RESET_TOKEN`,
  `SEED_DEMO=true`, `DATABASE_URL=sqlite:///<E2E_DB>`.
- `frontend/e2e/fixtures.ts` экспортирует `test`/`expect` с auto-фикстурой `resetDb`:
  перед каждым тестом она вызывает `POST /api/v1/test/reset` с `X-E2E-Token` и
  проверяет `200 {"status": "reset"}`. Все spec-файлы импортируют `test` из
  `./fixtures`, поэтому порядок тестов не важен; локально `workers: 1`,
  параллельность достигается CI shards.
- Backend раздаёт `frontend/dist`, поэтому тесты проверяют собранный Mini App.
  Тесты: `miniapp.spec.ts` (обзор, вакансии, апрув с правкой, агент),
  `sse-live.spec.ts` (live SSE `Ждут апрува: 3 → 2` ≤5 с без reload и заголовок
  `Last-Event-ID` при реконнекте), `polling-fallback.spec.ts` (обновление ≤15 с при
  заблокированном SSE). Backend-тесты SSE/reset лежат в `backend/tests/test_sse.py` и
  `backend/tests/test_test_support.py`.
- Запуск: `cd frontend && npm run test:e2e` (сборка + Chromium, viewport 390×844).
  После `npm run build` один тест из середины:
  `npx playwright test e2e/sse-live.spec.ts`; свои порт/БД:
  `E2E_PORT=8101 E2E_DB=./data/e2e-1.db npx playwright test`; shard-запуск:
  `E2E_PORT=8102 E2E_DB=./data/e2e-2.db npx playwright test --shard=2/2`.
- Артефакты падений: `frontend/test-results/` (screenshot, trace).
- CI (`.github/workflows/ci.yml`): job `test` (backend `uv run pytest`, frontend
  `npm run typecheck` и `npm run build`) и job `e2e` (matrix `shard: [1, 2]`, порты
  `8101`/`8102`, БД `./data/e2e-1.db`/`./data/e2e-2.db`,
  `npx playwright test --shard=<n>/2`, артефакты `playwright-artifacts-shard-<n>`).

В пайплайне агента E2E-воркер получает роль `jobsearch-e2e-playwright`: добавляет тест
на каждый пользовательский сценарий и на каждый исправленный баг, если он воспроизводим
в браузере. Для нового поведения сначала фиксируется падающий тест (TDD RED), затем
минимальная реализация и GREEN. Тесты обязательны до ревью-вердикта `APPROVE`.

Полный локальный гейт:

```bash
./scripts/check.sh
```

Он запускает `backend uv run pytest`, `frontend npm run typecheck` и
`frontend npm run test:e2e`. Перед сдачей и коммитом дополнительно проверяются
`cd frontend && npm run build`, `git diff --check` и (при изменениях E2E/CI) shard-прогон
`npx playwright test --shard=1/2` и `--shard=2/2` с разными `E2E_PORT`/`E2E_DB`.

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
2. **GitHub Actions добавлен** (`.github/workflows/ci.yml`): job `test` (backend pytest,
   frontend typecheck/build) и job `e2e` (matrix shard 1/2 с изолированными
   `E2E_PORT`/`E2E_DB`), артефакты падений. Остаётся push в GitHub и расширение гейтов
   из `ongoing/P1-006-production-quality/` (ruff/mypy/coverage/ESLint/audit).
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
10. **SSE покрыт тестами (P0-003):** backend lifecycle/`Last-Event-ID`/heartbeat и E2E
    live SSE/polling fallback.
11. **Редактирование CV ограничено текстом.** Нет PDF-превью, визуального diff CV,
    настроек профиля в UI (settings endpoint есть, экрана нет).
12. **Нет очереди исполнения и follow-up.** `approve` создаёт `sent` синхронно; нет
    статусов `sending/failed`, ретраев, чтения ответов и напоминаний.
13. **E2E-тесты изолированы (P0-003):** reset-фикстура перед каждым тестом, свежая БД и
    отдельный порт на прогон/shard.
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
6. После приёмки и отдельного апрува оркестратор откроет PR через `pr-description` по
   шаблону с `Closes #<issue>`, таблицей before → after и Mermaid-архитектурой; merge идёт
   автоматически после зелёного merge gate, затем merge queue для параллельных спек.
