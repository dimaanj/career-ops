import { createHmac } from 'node:crypto'

// ADR: docs/adr/0018-004-strict-e2e-signed-initdata.md
export const E2E_BOT_TOKEN = 'e2e-bot-token'
export const E2E_ALLOWED_USER_ID = 42
export const E2E_FOREIGN_USER_ID = 43

const DEFAULT_FIRST_NAME = 'E2E User'
const DEFAULT_USERNAME = 'e2e_user'
const DEFAULT_QUERY_ID = 'e2e-query'

export interface BuildInitDataOptions {
  botToken?: string
  userId?: number
  authDate?: number
  firstName?: string
  username?: string
  extra?: Record<string, string>
}

// ADR: docs/adr/0018-004-strict-e2e-signed-initdata.md
export function buildInitData({
  botToken = E2E_BOT_TOKEN,
  userId = E2E_ALLOWED_USER_ID,
  authDate = Math.floor(Date.now() / 1000),
  firstName = DEFAULT_FIRST_NAME,
  username = DEFAULT_USERNAME,
  extra = {},
}: BuildInitDataOptions = {}): string {
  const data: Record<string, string> = {
    query_id: DEFAULT_QUERY_ID,
    user: JSON.stringify({ id: userId, first_name: firstName, username }),
    auth_date: String(authDate),
  }
  for (const [key, value] of Object.entries(extra)) {
    if (key !== 'hash') data[key] = value
  }

  const dataCheckString = Object.keys(data)
    .sort()
    .map((key) => `${key}=${data[key]}`)
    .join('\n')
  const secretKey = createHmac('sha256', 'WebAppData').update(botToken).digest()
  const hash = createHmac('sha256', secretKey).update(dataCheckString).digest('hex')

  return new URLSearchParams({ ...data, hash }).toString()
}
