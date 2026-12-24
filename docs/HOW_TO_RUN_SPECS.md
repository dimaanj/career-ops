# Как запускать спеки, гриллить и работать с оркестратором

Практическая инструкция для проекта Job Search Mini App.

## 1. Карта файлов

| Путь | Назначение |
|---|---|
| `specs/001-telegram-mini-app/` | Активная спека MVP, уже реализована |
| `ongoing/README.md` | Доска приоритетов: спеки и действия пользователя |
| `ongoing/P0-*`, `P1-*` | Спеки 002–007 с приоритетом в имени |
| `ongoing/user-actions/` | Действия, которые делаете вы (P0/P1/P2) |
| `TODO.md` | Краткая сводка приоритетов |
| `.opencode/agents/jobsearch-*.md` | Роли: orchestrator, implementer, reviewer, test-writer, Playwright E2E |
| `.opencode/skills/` | Проектные скиллы: `grill-me`, `grilling`, `brainstorming`, `writing-plans`, `test-driven-development`, `systematic-debugging`, `requesting-code-review`, `verification-before-completion`, `stack-standards`, `architecture-guidelines`, `docs-lookup`, `code-simplifier`, `security-audit`, `test-quality-review`, `pr-diff-reviewer`, `spec-github-issue`, `pr-description`, `spec-visualization`, `asd-ste100`, `orchestration` |
| `.opencode/commands/speckit.*.md` | Команды Spec Kit |
| `orchestration/HANDOFF_TEMPLATE.md` | Шаблон задания для Orca-воркера (ветка/worktree, TDD, skills, docs, ADR, evidence) |
| `orchestration/PARALLEL_SPECS.md` | Правила параллельных спек: worktree, пересечения файлов, merge queue |
| `orchestration/PR_TEMPLATE.md` | Шаблон тела PR для доставки спеки (`Closes #<issue>`, before/after, Mermaid) |
| `orchestration/ISSUE_TEMPLATE.md` | Шаблон GitHub issue спеки (before/after, Mermaid-архитектура, acceptance) |
| `docs/evidence/README.md` | Правила скриншотов и опционального визуального отчёта для PR и issue |
| `orchestration/REPORT_TEMPLATE.json` | JSON-шаблон визуальной сводки для issue/spec/PR |
| `scripts/build_spec_report.py` | Сборка GitHub-safe `report.md` и `report.src.html` из JSON |
| `orchestration/STATUS.md` | Живая доска статусов спек, этапов и воркеров |
| `scripts/orchestrator-status.sh` | Печать статуса + активных Orca-воркеров + git status |
| `opencode.json` | Проектный MCP Context7 для актуальной документации библиотек |
| `docs/adr/README.md`, `TEMPLATE.md` | Правила и шаблон ADR-заметок по решениям |
| `ORCHESTRATION.md` | Подробное описание флоу и ролей |
| `scripts/check.sh` | Общий гейт: pytest + typecheck + Playwright E2E |

## 2. Подготовка

```bash
cd /Users/Dzmitry_Tamashevich/work/orca/tg
git status          # рабочая копия должна быть чистой
opencode            # запустить OpenCode в папке проекта
```

В OpenCode выберите агента `jobsearch-orchestrator` (переключатель агентов / Tab)
или начните промпт словами: «Работай как `jobsearch-orchestrator`».

Если сессия старая, откройте новую: так подхватятся проектные агенты и скиллы.

## 3. Быстрый старт: запуск одной спеки

Пример для первой P0-спеки `ongoing/P0-002-db-observability`.

Скопируйте промпт:

```text
Работай как jobsearch-orchestrator.

Возьми спеку ongoing/P0-002-db-observability.
Прочитай grill.md, spec.md, plan.md, tasks.md и .specify/memory/constitution.md.

Сделай INTAKE: перечисли цель, файлы, блокеры и открытые вопросы.
Если есть незакрытые решения — проведи grilling по ним.
Затем покажи план реализации на апрув: scope, файлы, риски, воркеры, проверки.

Код сам не пиши. После моего апрува делегируй реализацию Orca-воркерам
(--agent dsh), затем запусти независимый REVIEW, исправления, regression/Playwright
тесты, ADR-заметки со ссылками в коде и ./scripts/check.sh. После каждого этапа
печатай статус.
```

