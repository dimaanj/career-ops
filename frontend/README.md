# Frontend — Telegram Mini App

React 19 + TypeScript + Vite. Мобильный интерфейс с четырьмя вкладками:
«Обзор», «Вакансии», «Апрувы», «Агент».

## Запуск

```bash
npm install
npm run dev
```

Открыть `http://127.0.0.1:5173`. Запросы `/api` проксируются на `http://127.0.0.1:8000`.

## Проверки

```bash
npm run typecheck
npm run build
```

## Telegram

В `index.html` подключён `telegram-web-app.js`. При открытии внутри Telegram:
- `initData` передаётся в заголовке `X-Telegram-Init-Data`;
- тема и цвета берутся из `themeParams`;
- вызываются `ready()` и `expand()`.

Вне Telegram (в браузере) приложение работает с backend в `DEV_MODE=true` от dev-пользователя.

## Компоненты

- `Dashboard` — счётчики, очередь апрувов, алерты, последний запуск.
- `VacancyList` / `VacancyDetail` — поиск, фильтры, контакты, артефакты, журнал.
- `ApprovalList` / `ApprovalDetail` — очередь, правка текста, Approve/Regenerate/Skip.
- `AgentStatus` — лимиты каналов, источники, запуски.
- `useEventStream` — SSE с переподключением и polling fallback раз в 10 секунд.
