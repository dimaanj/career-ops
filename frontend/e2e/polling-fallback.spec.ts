import { expect, test } from './fixtures'

test('dashboard falls back to polling when SSE is blocked', async ({ page, request }) => {
  let abortedStreams = 0
  await page.route('**/api/v1/events/stream', (route) => {
    abortedStreams += 1
    return route.abort()
  })

  await page.goto('/')
  await expect(page.getByText('Ждут апрува: 3')).toBeVisible()
  await expect.poll(() => abortedStreams, { timeout: 5000 }).toBeGreaterThan(0)

  const decision = await request.post('/api/v1/approvals/1/decision', {
    data: {
      decision: 'approve',
      artifact_version: 1,
      idempotency_key: 'e2e-polling-1',
    },
  })
  expect(decision.status()).toBe(200)

  await expect(page.getByText('Ждут апрува: 2')).toBeVisible({ timeout: 15000 })
})
