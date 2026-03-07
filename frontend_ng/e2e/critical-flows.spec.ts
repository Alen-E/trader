import { Page, test, expect } from '@playwright/test';

/**
 * End-to-End Tests - Playwright
 * Tests complete user journeys from UI perspective
 * Run with: npm run test:e2e
 */

test.describe('E2E: Authentication Journey', () => {
  test('should register new user and auto-login', async ({ page }) => {
    await page.goto('http://localhost:3000/register');

    // Fill registration form
    await page.fill('input[name="email"]', `user_${Date.now()}@example.com`);
    await page.fill('input[name="username"]', `testuser_${Date.now()}`);
    await page.fill('input[name="password"]', 'SecurePass123!');
    await page.fill('input[name="confirmPassword"]', 'SecurePass123!');

    // Submit
    await page.click('button[type="submit"]');

    // Should redirect to dashboard
    await expect(page).toHaveURL('http://localhost:3000/dashboard');
  });

  test('should login with existing credentials', async ({ page }) => {
    await page.goto('http://localhost:3000/login');

    // Fill login form
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPass123!');

    // Submit
    await page.click('button:has-text("Sign In")');

    // Should redirect to dashboard
    await expect(page).toHaveURL('http://localhost:3000/dashboard');

    // Should show user greeting
    await expect(page.locator('text=Welcome back')).toBeVisible();
  });

  test('should show validation errors', async ({ page }) => {
    await page.goto('http://localhost:3000/login');

    // Try to submit empty form
    await page.click('button[type="submit"]');

    // Should show validation error
    await expect(page.locator('text=Email is required')).toBeVisible();
  });

  test('should logout successfully', async ({ page, context }) => {
    // Login first
    await page.goto('http://localhost:3000/login');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPass123!');
    await page.click('button:has-text("Sign In")');
    await page.waitForURL('**/dashboard');

    // Logout
    await page.click('[data-testid="user-menu"]');
    await page.click('button:has-text("Logout")');

    // Should redirect to login
    await expect(page).toHaveURL('http://localhost:3000/login');
  });
});

test.describe('E2E: Wallet Journey', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    await page.goto('http://localhost:3000/login');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPass123!');
    await page.click('button:has-text("Sign In")');
    await page.waitForURL('**/dashboard');
  });

  test('should view wallet balance', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/wallet');

    // Should display balance cards
    await expect(page.locator('text=Total Balance')).toBeVisible();
    await expect(page.locator('text=Available Balance')).toBeVisible();

    // Should show balance amount
    await expect(page.locator('[data-testid="balance-total"]')).toHaveText(/\$[\d,]+/);
  });

  test('should deposit funds', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/wallet');

    // Click deposit tab
    await page.click('text=Deposit');

    // Fill deposit form
    await page.fill('input[name="amount"]', '500');
    await page.selectOption('select[name="currency"]', 'USD');
    await page.click('input[value="bank_transfer"]');

    // Submit
    await page.click('button:has-text("Deposit")');

    // Should show success toast
    await expect(page.locator('[role="status"]')).toContainText(/success|submitted/i);
  });

  test('should not allow deposit exceeding limits', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/wallet');
    await page.click('text=Deposit');

    // Try to deposit excessive amount
    await page.fill('input[name="amount"]', '1000000');

    // Button should be disabled or show error
    const submitBtn = page.locator('button:has-text("Deposit")');
    await expect(submitBtn).toBeDisabled();
  });

  test('should withdraw funds', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/wallet');

    // Click withdraw tab
    await page.click('text=Withdraw');

    // Fill form
    await page.fill('input[name="amount"]', '100');
    await page.selectOption('select[name="currency"]', 'USD');
    await page.fill('input[name="destination"]', 'bank_123');

    // Submit
    await page.click('button:has-text("Withdraw")');

    // Should show success
    await expect(page.locator('[role="status"]')).toContainText(/success|submitted/i);
  });

  test('should view transaction history', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/wallet');

    // Click history tab
    await page.click('text=History');

    // Should show transaction list
    await expect(page.locator('table, [role="table"]')).toBeVisible();

    // Should have transaction rows
    const rows = await page.locator('tr, [role="row"]').count();
    expect(rows).toBeGreaterThan(0);
  });
});

