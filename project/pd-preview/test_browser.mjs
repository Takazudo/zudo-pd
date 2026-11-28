// Browser acceptance for the two self-contained PD assembly previews.
//   node project/pd-preview/test_browser.mjs [--out DIR] [--publish] [--depth-only]
// CHROME_BIN optionally selects an existing Chromium executable; CHROME_ARGS may
// supply a JSON array of launch arguments for a constrained browser runtime. Run through the
// repository's machine/browser guards where available; this script never starts
// a server or downloads a browser. Missing Playwright/Chromium is NOT RUN, exit 4.
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import os from 'node:os';
import { execFileSync } from 'node:child_process';
import { runDepthChecks } from './depth_probe.mjs';

const require = createRequire(import.meta.url);
const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, '../..');
const publicDir = path.join(repo, 'doc/public/assets/pd-preview');
const args = process.argv.slice(2);
let outDir = path.join(os.tmpdir(), 'zudo-pd-preview-browser');
let publish = false;
let depthOnly = false;
for (let i = 0; i < args.length; i += 1) {
  if (args[i] === '--out' && args[i + 1] && !args[i + 1].startsWith('--')) outDir = path.resolve(args[++i]);
  else if (args[i] === '--publish') publish = true;
  else if (args[i] === '--depth-only') depthOnly = true;
  else throw new Error(`Unknown/incomplete argument: ${args[i]}`);
}

function loadPlaywright() {
  try { return require('playwright'); } catch { /* Try the supported primary runtime. */ }
  if (process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES) {
    try { return require(path.join(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES, 'playwright')); } catch { /* Try global install. */ }
  }
  try {
    const globalRoot = execFileSync('npm', ['root', '-g'], { encoding: 'utf8', timeout: 15000 }).trim();
    return require(path.join(globalRoot, 'playwright'));
  } catch {
    return null;
  }
}

const playwright = loadPlaywright();
if (!playwright) {
  console.error('NOT RUN: Playwright is unavailable locally, in the primary runtime, and globally.');
  process.exit(4);
}
for (const id of ['pd15', 'pd20']) {
  if (!fs.existsSync(path.join(publicDir, `${id}-3d.html`))) {
    console.error(`NOT RUN: ${id}-3d.html is missing; run pnpm previews:3d:generate first.`);
    process.exit(4);
  }
}
fs.mkdirSync(outDir, { recursive: true });

const failures = [];
const results = [];
function check(ok, message, detail = undefined) {
  const row = { ok: Boolean(ok), message, ...(detail === undefined ? {} : { detail }) };
  results.push(row);
  console.log(`${ok ? 'PASS' : 'FAIL'} ${message}${!ok && detail !== undefined ? `: ${JSON.stringify(detail)}` : ''}`);
  if (!ok) failures.push(row);
}

let browser;
try {
  const suppliedArguments = process.env.CHROME_ARGS ? JSON.parse(process.env.CHROME_ARGS) : [];
  if (!Array.isArray(suppliedArguments) || !suppliedArguments.every((value) => typeof value === 'string')) {
    throw new Error('CHROME_ARGS must be a JSON array of strings');
  }
  browser = await playwright.chromium.launch({
    ...(process.env.CHROME_BIN ? { executablePath: process.env.CHROME_BIN } : {}),
    args: [...new Set(['--enable-unsafe-swiftshader', ...suppliedArguments])],
    timeout: 30000,
  });
} catch (error) {
  console.error(`NOT RUN: Chromium could not start: ${error.message}`);
  process.exit(4);
}

const deadline = setTimeout(() => {
  check(false, 'Browser suite exceeded its ten-minute execution limit');
  void browser.close();
}, 600000);
deadline.unref();

async function settle(page) {
  await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(resolve)))));
}
const snapshot = (page) => page.evaluate(() => window.__preview.snapshot());
async function shot(page, name, publicName) {
  await settle(page);
  const output = path.join(outDir, `${name}.png`);
  await page.screenshot({ path: output, animations: 'disabled' });
  if (publish && publicName) fs.copyFileSync(output, path.join(publicDir, publicName));
  console.log(`  screenshot ${output}`);
}

