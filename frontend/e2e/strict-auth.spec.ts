import type { Page } from '@playwright/test'
import { expect, test } from './fixtures'
import {
  E2E_ALLOWED_USER_ID,
  E2E_BOT_TOKEN,
  E2E_FOREIGN_USER_ID,
  buildInitData,
} from './initData'

async function preparePage(page: Page, initData: string): Promise<void> {
  await page.route('**/telegram-web-app.js', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/javascript',
      body: '',
    }),
  )
  await page.addInitScript((value: string) => {
    window.Telegram = {
      WebApp: {
        initData: value,
        ready() {},
        expand() {},
        onEvent() {},
      },
    }
  }, initData)
}

async function openAppAndCaptureSummaryStatus(page: Page): Promise<number> {
  const summaryResponse = page.waitForResponse((response) => {
    const pathname = new URL(response.url()).pathname
    return pathname === '/api/v1/summary' && response.request().method() === 'GET'
  })
  await page.goto('/')
  const response = await summaryResponse
  return response.status()
}

async function expectAuthErrorBanner(page: Page): Promise<void> {
  await expect(page.getByRole('button', { name: 'Повторить' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Обзор' })).toHaveCount(0)
  await expect(page.getByText('Ждут апрува: 3')).toHaveCount(0)
}

test('strict mode with valid signed initData shows dashboard', async ({ page }) => {
  await preparePage(
    page,
    buildInitData({ botToken: E2E_BOT_TOKEN, userId: E2E_ALLOWED_USER_ID }),
  )

  const status = await openAppAndCaptureSummaryStatus(page)

  expect(status).toBe(200)
  await expect(page.getByRole('heading', { name: 'Обзор' })).toBeVisible()
  await expect(page.getByText('Ждут апрува: 3')).toBeVisible()
})

test('strict mode without initData shows auth error banner', async ({ page }) => {
  await preparePage(page, '')

  const status = await openAppAndCaptureSummaryStatus(page)

  expect(status).toBe(401)
  await expectAuthErrorBanner(page)
})

test('strict mode with tampered signature shows auth error banner', async ({ page }) => {
  await preparePage(
    page,
    buildInitData({ botToken: 'e2e-wrong-bot-token', userId: E2E_ALLOWED_USER_ID }),
  )

  const status = await openAppAndCaptureSummaryStatus(page)

  expect(status).toBe(401)
  await expectAuthErrorBanner(page)
})

test('strict mode with valid signature for foreign user id is forbidden', async ({ page }) => {
  await preparePage(
    page,
    buildInitData({ botToken: E2E_BOT_TOKEN, userId: E2E_FOREIGN_USER_ID }),
  )

  const status = await openAppAndCaptureSummaryStatus(page)

  expect(status).toBe(403)
  await expectAuthErrorBanner(page)
})

test('strict mode sends security headers allowing Telegram script', async ({ page }) => {
  await preparePage(
    page,
    buildInitData({ botToken: E2E_BOT_TOKEN, userId: E2E_ALLOWED_USER_ID }),
  )

  const response = await page.goto('/')
  expect(response, 'GET / response is missing').not.toBeNull()
  if (!response) throw new Error('GET / response is missing')

  const headers = response.headers()
  const csp = headers['content-security-policy']
  expect(csp, 'Content-Security-Policy header is missing').toBeTruthy()
  expect(csp).toContain("script-src 'self' https://telegram.org")
  expect(csp).not.toContain('unsafe-eval')
  expect(headers['x-content-type-options']).toBe('nosniff')
  expect(headers['referrer-policy']).toBe('no-referrer')
  expect(headers['x-frame-options']).not.toBe('DENY')
  expect(await page.content()).toContain('telegram-web-app.js')
})
