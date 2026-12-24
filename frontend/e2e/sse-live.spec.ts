import { expect, test } from './fixtures'

test('dashboard updates pending approvals over live SSE without reload', async ({ page, request }) => {
  const streamReady = page.waitForResponse(
    (response) =>
      response.url().includes('/api/v1/events/stream') && response.status() === 200,
  )

  await page.goto('/')
  await streamReady
  await expect(page.getByText('Ждут апрува: 3')).toBeVisible()

  const decision = await request.post('/api/v1/approvals/1/decision', {
    data: {
      decision: 'approve',
      artifact_version: 1,
      idempotency_key: 'e2e-sse-1',
    },
  })
  expect(decision.status()).toBe(200)

  await expect(page.getByText('Ждут апрува: 2')).toBeVisible({ timeout: 5000 })
})

test('SSE reconnect sends Last-Event-ID header', async ({ page }) => {
  const lastEventIds: (string | undefined)[] = []

  await page.route('**/api/v1/events/stream', async (route) => {
    lastEventIds.push(route.request().headers()['last-event-id'])
    if (lastEventIds.length === 1) {
      await route.fulfill({
        status: 200,
        contentType: 'text/event-stream',
        body: 'id: 7\nevent: stream.connected\ndata: {"last_event_id": 7}\n\n',
      })
      return
    }
    await route.abort()
  })

  await page.goto('/')
  await expect.poll(() => lastEventIds.length, { timeout: 10000 }).toBeGreaterThanOrEqual(2)
  expect(lastEventIds[0]).toBeUndefined()
  expect(lastEventIds[1]).toBe('7')
})