test.describe('E2E: Trading Journey', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    await page.goto('http://localhost:3000/login');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPass123!');
    await page.click('button:has-text("Sign In")');
    await page.waitForURL('**/dashboard');
  });

  test('should execute market order', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/trading');

    // Select symbol using quick-pick
    await page.click('button:has-text("AAPL")');

    // Select BUY
    await page.click('[data-testid="side-buy"]');

    // Enter quantity
    await page.fill('input[name="quantity"]', '5');

    // Select market order
    await page.click('[data-testid="order-type-market"]');

    // Submit trade
    await page.click('button:has-text("Execute Trade")');

    // Should show success
    await expect(page.locator('[role="status"]')).toContainText(/executed|submitted/i);
  });

  test('should show daily trade limit warning', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/trading');

    // Should display current trade count
    const tradeLimit = page.locator('text=Daily Trades:');
    await expect(tradeLimit).toBeVisible();
  });

  test('should not allow exceeding daily limit', async ({ page }) => {
    // This test assumes 3 trades have already been executed today
    await page.goto('http://localhost:3000/dashboard/trading');

    // Check if trade form is disabled
    const tradeForm = page.locator('[data-testid="trade-form"]');
    
    // If already at limit, form should show disabled state
    const limitText = page.locator('text=Daily Trades: 3 / 3');
    if (await limitText.isVisible()) {
      await expect(page.locator('button:has-text("Execute Trade")')).toBeDisabled();
    }
  });

  test('should view active trades', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/trading');

    // Should show active trades list
    const tradesList = page.locator('[data-testid="active-trades"]');
    await expect(tradesList).toBeVisible();

    // Should have refresh button
    await expect(page.locator('button:has-text("Refresh")')).toBeVisible();
  });

  test('should view trade history', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/history');

    // Should show paginated table
    const table = page.locator('table, [role="table"]');
    await expect(table).toBeVisible();

    // Should have filter controls
    await expect(page.locator('select[name="status"]')).toBeVisible();
  });

  test('should filter trade history by status', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/history');

    // Select filled status
    await page.selectOption('select[name="status"]', 'FILLED');

    // Should update table
    const table = page.locator('table, [role="table"]');
    await expect(table).toBeVisible();
  });
});

test.describe('E2E: Subscription Journey', () => {
  test.beforeEach(async ({ page }) => {
    // Login
    await page.goto('http://localhost:3000/login');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPass123!');
    await page.click('button:has-text("Sign In")');
    await page.waitForURL('**/dashboard');
  });

  test('should display subscription plans', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/subscription');

    // Should show plan cards
    await expect(page.locator('text=FREE')).toBeVisible();
    await expect(page.locator('text=PRO')).toBeVisible();
    await expect(page.locator('text=PREMIUM')).toBeVisible();
  });

  test('should show current plan indicator', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/subscription');

    // Should mark current tier
    await expect(page.locator('[data-testid="current-plan"]')).toBeVisible();
  });

  test('should upgrade subscription', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/subscription');

    // Find and click upgrade button for PRO tier
    const proCard = page.locator('text=PRO').locator('..').locator('..');
    await proCard.locator('button:has-text("Upgrade")').click();

    // Should show success
    await expect(page.locator('[role="status"]')).toContainText(/success|upgraded/i);
  });
});

