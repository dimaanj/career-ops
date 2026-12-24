import { defineConfig } from '@playwright/test'

function readPort(name: string, fallback: string): string {
  const value = process.env[name] || fallback
  if (!/^[1-9]\d{0,4}$/.test(value) || Number(value) > 65535) {
    throw new Error(`${name} must be a numeric TCP port (1-65535), got: ${value}`)
  }
  return value
}

function quoteShell(value: string): string {
  return `'${value.replaceAll("'", "'\\''")}'`
}

function serverCommand(quotedDb: string, port: string): string {
  return `rm -f ${quotedDb} ${quotedDb}-wal ${quotedDb}-shm ${quotedDb}-journal && uv run alembic upgrade head && uv run uvicorn app.main:app --host 127.0.0.1 --port ${port}`
}

const port = readPort('E2E_PORT', '8001')
const db = process.env.E2E_DB || './data/e2e.db'
const resetToken = process.env.E2E_RESET_TOKEN || 'e2e-reset-token'
const baseURL = `http://127.0.0.1:${port}`
const quotedDb = quoteShell(db)

// ADR: docs/adr/0018-004-strict-e2e-signed-initdata.md
const strictPort = readPort('E2E_STRICT_PORT', '8002')
const strictDb = process.env.E2E_STRICT_DB || './data/e2e-strict.db'
const strictBaseURL = `http://127.0.0.1:${strictPort}`
const quotedStrictDb = quoteShell(strictDb)

// ADR: docs/adr/0008-003-frontend-e2e-isolated-e2e-env-and-reset-fixture.md
// ADR: docs/adr/0018-004-strict-e2e-signed-initdata.md
export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 30000,
  reporter: [['line']],
  use: {
    viewport: { width: 390, height: 844 },
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    {
      name: 'dev',
      testIgnore: /strict-auth\.spec\.ts/,
      use: { baseURL },
      webServer: {
        command: serverCommand(quotedDb, port),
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
    },
    {
      name: 'strict-auth',
      testMatch: /strict-auth\.spec\.ts/,
      use: { baseURL: strictBaseURL },
      webServer: {
        command: serverCommand(quotedStrictDb, strictPort),
        cwd: '../backend',
        env: {
          DEV_MODE: 'false',
          APP_ENV: 'staging',
          BOT_TOKEN: 'e2e-bot-token',
          ALLOWED_TELEGRAM_IDS: '42',
          E2E_TEST_MODE: 'true',
          E2E_RESET_TOKEN: resetToken,
          SEED_DEMO: 'true',
          EXECUTION_MODE: 'simulated',
          INIT_DATA_TTL_SECONDS: '3600',
          DATABASE_URL: `sqlite:///${strictDb}`,
        },
        url: `${strictBaseURL}/healthz`,
        reuseExistingServer: false,
        timeout: 120000,
      },
    },
  ],
})
