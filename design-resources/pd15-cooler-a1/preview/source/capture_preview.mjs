// Isolated rendering of the offline A1 preview; not the repository browser gate.
import { chromium } from '/opt/codex/cua_node/lib/node_modules/playwright-core/index.mjs';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { dirname, resolve } from 'node:path';
import assert from 'node:assert/strict';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const images = resolve(root, 'images');
await mkdir(images, { recursive: true });
const browser = await chromium.launch({
  executablePath: process.env.PD15_CHROMIUM_BIN || '/tmp/chromium',
  headless: true,
  args: ['--no-sandbox', '--disable-dev-shm-usage', '--enable-unsafe-swiftshader', '--use-gl=angle', '--use-angle=swiftshader'],
});
const errors = [];
const requests = [];
const checks = [];
try {
  const page = await browser.newPage({ viewport: { width: 1500, height: 1050 }, deviceScaleFactor: 1.5 });
  page.on('pageerror', error => errors.push(String(error)));
  page.on('request', request => requests.push(request.url()));
  await page.goto(pathToFileURL(resolve(root, 'PD15-Cooler-A1-3D-Preview.html')).href);
  await page.waitForFunction(() => window.pd15Preview?.ready === true && document.querySelector('canvas'), null, { timeout: 120000 });
  await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
  const api = await page.evaluate(() => Object.keys(window.pd15Preview));
  checks.push({ check: 'Viewer API and canvas available', status: 'PASS', api });
  const canvasCount = await page.locator('canvas').count();
  assert.equal(canvasCount, 1);
  for (const preset of ['assembled', 'exploded', 'rear', 'front']) {
    await page.evaluate(value => window.pd15Preview.setView(value), preset);
    await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
    const stage = page.locator('.stage');
    const target = await stage.count() ? stage : page.locator('#viewport');
    await target.screenshot({ path: resolve(images, `${preset}.png`) });
    checks.push({ check: `Rendered ${preset} preset`, status: 'PASS' });
  }
  await page.evaluate(() => { window.pd15Preview.setView('exploded'); window.pd15Preview.setLabels(true); });
  await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
  await page.locator('.stage').screenshot({ path: resolve(images, 'exploded-labeled.png') });
  await page.evaluate(() => window.pd15Preview.setLabels(false));
  await page.evaluate(() => { window.pd15Preview.setView('assembled'); window.pd15Preview.setPlate('transparent'); });
  await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
  await (await page.locator('.stage').count() ? page.locator('.stage') : page.locator('#viewport')).screenshot({ path: resolve(images, 'transparent-plate.png') });
  checks.push({ check: 'Transparent plate view rendered', status: 'PASS' });
  await page.evaluate(() => { window.pd15Preview.setView('assembled'); window.pd15Preview.setPlate('opaque'); });
  await page.screenshot({ path: resolve(images, 'viewer-desktop.png'), fullPage: true });
  await page.setViewportSize({ width: 390, height: 850 });
  await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'Mobile horizontal overflow');
  await page.screenshot({ path: resolve(images, 'viewer-mobile.png'), fullPage: true });
  checks.push({ check: '390 px layout has no horizontal overflow', status: 'PASS' });
  assert.deepEqual(errors, []);
  const remoteRequests = requests.filter(url => /^https?:/.test(url));
  assert.deepEqual(remoteRequests, []);
  checks.push({ check: 'No page errors or network requests', status: 'PASS' });
  const report = {
    revision: 'PD15-Cooler-A1-3D-Preview',
    recorded_at: new Date().toISOString(),
    scope: 'Isolated offline visual preview only; not native KiCad verification or the repository browser acceptance gate.',
    browser: await browser.version(),
    renderer: 'Headless Chromium / SwiftShader',
    checks, errors, remote_requests: remoteRequests,
  };
  await writeFile(resolve(root, 'evidence/browser-render-review.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));
} finally {
  await browser.close();
}
