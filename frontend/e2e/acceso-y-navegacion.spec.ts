import { expect, test } from '@playwright/test'

const correo = process.env.E2E_ADMIN_EMAIL ?? 'gabriel@pizarrogarage.mx'
const password = process.env.E2E_ADMIN_PASSWORD

test('login y navegación de solo lectura por panel y órdenes', async ({ page }) => {
  test.skip(!password, 'Define E2E_ADMIN_PASSWORD para la cuenta DEMO')

  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill(correo)
  await page.getByRole('textbox', { name: 'Contraseña', exact: true }).fill(password!)
  await page.getByLabel('Mantener sesión iniciada en este equipo').check()
  await page.getByRole('button', { name: 'Entrar', exact: true }).click()

  await expect(page).toHaveURL(/\/dashboard$/)
  await expect(page.getByText('Órdenes por etapa').first()).toBeVisible()

  await page.goto('/ordenes')
  await expect(page.getByText('Órdenes de servicio').first()).toBeVisible()
  await expect(page.getByText('Órdenes registradas').first()).toBeVisible()
})
