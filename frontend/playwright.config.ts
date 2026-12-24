import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 30000,
  reporter: [['line']],
  use: {
    baseURL: 'http://127.0.0.1:8001',
    viewport: { width: 390, height: 844 },
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  webServer: {
    command:
      'cd ../backend && rm -f data/e2e.db data/e2e.db-wal data/e2e.db-shm && export DEV_MODE=true DATABASE_URL=sqlite:///./data/e2e.db SEED_DEMO=true && uv run alembic upgrade head && uv run uvicorn app.main:app --host 127.0.0.1 --port 8001',
    url: 'http://127.0.0.1:8001/healthz',
    reuseExistingServer: false,
    timeout: 120000,
  },
})
