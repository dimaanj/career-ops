import { defineConfig } from '@playwright/test'

const port = process.env.E2E_PORT || '8001'
if (!/^[1-9]\d{0,4}$/.test(port) || Number(port) > 65535) {
  throw new Error(`E2E_PORT must be a numeric TCP port (1-65535), got: ${port}`)
}
const db = process.env.E2E_DB || './data/e2e.db'
const resetToken = process.env.E2E_RESET_TOKEN || 'e2e-reset-token'
const baseURL = `http://127.0.0.1:${port}`
const quotedDb = `'${db.replaceAll("'", "'\\''")}'`

// ADR: docs/adr/0008-003-frontend-e2e-isolated-e2e-env-and-reset-fixture.md
export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 30000,
  reporter: [['line']],
  use: {
    baseURL,
    viewport: { width: 390, height: 844 },
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  webServer: {
    command: `rm -f ${quotedDb} ${quotedDb}-wal ${quotedDb}-shm ${quotedDb}-journal && uv run alembic upgrade head && uv run uvicorn app.main:app --host 127.0.0.1 --port ${port}`,
    cwd: '../backend',
    env: {
      DEV_MODE: 'true',
      APP_ENV: 'development',
      E2E_TEST_MODE: 'true',
      E2E_RESET_TOKEN: resetToken,
      SEED_DEMO: 'true',
      DATABASE_URL: `sqlite:///${db}`,
    },
    url: `${baseURL}/healthz`,
    reuseExistingServer: false,
    timeout: 120000,
  },
})
