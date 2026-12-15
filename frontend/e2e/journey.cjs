const { chromium } = require('playwright-core');
const assert = require('node:assert/strict');
const { randomUUID } = require('node:crypto');

async function main() {
  const browser = await chromium.launch({channel:'chrome'});
  try {
    const page = await browser.newPage({ baseURL: 'http://localhost:4173' });
    const errors = [];
    page.on('pageerror', e => { errors.push(e.message); console.error(e.message); });
    page.on('response', r => {
      if (r.status() >= 400) {
        errors.push([r.status(), new URL(r.url()).pathname]);
        console.error('::error::HTTP ' + r.status() + ' ' + new URL(r.url()).pathname);
      }
    });
    const fill = (placeholder, value) => page.getByPlaceholder(placeholder).fill(value);
    const click = name => page.getByRole('button', {name, exact:true}).click();
    const email = randomUUID() + '@example.com';
    const password = randomUUID() + 'Aa1!';
    await page.goto('/register');
    await fill('Aarav Sharma', 'Browser Test');
    await fill('aarav@example.com', email);
    await fill('At least 8 characters', password);
    await click('Register');
    await page.waitForURL('**/login');
    await fill('name@finwise.ai', email);
    await page.locator('input[type=password]').fill(password);
    await click('Sign In');
    await page.waitForURL('**/dashboard');
    await page.waitForLoadState('networkidle');
    await page.goto('/transactions');
    await click('Add Transaction');
    await fill('e.g. 1500', '125.50');
    await fill('e.g. Swiggy, DMart, Infosys', 'Browser Merchant');
    await click('Save Transaction');
    await page.getByText('Browser Merchant').first().waitFor();
    await click('Edit');
    await fill('e.g. Swiggy, DMart, Infosys', 'Updated Merchant');
    await click('Save Changes');
    await page.getByText('Updated Merchant').first().waitFor();
    for (const route of ['transactions','dashboard','analytics','insights','chat','budgets',
                         'goals','categories','reports','notifications','settings','profile']) {
      console.log('Checking', route);
      await page.goto('/' + route, { waitUntil:'networkidle' });
      assert.equal(new URL(page.url()).pathname, '/' + route);
      const content = await page.locator('main').innerText({timeout:5000});
      assert.ok(content.trim().length > 10);
      if (route === 'reports') {
        for (const [button, prefix] of [['CSV','Date,'], ['Excel (.xlsx)','PK'], ['PDF Statement','%PDF']]) {
          const [download] = await Promise.all([page.waitForEvent('download'), click(button)]);
          const bytes = require('node:fs').readFileSync(await download.path());
          assert.ok(bytes.toString('utf8', 0, 12).replace(/^\uFEFF/, '').startsWith(prefix), button);
          if (button === 'CSV') assert.ok(bytes.includes('Updated Merchant'));
        }
      }
      if (route === 'transactions') assert.match(content, /Updated Merchant/);
    }
    await page.setViewportSize({ width:390, height:844 });
    await click('Open navigation');
    await page.getByRole('dialog').getByRole('link', {name:'Dashboard'}).click();
    await page.waitForURL('**/dashboard');
    const search = page.getByRole('searchbox');
    await search.fill('Updated Merchant');
    await search.press('Enter');
    await page.waitForURL('**/transactions');
    await page.getByText('Updated Merchant').first().waitFor();
    await page.getByTitle('Logout').click();
    await page.waitForURL('**/login');
    assert.deepEqual(errors, []);
  } finally { await browser.close(); }
}
main().catch(e => { console.error('::error::' + String(e).split('\n').slice(0,6).join(' ')); process.exitCode = 1; });
