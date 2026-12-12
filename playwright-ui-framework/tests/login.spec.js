import { test, expect } from '@playwright/test';
import { LoginPage } from '../pages/LoginPage';
import loginData from '../fixtures/loginData.json';

for (const data of loginData) {
  test(`登录场景: ${data.scenario}`, async ({ page }) => {
    const loginPage = new LoginPage(page);
    await loginPage.goto();
    await loginPage.login(data.email, data.password);
    
    if (data.expected === 'Dashboard') {
      await expect(page).toHaveURL(/.*dashboard\/index/);
    } else {
      await expect(page.getByText(data.expected)).toBeVisible();
    }
  });
}