async function desktopChecks(page, id, expectedParts, expectedBottom, requests, errors) {
  const url = pathToFileURL(path.join(publicDir, `${id}-3d.html`)).href;
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  await page.waitForFunction(() => window.__preview?.ready || window.__preview?.error, null, { timeout: 120000 });
  const initialization = await page.evaluate(() => ({ ready: window.__preview.ready, error: window.__preview.error }));
  check(initialization.ready, `${id}: standalone file initialized`, initialization);
  if (!initialization.ready) throw new Error(initialization.error || 'Preview failed to initialize');
  await settle(page);
  let state = await snapshot(page);
  check(state.variant === id && state.boards.length === 2, `${id}: correct product and two-board pair`);
  check(state.parts === expectedParts && state.bottomParts === expectedBottom,
    `${id}: ${expectedParts} fitted models / ${expectedBottom} underside models`, { parts: state.parts, bottom: state.bottomParts });
  check(state.visibleBodies === expectedParts && state.visibleDnp === 0, `${id}: fitted bodies visible and DNP hidden by default`);
  check(await page.locator('#stat-parts').innerText() === String(expectedParts), `${id}: displayed fitted count agrees`);
  check(await page.locator('#loading').isHidden(), `${id}: loading overlay cleared`);
  check(await page.locator(`a[data-variant="${id}"]`).getAttribute('aria-current') === 'page', `${id}: current product link identified`);
  const geometry = await page.evaluate(() => window.__preview.partBounds());
  const badGeometry = geometry.map((part) => ({
    ...part,
    error: Array.isArray(part.actual) && part.actual.length === 6 && part.actual.every(Number.isFinite)
      && Array.isArray(part.expected) && part.expected.length === 6
      ? Math.max(...part.actual.map((value, i) => Math.abs(value - part.expected[i]))) : Infinity,
  })).filter((part) => part.error >= .012);
  check(geometry.length === expectedParts && badGeometry.length === 0,
    `${id}: all ${expectedParts} actual Three.js model bounds match native receipts within 0.012 mm`,
    badGeometry.slice(0, 5));
  await shot(page, `${id}-assembled`, `${id}-assembled.png`);

  for (const view of ['front', 'back', 'side', 'overview']) {
    await page.locator(`[data-view="${view}"]`).click();
    await settle(page);
    state = await snapshot(page);
    check(state.view === view && await page.locator(`[data-view="${view}"]`).getAttribute('aria-pressed') === 'true',
      `${id}: ${view} camera button`);
  }
  const initialPositions = Object.fromEntries(state.boards.map((b) => [b.id, b.z]));
  await page.locator('[data-mode="exploded"]').click();
  state = await snapshot(page);
  check(state.mode === 'exploded' && state.separation === 42
    && state.boards[0].z === initialPositions[state.boards[0].id]
    && Math.abs(state.boards[1].z - initialPositions[state.boards[1].id] - 42) < 1e-8,
  `${id}: exploded button separates only the input board`);
  await shot(page, `${id}-exploded`, `${id}-exploded.png`);
  await page.locator('#explode').focus();
  await page.keyboard.press('End');
  state = await snapshot(page);
  check(state.separation === 65 && state.mode === 'exploded', `${id}: separation range responds to keyboard`);
  await page.keyboard.press('Home');
  state = await snapshot(page);
  check(state.separation === 0 && state.mode === 'assembled', `${id}: zero separation restores assembled mode`);
  await page.locator('[data-mode="xray"]').click();
  state = await snapshot(page);
  check(state.mode === 'xray' && await page.locator('[data-mode="xray"]').getAttribute('aria-pressed') === 'true', `${id}: X-ray button`);
  await shot(page, `${id}-xray`);
  await page.locator('[data-mode="assembled"]').click();

  const inputBoard = state.boards[1].id;
  await page.locator(`input[data-board="${inputBoard}"]`).uncheck();
  state = await snapshot(page);
  check(!state.boards.find((b) => b.id === inputBoard).visible && state.visibleBodies < expectedParts,
    `${id}: input-board checkbox hides its population`);
  await page.locator(`input[data-board="${inputBoard}"]`).check();
  await page.locator('#components-toggle').uncheck();
  state = await snapshot(page);
  check(state.bodies === false && state.visibleBodies === 0, `${id}: component toggle hides actual models`);
  await page.locator('#components-toggle').check();
  await page.locator('#copper-toggle').uncheck();
  state = await snapshot(page);
  check(!state.copper && state.boards.every((b) => b.layers.every((l) => !l.visible)), `${id}: copper toggle hides all layer meshes`);
  await page.locator('#copper-toggle').check();
  await page.locator('#dnp-toggle').check();
  state = await snapshot(page);
  check(state.dnp && state.visibleDnp === 4, `${id}: DNP toggle shows four unpopulated outlines`);
  await page.locator('#dnp-toggle').uncheck();
  await page.locator('details.layer-options > summary').click();
  const firstLayer = page.locator('input[data-layer]').first();
  const layerId = await firstLayer.getAttribute('data-layer');
  await firstLayer.uncheck();
  state = await snapshot(page);
  const [layerBoard, layerName] = layerId.split(':');
  check(!state.boards.find((b) => b.id === layerBoard).layers.find((l) => l.name === layerName).visible,
    `${id}: individual copper checkbox controls its mesh`);
  await firstLayer.check();
  if (id === 'pd20') {
    await page.locator('input[data-layer="board-b20-draft:In1.Cu"]').check();
    state = await snapshot(page);
    check(state.mode === 'xray' && state.boards[0].layers.find((l) => l.name === 'In1.Cu').visible,
      'pd20: internal copper enables X-ray and its actual layer');
    await page.locator('input[data-layer="board-b20-draft:In1.Cu"]').uncheck();
    await page.locator('[data-mode="assembled"]').click();
  }
  await page.locator('details.layer-options > summary').click();

  if (id === 'pd20') {
    // C1 also matches many C10/C11/etc. substrings; exact references must remain
    // reachable ahead of the 30-result display limit on this populated board.
    await page.locator('#part-search').fill('c1');
    const ranked = await page.locator('#search-results button').evaluateAll((nodes) => nodes.map((n) => n.dataset.part));
    check(ranked.slice(0, 2).includes('board-b20-draft:C1') && ranked.slice(0, 2).includes('board-p:C1'),
      'pd20: exact C1 references on both boards rank ahead of substring matches', ranked.slice(0, 5));
  }
  // C38 is a real duplicate reference across the two boards in both variants.
  await page.locator('#part-search').fill('c38');
  const lower = await page.locator('#search-results button').evaluateAll((nodes) => nodes.map((n) => n.dataset.part));
  await page.locator('#part-search').fill('C38');
  const upper = await page.locator('#search-results button').evaluateAll((nodes) => nodes.map((n) => n.dataset.part));
  const duplicateRefs = upper.filter((key) => key.endsWith(':C38'));
  check(JSON.stringify(lower) === JSON.stringify(upper) && duplicateRefs.length === 2 && new Set(duplicateRefs).size === 2,
    `${id}: case-insensitive search disambiguates duplicate references by board`, upper);
  await page.locator(`#search-results button[data-part="${inputBoard}:C38"]`).click();
  await settle(page);
  state = await snapshot(page);
  check(state.selected === `${inputBoard}:C38` && await page.locator('#details').isVisible()
    && await page.locator('#part-ref').innerText() === 'C38', `${id}: result opens the correct board's component card`);
  const focused = state.camera;
  await page.locator('[data-view="overview"]').click();
  await settle(page);
  const wide = (await snapshot(page)).camera;
  await page.locator('#focus-part').click();
  await settle(page);
  const refocused = (await snapshot(page)).camera;
  check(JSON.stringify(wide.target) !== JSON.stringify(refocused.target)
    && refocused.target.every((v, i) => Math.abs(v - focused.target[i]) < 1e-5), `${id}: Focus part moves to the selected component`);
  const focusState = await snapshot(page);
  const separationMaximum = Number(await page.locator('#explode').getAttribute('max'));
  check(Number.isFinite(separationMaximum) && separationMaximum >= Math.max(65, focusState.separation)
    && (focusState.separation === 0 || focusState.mode === 'exploded'),
  `${id}: focus separation remains represented by the mode and slider range`);
  const inputPoint = await page.evaluate(({ board, ref }) => window.__preview.projectPart(board, ref),
    { board: inputBoard, ref: 'C38' });
  await page.locator('#close-details').click();
  check((await snapshot(page)).selected === null && await page.locator('#details').isHidden(), `${id}: close button clears selection`);
  const inputPointValid = inputPoint && Number.isFinite(inputPoint.x) && Number.isFinite(inputPoint.y)
    && inputPoint.x > 0 && inputPoint.x < 1440 && inputPoint.y > 0 && inputPoint.y < 900;
  check(inputPointValid, `${id}: focused input component projects inside the viewport`, inputPoint);
  if (inputPointValid) {
    await page.mouse.click(inputPoint.x, inputPoint.y);
    const pickedInput = (await snapshot(page)).selected;
    check(pickedInput === `${inputBoard}:C38`,
      `${id}: focused input C38 is visibly pickable without the partner board blocking it`, { picked: pickedInput });
    if (await page.locator('#details').isVisible()) await page.locator('#close-details').click();
  }
  await page.locator('#part-search').fill('there-is-no-such-component');
  check(await page.locator('#search-results .empty-result').innerText() === 'No matching component', `${id}: empty search feedback`);
  await page.locator('#part-search').press('Escape');
  check(await page.locator('#part-search').inputValue() === '' && await page.locator('#search-results button').count() === 0,
    `${id}: Escape clears search`);

  if (await page.evaluate(() => typeof window.__preview.projectPart === 'function')) {
    const mainBoard = state.boards[0].id;
    await page.locator('#part-search').fill('L1');
    await page.locator(`#search-results button[data-part="${mainBoard}:L1"]`).click();
    await settle(page);
    await page.locator('#close-details').click();
    const point = await page.evaluate(({ board, ref }) => window.__preview.projectPart(board, ref), { board: mainBoard, ref: 'L1' });
    check(point && Number.isFinite(point.x) && Number.isFinite(point.y), `${id}: component picking projection is finite`);
    if (point) {
      await page.mouse.click(point.x, point.y);
      check((await snapshot(page)).selected === `${mainBoard}:L1`, `${id}: clicking visible geometry opens its exact component card`);
      await page.locator('#close-details').click();
    }
  } else {
    check(false, `${id}: click-picking test hook is unavailable`);
  }
  await page.locator('#part-search').fill('');
  await page.locator('[data-view="overview"]').click();
  await page.locator('#about-open').click();
  check(await page.locator('#about').evaluate((el) => el.open) && await page.locator('#source-list .source-row').count() === 2,
    `${id}: source dialog opens with both board identities`);
  await page.locator('#about-close').click();
  check(!await page.locator('#about').evaluate((el) => el.open), `${id}: source dialog closes`);
  const external = requests.filter((u) => u !== url && !u.startsWith('blob:') && !u.startsWith('data:'));
  check(external.length === 0, `${id}: standalone desktop opens with no external requests`, external.slice(0, 5));
  check(errors.length === 0, `${id}: no desktop console/page errors`, errors.slice(0, 5));
}