Оркестратор сам:

1. Проверит блокеры и задаст вопросы, которые нельзя выяснить из репозитория.
2. Покажет план и будет ждать `Approve plan`.
3. Запустит Orca-воркеров через:
   ```bash
   orca orchestration worker-start --environment local \
     --spec-file orchestration/tasks/<task-id>.md \
     --worktree current --agent dsh \
     --task-title "Implement <task-id>" --json
   ```
4. Запустит отдельного reviewer-воркера и test-writer/E2E-воркеров.
5. Вернёт findings P0/P1/P2, отправит исправления implementer'у.
6. Проверит ADR-заметки и ссылки `ADR:` в коде. Если заметок нет, отправит follow-up
   implementer'у.
7. Запустит `./scripts/check.sh` и покажет итог.
8. После вашего апрува создаст PR через скилл `pr-description` по шаблону
   `orchestration/PR_TEMPLATE.md` (before → after, Mermaid-архитектура, проверки) и обновит
   issue через `spec-github-issue`; merge — автоматически после зелёного merge gate, без
   отдельного подтверждения.

### Параллельный запуск нескольких спек

Пример промпта:

```text
Работай как jobsearch-orchestrator и запусти параллельно планирование спек
ongoing/P0-004-telegram-real-auth-tunnel, ongoing/P1-006-production-quality,
ongoing/P1-007-career-ops-profile-kz.

Проверь пересечения файлов и зависимости. Для каждой спеки создай отдельный
git worktree и ветку, веди свой PR. Покажи план волн и merge order.
Код не пиши — делегируй Orca-воркерам (--agent dsh).
Коммит, push и PR — только после моего отдельного подтверждения; merge — без
отдельного апрува после зелёного merge gate.
```

Правила параллельности, hotspots и merge queue: `orchestration/PARALLEL_SPECS.md`.
Оркестратор не запускает параллельно спеки, которые меняют одни и те же файлы
(`config.py`, `main.py`, `schemas.py`, `types.ts`, CI, `scripts/check.sh`, README,
`docs/adr/README.md`, миграции) или зависят друг от друга.

## 4. Как гриллить

Grilling нужен, когда идея или решение ещё размыты. Это не интервью на один вопрос за
раз, а раунды: агент показывает весь текущий «frontier» вопросов с рекомендованными
ответами.

### Вариант A — через `/grill-me`

В новом чате:

```text
/grill-me Хочу подключить реальный Gmail и отправлять письма только после апрува
```

Агент задаст раунд вопросов. Отвечайте так:

- «Принимаю все рекомендации» — если согласны со всеми;
- «Q1: да, Q2: вариант B, Q3: не знаю» — точечно;
- «Не знаю» — допустимый ответ, агент предложит прототип или отложит решение;
- «Стоп, scope слишком большой» — если вопросов слишком много.

Сессия заканчивается, когда не осталось нерешённых ветвей. Итог сохраняется в
`specs/<feature>/grill.md` или в `ongoing/<spec>/grill.md`.

### Вариант B — grilling внутри оркестратора

Промпт:

```text
Проведи grilling по спеке ongoing/P1-005-integrations-outreach.
Вопросы задавай раундами с рекомендованными ответами. Факты ищи в репозитории сам,
решения оставь мне. После каждого раунда жди моих ответов.
В конце сохрани решения в grill.md и обнови spec.md/plan.md/tasks.md.
```

Что делать с ответами:

- Ответы на `⚠️` в `grill.md` и на пункты в `TODO.md` можно просто написать в чат.
- Попросите оркестратора перенести их в `grill.md`, `spec.md`, `plan.md`, `tasks.md` и
  в `ongoing/user-actions/*.md`.
