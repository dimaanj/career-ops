import { expect, test } from '@playwright/test'

test.describe.configure({ mode: 'serial' })

test('dashboard shows summary and navigation', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Обзор' })).toBeVisible()
  await expect(page.getByText('Ждут апрува: 3')).toBeVisible()
  await expect(page.getByRole('button', { name: /Вакансии/ })).toBeVisible()
  await expect(page.getByRole('button', { name: /Апрувы/ })).toBeVisible()
  await expect(page.getByRole('button', { name: /Агент/ })).toBeVisible()
  const telegramLimitAlert = page.getByText('Канал telegram достиг дневного лимита')
  await expect(telegramLimitAlert).toBeVisible()
  await expect(telegramLimitAlert).toHaveCount(1)
})

test('vacancies search, filters and detail', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: /Вакансии/ }).click()
  await expect(page.getByRole('heading', { name: 'Вакансии' })).toBeVisible()

  await page.getByPlaceholder('Поиск по должности или компании').fill('Kolesa')
  await expect(page.getByRole('button', { name: /Kolesa Group/ })).toBeVisible()
  await expect(page.getByRole('button', { name: /Halyk Bank/ })).toHaveCount(0)

  await page.getByRole('button', { name: /Kolesa Group/ }).click()
  await expect(page.getByRole('heading', { name: 'Senior Fullstack Engineer (Java/React)' })).toBeVisible()
  await expect(page.getByText('anna.smagulova@kolesa.group')).toBeVisible()
  await expect(page.getByText('Журнал событий')).toBeVisible()
  await expect(page.getByText('Сопроводительное письмо')).toBeVisible()
})

test('approval edit, save and approve flow', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: /Апрувы/ }).click()
  await expect(page.getByRole('heading', { name: 'Апрувы' })).toBeVisible()
  await expect(page.getByText('3 ждут')).toBeVisible()

  await page.getByRole('button', { name: /Kolesa Group/ }).click()
  await expect(page.getByRole('button', { name: 'Approve' })).toBeVisible()

  const textarea = page.locator('textarea')
  const original = await textarea.inputValue()
  await textarea.fill(`${original}\n\nP.S. Готов к интервью на этой неделе.`)
  await page.getByRole('button', { name: 'Сохранить правку' }).click()
  await expect(page.getByText('Сохранено, версия 2')).toBeVisible()
  await expect(page.getByText('Версия: 2')).toBeVisible()

  await page.getByRole('button', { name: 'Approve' }).click()
  await expect(page.getByText('Одобрено. Действие записано в симулированном режиме.')).toBeVisible()
  await expect(page.getByText('Одобрена').first()).toBeVisible()
  await expect(page.getByRole('button', { name: 'Approve' })).toHaveCount(0)

  await page.getByRole('button', { name: /К очереди/ }).click()
  await expect(page.getByRole('button', { name: /Freedom Holding/ })).toBeVisible()
  await expect(page.getByRole('button', { name: /Kolesa Group/ })).toHaveCount(0)
  await expect(page.getByText('2 ждут')).toBeVisible()
})

test('agent tab shows channels, sources and runs', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: /Агент/ }).click()
  await expect(page.getByRole('heading', { name: 'Агент' })).toBeVisible()
  await expect(page.getByText('Лимиты каналов')).toBeVisible()
  await expect(page.getByText('hh.kz').first()).toBeVisible()
  await expect(page.getByText('Последние запуски')).toBeVisible()
  await expect(page.getByText('Обнаружено 19, прошли матчинг 7, черновиков 3')).toBeVisible()
})
