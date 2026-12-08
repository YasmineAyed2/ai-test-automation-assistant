// Azure DevOps Test Case ID: 100001
// Illustrative output of the generator for a sanitized test case.

import { test, expect } from '@playwright/test';

const BASE_URL = process.env.BASE_URL ?? 'https://demo.example.com';

test.describe('Create a draft order and find it in the draft list', () => {
  test('should create a draft order and locate it by its order number', async ({ page }) => {
    await page.goto(BASE_URL);
    await expect(page).toHaveURL(`${BASE_URL}/dashboard`);

    await page.getByRole('button', { name: 'New order' }).click();
    await expect(page).toHaveURL(`${BASE_URL}/orders/new`);

    await page.getByLabel('Customer').selectOption({ label: 'ACME Corp' });
    await page.getByLabel('Product type').selectOption({ label: 'Standard' });
    await page.getByRole('button', { name: 'Save as draft' }).click();

    await expect(page.getByText('Order saved successfully')).toBeVisible();

    // Capture the generated order number and reuse it later in the same test
    const orderNumber = (await page.getByTestId('order-number').textContent())?.trim() ?? '';
    expect(orderNumber).not.toBe('');

    await page.getByRole('link', { name: 'Drafts' }).click();
    await page.getByRole('searchbox', { name: 'Search' }).fill(orderNumber);
    await page.keyboard.press('Enter');

    await expect(page.getByText(orderNumber)).toBeVisible();
  });
});