- Не вставляйте токены и пароли в чат — они идут только в `backend/.env` на машине.

## 5. Spec Kit команды

Команды лежат в `.opencode/commands/`:

| Команда | Когда использовать |
|---|---|
| `/speckit.constitution` | Изменить принципы проекта |
| `/speckit.specify` | Новая фича с нуля: создать `spec.md` |
| `/speckit.clarify` | Закрыть неоднозначности до плана |
| `/speckit.plan` | Составить технический план |
| `/speckit.tasks` | Разбить план на задачи |
| `/speckit.analyze` | Проверить согласованность артефактов |
| `/speckit.checklist` | Чек-лист качества требований |
| `/speckit.implement` | Идти по задачам и реализовывать |
| `/speckit.converge` | Сверить код со спекой и добить остатки |

Для уже готовых `ongoing/`-спек команды Spec Kit не обязательны: они уже содержат
`grill.md`, `spec.md`, `plan.md`, `tasks.md`. Для новой идеи:

```text
/speckit.specify Добавить экспорт вакансий в CSV с фильтром по статусу
/speckit.clarify
/speckit.plan Использовать существующий FastAPI и SQLite
/speckit.tasks
```

Новая фича появится в `specs/NNN-<name>/`. Для `ongoing/`-спеки можно явно сказать
оркестратору: «Работаем по `ongoing/P0-002-db-observability`, Spec Kit артефакты там
уже есть».

## 6. Этапы оркестратора и промпты

| Этап | Что делает агент | Что пишете вы |
|---|---|---|
| INTAKE | Читает спеку, проверяет блокеры | «Начни с INTAKE по спеке ...» |
| GRILL / BRAINSTORM | Показывает варианты подхода и задаёт вопросы раундами | Отвечаете по пунктам или «принимаю рекомендации» |
| SPEC | Обновляет `spec.md` | «Обнови spec.md и покажи diff» |
| PLAN | Показывает план, контракты, модули/срезы и воркеров по `architecture-guidelines` | «Approve plan» или «Revise: ...» |
| BRANCH | Создаёт/обновляет issue по `spec-github-issue`, ветку и worktree, считает пересечения файлов, base и merge order | «Покажи план волн и PR» |
| CONTRACTS | Синхронизирует `schemas.py` / `contracts/api.md` / `types.ts` до реализации | «Покажи контракты» |
| IMPLEMENT | Запускает Orca-воркеров (TDD + архитектурные границы) | Ничего; можно смотреть `worker-list` |
| REVIEW | Новый read-only воркер | «Покажи findings» |
| FIX_AND_TESTS | Фиксы + pytest/Playwright, security-audit и test-quality-review | «Исправь P1 и добавь регрессионный тест» |
| SIMPLIFY | Рефакторинг по `code-simplifier` после зелёных тестов | «Покажи, что упрощено, тесты остались зелёными» |
| ADR | Проверяет ADR-заметки и ссылки `ADR:` в коде | «Покажи ADR и ссылки» |
| DIFF_REVIEW | Финальный read-only `git diff` по `pr-diff-reviewer` | «Покажи отчёт по diff и scope» |
| VERIFY | `./scripts/check.sh`, проверка скриншотов и visual summary/отчёта в `docs/evidence/<spec-id>/` | «Покажи итог проверок, diff, скриншоты и visual summary» |
| DONE | Отчёт | «Закоммить с сообщением ...» (только после вашего «да») |
| PR | Коммит, push ветки, PR через `pr-description` с `Closes #<issue>`, before → after и Mermaid; обновление issue; merge queue; merge после зелёного гейта | «Открой PR» (merge — автоматически после зелёного merge gate) |

### Апрув плана

```text
Approve plan. Запускай воркеров.
```

### Правка плана

```text
Revise plan: не трогай frontend, сначала только backend и тесты.
```

### После ревью

```text
Исправь P0 и P1 из ревью. Отправь фиксы тому же implementer-воркеру.
Для каждого бага добавь регрессионный тест через test-writer.
Проверь ADR-заметки и ссылки ADR: в коде. Добавь недостающие.
Затем перезапусти review и ./scripts/check.sh.
```