async function mobileChecks(page, id) {
  // A prior focused inward component may have opened the assembly; inspect the
  // normal assembled mobile view explicitly before checking focused layouts.
  await page.locator('[data-mode="assembled"]').click();
  await page.setViewportSize({ width: 375, height: 812 });
  await page.locator('[data-view="overview"]').click();
  await settle(page);
  const noOverflow = () => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth && document.body.scrollWidth <= innerWidth);
  check(await noOverflow(), `${id}: 375 px viewport has no horizontal overflow`);
  check(await page.locator('#controls-toggle').isVisible() && !await page.locator('#controls').isVisible(),
    `${id}: mobile controls start collapsed`);
  const assemblyBounds = await page.evaluate(() => window.__preview.screenBounds());
  check(Object.values(assemblyBounds).every(Number.isFinite)
    && assemblyBounds.left >= -.845 && assemblyBounds.right <= .845
    && assemblyBounds.bottom >= -.565 && assemblyBounds.top <= .565,
  `${id}: full mobile assembly fits between header, controls and footer`, assemblyBounds);
  await shot(page, `${id}-mobile`);
  await page.locator('#controls-toggle').click();
  check(await page.locator('#controls').isVisible() && await page.locator('#controls-toggle').getAttribute('aria-expanded') === 'true',
    `${id}: mobile control button expands panel`);
  await shot(page, `${id}-mobile-controls`);
  await page.locator('[data-mode="exploded"]').click();
  check((await snapshot(page)).mode === 'exploded', `${id}: mobile assembly control works`);
  await page.locator('[data-mode="assembled"]').click();
  await page.locator('#part-search').fill('L1');
  await page.locator('#search-results button').first().click();
  await settle(page);
  check(await page.locator('#details').isVisible() && !await page.locator('#controls').isVisible(),
    `${id}: mobile selection shows detail card and collapses controls`);
  const card = await page.locator('#details').boundingBox();
  check(card && card.x >= 0 && card.x + card.width <= 375 && card.y >= 0 && card.y + card.height <= 812,
    `${id}: mobile detail card fits the viewport`, card);
  const focusedBounds = await page.evaluate(() => window.__preview.screenBounds());
  check(Object.values(focusedBounds).every(Number.isFinite)
    && focusedBounds.left >= -.805 && focusedBounds.right <= .805
    && focusedBounds.bottom >= .155 && focusedBounds.top <= .645,
  `${id}: focused mobile L1 fits above the detail card`, focusedBounds);
  await shot(page, `${id}-mobile-details`);
  await page.locator('#close-details').click();
  await page.locator('#controls-toggle').click();
  await page.locator('#part-search').fill('H1');
  const mainBoard = (await snapshot(page)).boards[0].id;
  await page.locator(`#search-results button[data-part="${mainBoard}:H1"]`).click();
  await settle(page);
  const holeState = await snapshot(page);
  const holeBounds = await page.evaluate(() => window.__preview.screenBounds());
  const holeDistance = Math.hypot(...holeState.camera.position.map((value, i) => value - holeState.camera.target[i]));
  check(holeState.selected === `${mainBoard}:H1`
    && [...holeState.camera.position, ...holeState.camera.target, ...Object.values(holeBounds)].every(Number.isFinite)
    && holeDistance > 0 && holeDistance < 580,
  `${id}: model-less H1 focus keeps a finite, useful camera distance`, { bounds: holeBounds, distance: holeDistance });
  check((await page.locator('#part-note').innerText()).includes('No component body model'),
    `${id}: model-less H1 card describes the missing body honestly`);
  await shot(page, `${id}-mobile-mounting-hole`);
  await page.locator('#close-details').click();
  await page.locator('#about-open').click();
  const dialog = await page.locator('#about').boundingBox();
  check(await page.locator('#about').evaluate((el) => el.open) && dialog && dialog.x >= 0 && dialog.x + dialog.width <= 375,
    `${id}: mobile source dialog fits and opens`, dialog);
  await shot(page, `${id}-mobile-sources`);
  await page.keyboard.press('Escape');
  check(!await page.locator('#about').evaluate((el) => el.open) && await noOverflow(), `${id}: Escape closes the mobile dialog without overflow`);
}

