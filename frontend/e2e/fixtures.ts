import { test as base, expect } from '@playwright/test'

const resetToken = process.env.E2E_RESET_TOKEN || 'e2e-reset-token'

type ResetFixtures = {
  resetDb: void
}

// ADR: docs/adr/0008-003-frontend-e2e-isolated-e2e-env-and-reset-fixture.md
export const test = base.extend<ResetFixtures>({
  resetDb: [
    async ({ request }, use) => {
      const response = await request.post('/api/v1/test/reset', {
        headers: { 'X-E2E-Token': resetToken },
      })
      const body = await response.text()
      expect(response.status(), `POST /api/v1/test/reset failed: ${body}`).toBe(200)
      expect(JSON.parse(body)).toEqual({ status: 'reset' })
      await use()
    },
    { auto: true },
  ],
})

export { expect }