### ADR-заметки

На каждую задачу implementer добавляет ADR для не-тривиальных решений. Если решений нет,
он пишет `ADR: no new decisions`.

```text
Проверь ADR по последней задаче.
Если решений нет, зафиксируй ADR: no new decisions.
Если ADR нет, отправь follow-up implementer'у.
Убедись, что ссылки ADR: стоят над классами, методами и другими символами.
```

Формат файла: `docs/adr/NNNN-<task-id>-<slug>.md`. Шаблон: `docs/adr/TEMPLATE.md`.
Ссылка в коде выглядит так: `# ADR: docs/adr/0001-...md` или
`// ADR: docs/adr/0001-...md`.

### Проверка и коммит

```text
Покажи git diff --stat, результаты ./scripts/check.sh и предложи commit message.
Не коммить, пока я не подтвержу.
```

### PR и merge

```text
Результат принят. Убедись, что для спеки есть GitHub issue (создай или обнови через
spec-github-issue). Открой PR для ветки <branch> в main через pr-description по шаблону
orchestration/PR_TEMPLATE.md с Closes #<issue>: реальная таблица before → after,
актуальная Mermaid-диаграмма архитектуры, скриншоты ключевых флоу из docs/evidence/<spec-id>/
или Visual evidence: none — <reason>, spec/FR/SC, contracts, checks, ADR, risks и merge
order. Текст проведи через asd-ste100 (STE-flavored). Обнови issue после создания PR,
включая визуальные доказательства. После зелёного merge gate замержи PR без отдельного
подтверждения.
```

## 7. Ручное управление Orca (если нужно)

Оркестратор делает это сам, но команды полезно знать:

```bash
orca skills get orchestration

orca orchestration worker-start \
  --environment local \
  --spec-file orchestration/tasks/<task-id>.md \
  --worktree current \
  --agent dsh \
  --task-title "Implement <task-id>" \
  --json

# параллельная спека в отдельном worktree/ветке
orca orchestration worker-start \
  --environment local \
  --spec-file orchestration/tasks/<feature>-<task>.md \
  --worktree new-child --name <feature-id> \
  --agent dsh \
  --task-title "Implement <task-id>" \
  --json

orca orchestration worker-list
orca orchestration worker-read --dispatch <dispatch_id>
orca orchestration send --to dispatch:<dispatch_id> \
  --subject "Fix review findings" --body "P1: ..."
```

После запуска воркеров оркестратор завершает ход: Orca сам разбудит его, когда воркер
ответит. Не нужно опрашивать вручную.

## 8. Приоритеты и действия пользователя

Перед запуском спеки посмотрите `ongoing/README.md`. Например, для `P1-005` нужны:

- `ongoing/user-actions/P0-gmail-mailbox.md`
- `ongoing/user-actions/P0-telegram-agent-account.md`
- `ongoing/user-actions/P0-hunter-tariff.md`

Когда действие выполнено, напишите оркестратору:

```text
Я закрыл P0-gmail-mailbox: ящик создан, OAuth настроен, значения лежат в backend/.env.
Отметь это в ongoing/user-actions/P0-gmail-mailbox.md и обнови TODO.md.
```

Секреты в чат не пишите.

## 9. Частые проблемы

- **Агент не видит скилл/агента** — откройте новую сессию OpenCode в корне проекта.
- **Оркестратор начал писать код сам** — напомните: «Ты не редактируешь код, делегируй
  implementer-воркеру».
- **Воркер завис или упал** — `orca orchestration worker-read --dispatch <id>`;
  при `failedStage` следуйте recovery из `orca skills get orchestration`.
- **Playwright упал** — смотрите `frontend/test-results/`, запустите
  `cd frontend && npm run test:e2e`.
- **Нужно откатить изменения** — `git status`, `git diff`, затем `git restore <file>`
  или попросите оркестратора откатить только его изменения.