try {
  for (const [id, count, underside] of [['pd15', 98, 0], ['pd20', 338, 22]]) {  // B20 front-only since #337: only Board P r3's 22 rear parts
    if (depthOnly) {
      await runDepthChecks({ browser, id, publicDir, outDir, check });
      continue;
    }
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1, reducedMotion: 'reduce' });
    context.setDefaultTimeout(20000);
    const page = await context.newPage();
    const requests = [], errors = [];
    page.on('request', (request) => requests.push(request.url()));
    page.on('console', (message) => { if (message.type() === 'error') errors.push(message.text()); });
    page.on('pageerror', (error) => errors.push(`pageerror: ${error.message}`));
    try {
      await desktopChecks(page, id, count, underside, requests, errors);
      await mobileChecks(page, id);
      check(errors.length === 0, `${id}: no console/page errors across desktop and mobile`, errors.slice(0, 5));
      const source = pathToFileURL(path.join(publicDir, `${id}-3d.html`)).href;
      const external = requests.filter((u) => u !== source && !u.startsWith('blob:') && !u.startsWith('data:'));
      check(external.length === 0, `${id}: no external requests across desktop and mobile`, external.slice(0, 5));
    } catch (error) {
      check(false, `${id}: browser interaction completed`, { error: error.message, console: errors.slice(0, 8) });
      await page.screenshot({ path: path.join(outDir, `${id}-failure.png`) }).catch(() => {});
    } finally {
      await context.close();
    }
    await runDepthChecks({ browser, id, publicDir, outDir, check });
  }
} finally {
  clearTimeout(deadline);
  await browser.close();
  fs.writeFileSync(path.join(outDir, 'browser-results.json'), JSON.stringify({ passed: failures.length === 0, results, failures }, null, 2) + '\n');
}
console.log(failures.length ? `FAIL ${failures.length} browser check(s)`
  : depthOnly ? 'PASS rendered-depth checks for both standalone PD previews'
    : 'PASS both standalone PD previews, desktop, mobile and rendered depth');
process.exitCode = failures.length ? 1 : 0;