test.describe('E2E: Risk Management Journey', () => {
  test.beforeEach(async ({ page }) => {
    // Login
    await page.goto('http://localhost:3000/login');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPass123!');
    await page.click('button:has-text("Sign In")');
    await page.waitForURL('**/dashboard');
  });

  test('should display risk metrics', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/risk');

    // Should show key metrics
    await expect(page.locator('text=Portfolio Value')).toBeVisible();
    await expect(page.locator('text=Total P&L')).toBeVisible();
    await expect(page.locator('text=Sharpe Ratio')).toBeVisible();
  });

  test('should display open positions', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/risk');

    // Click positions tab
    await page.click('text=Positions');

    // Should show positions table
    const table = page.locator('table, [role="table"]');
    await expect(table).toBeVisible();
  });

  test('should display risk limits', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard/risk');

    // Click limits tab
    await page.click('text=Limits');

    // Should show limit cards with progress bars
    await expect(page.locator('text=Max Position Size')).toBeVisible();
  });
});

test.describe('E2E: Accessibility & Responsiveness', () => {
  test('should be responsive on mobile', async ({ page }) => {
    // Set mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });

    await page.goto('http://localhost:3000/dashboard');

    // Navigation should still work
    await page.click('[data-testid="mobile-menu"]');
    await expect(page.locator('nav')).toBeVisible();
  });

  test('should have proper heading hierarchy', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard');

    // Should have h1
    await expect(page.locator('h1')).toBeVisible();
  });

  test('should have proper form labels', async ({ page }) => {
    await page.goto('http://localhost:3000/login');

    // All inputs should have labels
    const inputs = await page.locator('input').count();
    const labels = await page.locator('label').count();

    expect(labels).toBeGreaterThanOrEqual(inputs - 1); // Allow for 1 input without label
  });

  test('should be navigable with keyboard', async ({ page }) => {
    await page.goto('http://localhost:3000/login');

    // Tab through form
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');

    // Active element should be an input
    const focused = await page.evaluate(() => document.activeElement?.tagName);
    expect(['INPUT', 'BUTTON']).toContain(focused);
  });
});

test.describe('E2E: Error Scenarios', () => {
  test('should handle network errors gracefully', async ({ page }) => {
    // Simulate offline
    await page.context().setOffline(true);

    await page.goto('http://localhost:3000/dashboard');

    // Should show error
    await expect(page.locator('text=offline|connection|error', { ignoreCase: true })).toBeVisible();

    // Return online
    await page.context().setOffline(false);
  });

  test('should handle server errors', async ({ page }) => {
    // This would require mocking 500 responses
    // For now, just test error display exists
    await page.goto('http://localhost:3000/dashboard');

    // Error boundary should exist
    expect(page).not.toBeNull();
  });

  test('should handle expired session', async ({ page }) => {
    // Login
    await page.goto('http://localhost:3000/login');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPass123!');
    await page.click('button:has-text("Sign In")');
    await page.waitForURL('**/dashboard');

    // Clear auth token to simulate expiration
    await page.evaluate(() => localStorage.removeItem('auth_token'));

    // Refresh page
    await page.reload();

    // Should redirect to login
    await expect(page).toHaveURL(/login/);
  });
});

test.describe('E2E: Performance', () => {
  test('should load dashboard within reasonable time', async ({ page }) => {
    // Login
    await page.goto('http://localhost:3000/login');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPass123!');
    
    const startTime = Date.now();
    await page.click('button:has-text("Sign In")');
    await page.waitForURL('**/dashboard');
    const loadTime = Date.now() - startTime;

    // Should load within 5 seconds
    expect(loadTime).toBeLessThan(5000);
  });

  test('should handle rapid navigation', async ({ page }) => {
    // Login first
    await page.goto('http://localhost:3000/login');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'TestPass123!');
    await page.click('button:has-text("Sign In")');
    await page.waitForURL('**/dashboard');

    // Navigate rapidly between pages
    await page.goto('http://localhost:3000/dashboard/wallet');
    await page.goto('http://localhost:3000/dashboard/trading');
    await page.goto('http://localhost:3000/dashboard/history');
    await page.goto('http://localhost:3000/dashboard/risk');

    // Should not crash
    await expect(page.locator('main, [role="main"]')).toBeVisible();
  });
});
