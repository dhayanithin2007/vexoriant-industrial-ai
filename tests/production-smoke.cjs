const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const failures = [];
  page.on('pageerror', error => failures.push(error.message));
  page.on('console', message => {
    if (message.type() === 'error') failures.push(message.text());
  });

  const response = await page.goto(
    process.env.SMOKE_URL || 'https://vexoriant-industrial-ai.vercel.app',
    { waitUntil: 'networkidle', timeout: 60000 }
  );
  if (!response || response.status() !== 200) throw new Error(`Industrial AI returned HTTP ${response?.status()}`);

  await page.getByLabel(/email address/i).waitFor();
  await page.getByLabel(/password/i).waitFor();
  await page.getByRole('button', { name: /forgot password/i }).click();
  await page.getByRole('heading', { name: /reset your password/i }).waitFor();
  await page.getByRole('button', { name: /back to sign in/i }).click();
  await page.getByRole('button', { name: /create an account/i }).click();
  await page.getByLabel(/full name/i).waitFor();
  await page.getByRole('button', { name: /already registered\? sign in/i }).click();
  await page.getByLabel(/email address/i).waitFor();

  const viewportFits = await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth);
  if (!viewportFits) throw new Error('Desktop sign-in layout overflows horizontally.');
  if (failures.length) throw new Error(`Browser errors: ${failures.join(' | ')}`);

  console.log(JSON.stringify({ status: 'passed', http: response.status(), viewportFits, interactions: ['sign-in form', 'password reset view', 'sign-up view', 'return to sign-in'] }, null, 2));
  await browser.close();
})().catch(error => {
  console.error(error);
  process.exit(1);
});
