import { expect } from '@playwright/test';

export class LoginPage {
  constructor(page) {
    this.page = page;
    // 优先使用 getByRole/getByLabel 等角色定位器，比 CSS/XPath 更稳定
    this.emailInput = page.getByLabel('Email');
    this.passwordInput = page.getByLabel('Password');
    this.submitButton = page.getByRole('button', { name: 'Sign in' });
  }

  async goto() {
    await this.page.goto('/login');
  }

  async login(email, password) {
    await this.emailInput.fill(email);
    await this.passwordInput.fill(password);
    await this.submitButton.click();
  }
}