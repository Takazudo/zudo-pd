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
import { runDepthChecks, installDepthProbe } from './depth_probe.mjs';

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
  check(false, 'Browser suite exceeded its twenty-minute execution limit');
  void browser.close();
}, 1200000);
deadline.unref();

async function settle(page) {
  await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(resolve)))));
}
const snapshot = (page) => page.evaluate(() => window.__preview.snapshot());
const cooler = JSON.parse(fs.readFileSync(path.join(repo, 'boards/board-b/cooling/mechanical.json'), 'utf8'));
const cooler20 = JSON.parse(fs.readFileSync(path.join(repo, 'boards/board-b20-draft/cooling/mechanical.json'), 'utf8'));
const legSpec = JSON.parse(fs.readFileSync(path.join(repo, '3dp-files/adhesive-leg/spec.json'), 'utf8'));
const near = (a, b, tolerance = 1e-4) => Math.abs(a - b) <= tolerance;
const colourDistance = (a, b) => Math.max(...[0, 1, 2].map((i) => Math.abs(a[i] - b[i])));

async function readPixel(page, x, y) {
  // Mean of a 5 x 5 CSS-pixel block from the preserved WebGL drawing buffer.
  await settle(page);
  return page.evaluate(({ x, y }) => {
    const canvas = document.querySelector('#viewport canvas');
    const gl = canvas.getContext('webgl2');
    const scale = gl.drawingBufferWidth / canvas.clientWidth;
    const px = Math.round(x * scale), py = Math.round(gl.drawingBufferHeight - y * scale);
    const pixels = new Uint8Array(5 * 5 * 4);
    gl.readPixels(px - 2, py - 2, 5, 5, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    const sum = [0, 0, 0];
    for (let i = 0; i < pixels.length; i += 4) for (let c = 0; c < 3; c += 1) sum[c] += pixels[i + c];
    return sum.map((value) => value / 25);
  }, { x, y });
}

async function partPrograms(page, board, ref) {
  // Test-only renderer access (installDepthProbe): inspect the program each part material actually uses.
  return page.evaluate(({ board, ref }) => {
    const { renderer, scene } = window.__depthProbe;
    const gl = renderer.getContext();
    const rows = [];
    scene.traverse((object) => {
      const part = object.userData.part;
      if (!object.isMesh || !part || part.board.data.id !== board || part.data.ref !== ref) return;
      for (const material of [].concat(object.material)) {
        const program = renderer.properties.get(material).currentProgram;
        const source = program ? (gl.getAttachedShaders(program.program) || []).map((shader) => gl.getShaderSource(shader) || '').join('\n') : '';
        rows.push({ transparent: material.transparent, opacity: material.opacity, depthWrite: material.depthWrite, base: material.userData.base,
          compiled: Boolean(program), sourceLength: source.length, opaqueDefine: /#define OPAQUE\b/.test(source) });
      }
    });
    return rows;
  }, { board, ref });
}

async function stableCamera(page) {
  let previous = null;
  for (let attempt = 0; attempt < 40; attempt += 1) {
    await settle(page);
    const camera = (await snapshot(page)).camera;
    if (previous && JSON.stringify(previous) === JSON.stringify(camera)) return camera;
    previous = camera;
  }
  return previous;
}

async function xrayRegressionChecks(page, id) {
  const state = await snapshot(page);
  const [mainBoard, inputBoard] = state.boards.map((board) => board.id);
  await page.locator('[data-mode="assembled"]').click();
  await page.locator(`input[data-board="${inputBoard}"]`).uncheck();
  // Installed PD20 views L1 from below against the bright B20 F.Cu pour and the plate; hide both so the probe
  // pixel measures the body itself against a dark background, as on PD15.
  if (id === 'pd20') { await page.locator('[data-plate="hidden"]').click(); await page.locator('#copper-toggle').uncheck(); }
  await page.locator('[data-view="front"]').click();
  await stableCamera(page);
  const point = await page.evaluate(({ board }) => window.__preview.projectPart(board, 'L1'), { board: mainBoard });
  const opaque = await readPixel(page, point.x, point.y);
  const opaquePrograms = await partPrograms(page, mainBoard, 'L1');
  await page.locator('[data-mode="xray"]').click();
  const xray = await readPixel(page, point.x, point.y);
  const xrayPrograms = await partPrograms(page, mainBoard, 'L1');
  await page.locator('#components-toggle').uncheck();
  const hidden = await readPixel(page, point.x, point.y);
  await page.locator('#components-toggle').check();
  check(xrayPrograms.length > 0 && xrayPrograms.every((row) => row.compiled && row.sourceLength > 0 && !row.opaqueDefine && row.transparent),
    `${id}: X-ray recompiles L1 body programs without the OPAQUE define`, xrayPrograms.slice(0, 3));
  check(colourDistance(xray, opaque) > 10 && colourDistance(xray, hidden) > 3,
    `${id}: L1 body renders translucent in X-ray (differs from opaque body and from hidden body)`, { opaque, xray, hidden });
  await page.locator('[data-mode="assembled"]').click();
  const restored = await readPixel(page, point.x, point.y);
  const restoredPrograms = await partPrograms(page, mainBoard, 'L1');
  check(colourDistance(restored, opaque) <= 3 && restoredPrograms.every((row) => row.opacity === row.base.opacity
    && row.transparent === row.base.transparent && row.depthWrite === row.base.depthWrite && row.opaqueDefine === !row.base.transparent),
  `${id}: leaving X-ray restores each WRL material's own opacity, transparency and program`, { opaque, restored, rows: restoredPrograms.slice(0, 3) });
  check(opaquePrograms.every((row) => row.opaqueDefine === !row.base.transparent), `${id}: opaque L1 programs keep the OPAQUE define before X-ray`);
  if (id === 'pd20') { await page.locator('[data-plate="opaque"]').click(); await page.locator('#copper-toggle').check(); }
  await page.locator(`input[data-board="${inputBoard}"]`).check();

  await page.locator('[data-mode="xray"]').click();
  await page.locator('#explode').focus();
  await page.keyboard.press('End');
  let current = await snapshot(page);
  check(current.mode === 'xray' && current.separation === 65, `${id}: separation slider keeps X-ray mode`, { mode: current.mode, separation: current.separation });
  await page.keyboard.press('Home');
  current = await snapshot(page);
  check(current.mode === 'xray' && current.separation === 0, `${id}: returning the slider to zero keeps X-ray mode`, { mode: current.mode });
  // Compare with the same focus outside X-ray: identical added separation, X-ray retained.
  const focusSeparation = async () => {
    await page.locator('#part-search').fill('C38');
    await page.locator(`#search-results button[data-part="${inputBoard}:C38"]`).click();
    await settle(page);
    const result = await snapshot(page);
    await page.locator('#close-details').click();
    await page.locator('#part-search').fill('');
    return result;
  };
  await page.locator('[data-mode="assembled"]').click();
  const plain = await focusSeparation();
  await page.locator('[data-mode="xray"]').click();
  current = await focusSeparation();
  check(current.mode === 'xray' && current.separation === plain.separation && (id !== 'pd15' || plain.separation > 0)
    && await page.locator('[data-mode="xray"]').getAttribute('aria-pressed') === 'true',
  `${id}: focusing a part keeps X-ray and applies the same separation as outside X-ray`,
  { mode: current.mode, separation: current.separation, plainMode: plain.mode, plainSeparation: plain.separation });
  await page.locator('[data-mode="assembled"]').click();

  await page.locator('[data-view="overview"]').click();
  const preset = await stableCamera(page);
  const box = await page.locator('#viewport canvas').boundingBox();
  await page.mouse.move(box.x + box.width * .62, box.y + box.height * .55);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * .70, box.y + box.height * .48, { steps: 6 });
  await page.mouse.up();
  const moved = await stableCamera(page);
  await page.setViewportSize({ width: 1280, height: 820 });
  const resized = await stableCamera(page);
  // OrbitControls may apply a sub-0.01 mm damping remainder on the next frame; a preset
  // reset would instead return to the overview pose, which the drag moved well away from.
  const distance = (a, b) => Math.hypot(...a.map((value, i) => value - b[i]));
  await page.setViewportSize({ width: 1440, height: 900 });
  const restoredSize = await stableCamera(page);
  const kept = distance(moved.position, resized.position) < .01 && distance(moved.target, resized.target) < .01
    && distance(moved.position, restoredSize.position) < .01 && distance(moved.position, preset.position) > 5
    && distance(resized.position, preset.position) > 5;
  check(kept, `${id}: window resize keeps the user's orbited camera instead of resetting the preset`, { preset, moved, resized, restoredSize });
  if (await page.locator('#details').isVisible()) await page.locator('#close-details').click();
  await page.locator('[data-view="overview"]').click();
}

async function coolerChecks(page) {
  let state = await snapshot(page);
  check(state.installed && state.cooler && state.cooler.plate === 'opaque' && state.cooler.plateVisible,
    'pd15: default scene is installed with an opaque cooling plate', state.cooler);
  check(/Installed orientation/.test(state.viewNote) && /component face down/.test(state.viewNote) && /rear cooling plate up/.test(state.viewNote),
    'pd15: default view states the installed orientation', state.viewNote);
  const bounds = await page.evaluate(() => window.__preview.accessoryBounds());
  const byKind = {};
  for (const item of bounds.accessories) (byKind[item.kind] ??= []).push(item);
  const counts = Object.fromEntries(Object.entries(byKind).map(([kind, items]) => [kind, items.length]));
  check(JSON.stringify(counts) === JSON.stringify({ plate: 1, pad: 4, screwHead: 4, screwShaft: 4, frontWasher: 4, stop: 4, rearWasher: 4, nut: 4, leg: 4 }),
    'pd15: accessory groups are one plate, four pads, four sets of mount hardware and four legs', counts);
  check(!bounds.accessories.some((item) => /gauge|AG/i.test(`${item.kind}:${item.id}`)) && !bounds.names.some((name) => /gauge|AG-A1/i.test(name)),
    'pd15: temporary alignment gauges are absent from the installed scene', bounds.names);
  const stack = cooler.installed_stack_mm;
  const installedZ = {
    plate: stack.plate, pad: stack.pad_and_stop, rearWasher: stack.rear_washer, nut: stack.nut, screwHead: stack.screw_head,
    frontWasher: stack.front_washer, screwShaft: stack.screw_shaft, stop: [18.3, stack.pad_and_stop[1]], leg: [0, legSpec.seat_height_mm],
  };
  const zErrors = bounds.accessories.filter((item) => !near(item.installed[2], installedZ[item.kind][0]) || !near(item.installed[5], installedZ[item.kind][1]))
    .map((item) => ({ kind: item.kind, id: item.id, z: [item.installed[2], item.installed[5]], expected: installedZ[item.kind] }));
  check(zErrors.length === 0, 'pd15: every actual accessory mesh spans its contract installed Z range', zErrors.slice(0, 6));
  const boardZ = Object.fromEntries(bounds.boards.map((board) => [board.id, [board.installed[2], board.installed[5]]]));
  check(near(boardZ['board-b'][0], stack.board_b_front) && near(boardZ['board-b'][1], stack.board_b_rear)
    && near(boardZ['board-p15'][0], stack.p15_substrate[0]) && near(boardZ['board-p15'][1], stack.p15_substrate[1]),
  'pd15: installed Board B front/rear 18/19.6 and P15 substrate 5.3..6.9', boardZ);
  const plate = byKind.plate[0];
  check(near(plate.native[5], stack.native_plate_contact_face_z) && near(plate.native[2], stack.native_plate_translation[2])
    && near(plate.native[0], cooler.plate.bounds[0]) && near(plate.native[3], cooler.plate.bounds[2])
    && near(plate.native[1], -cooler.plate.bounds[3]) && near(plate.native[4], -cooler.plate.bounds[1]),
  'pd15: plate contact face is native z=-2.8 inside the contract profile', plate.native);
  const mountErrors = [];
  for (const hole of cooler.holes) {
    for (const kind of ['screwHead', 'screwShaft', 'frontWasher', 'stop', 'rearWasher', 'nut']) {
      const item = byKind[kind].find((entry) => entry.id === hole.ref);
      const cx = (item.native[0] + item.native[3]) / 2, cy = (item.native[1] + item.native[4]) / 2;
      if (!near(cx, hole.xy[0], 1e-3) || !near(cy, -hole.xy[1], 1e-3)) mountErrors.push({ ref: hole.ref, kind, center: [cx, -cy] });
    }
  }
  check(mountErrors.length === 0 && byKind.screwHead.map((item) => item.id).sort().join() === 'H10,H11,H8,H9',
    'pd15: H8-H11 hardware is centred on the contract mount XY, including H11 at x=99.2', mountErrors);
  const legErrors = Object.entries(legSpec.assembly.corner_centers_pcb_mm).filter(([ref, [x, y]]) => {
    const item = byKind.leg.find((entry) => entry.id === ref);
    return !item || !near((item.native[0] + item.native[3]) / 2, x, 1e-3) || !near((item.native[1] + item.native[4]) / 2, -y, 1e-3);
  });
  check(legErrors.length === 0, 'pd15: 18 mm adhesive legs stand at H4-H7', legErrors);
  const padErrors = cooler.pad.patches.filter((patch) => {
    const item = byKind.pad.find((entry) => entry.id === patch.id);
    return !item || !near(item.native[3] - item.native[0], cooler.pad.cut_size[0]) || !near(item.native[4] - item.native[1], cooler.pad.cut_size[1])
      || !near((item.native[0] + item.native[3]) / 2, patch.center[0], 1e-3) || !near((item.native[1] + item.native[4]) / 2, -patch.center[1], 1e-3);
  });
  check(padErrors.length === 0, 'pd15: P6/P7/P8/P4 pads are 14 x 16 mm at their contract centres', padErrors);

  const listed = await page.locator('#accessory-list li').evaluateAll((items) => items.map((item) => [item.dataset.accessory, Number(item.dataset.count), item.textContent]));
  check(await page.locator('#cooler-section').isVisible() && listed.length === 8 && listed.every(([, count]) => count >= 1)
    && listed.some(([kind, , text]) => kind === 'pad' && /1\.20 mm/.test(text) && /1\.524 mm free/.test(text) && /not simulated/.test(text) && /U3 has no pad/.test(text)),
  'pd15: accessory list names the eight groups and the pad compression limits', listed.map(([kind, count]) => `${kind}:${count}`));
  const noteText = await page.locator('#accessory-note').innerText();
  check(/not fitted electrical parts/.test(noteText), 'pd15: accessories are labelled separately from fitted electrical parts', noteText);
  // 'PEEK' is not used: the H8-H11 PCB hole footprints legitimately carry a PEEK footprint name.
  for (const query of ['PD15-CS-A1', 'PD15-FW-A1', 'SPE-M2', 'plate']) {
    await page.locator('#part-search').fill(query);
    check(await page.locator('#search-results button').count() === 0, `pd15: component search excludes accessory query "${query}"`);
  }
  await page.locator('#part-search').fill('');
  check(state.parts === 98, 'pd15: accessories do not change the fitted electrical model count', state.parts);

  const labels = await page.locator('.cooler-label').evaluateAll((nodes) => nodes.map((node) => ({ id: node.dataset.label, text: node.textContent,
    visible: !node.hidden, ...(() => { const r = node.getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; })() })));
  const wanted = ['H8', 'H9', 'H10', 'H11', 'P6', 'P7', 'P8', 'P4'];
  check(wanted.every((label) => labels.some((row) => row.id === label && row.visible && row.x > 0 && row.x < 1440 && row.y > 0 && row.y < 900))
    && ['P6 · U6', 'P7 · U7', 'P8 · U8', 'P4 · U4'].every((text) => labels.some((row) => row.text === text)),
  'pd15: H8-H11 and P6/P7/P8/P4 (U6/U7/U8/U4) labels are on screen', labels);
  await page.locator('#labels-toggle').uncheck();
  await settle(page);
  check((await snapshot(page)).cooler.labels.length === 0, 'pd15: label toggle hides the cooler labels');
  await page.locator('#labels-toggle').check();
  await settle(page);

  const screen = async (ref) => {
    const hole = cooler.holes.find((entry) => entry.ref === ref);
    return page.evaluate(([x, y]) => window.__preview.projectNative(x, -y, -1.6), hole.xy);
  };
  await page.locator('[data-view="back"]').click();
  await stableCamera(page);
  state = await snapshot(page);
  let [h8, h9] = [await screen('H8'), await screen('H9')];
  check(await page.locator('[data-view="back"]').innerText() === 'Rear' && /Rear view/.test(state.viewNote) && /mirrored in X relative to the PCB front drawing/.test(state.viewNote)
    && h9.x < h8.x && h9.y < h8.y, 'pd15: rear view states and shows X mirroring relative to the PCB front drawing', { note: state.viewNote, h8, h9 });
  await shot(page, 'pd15-rear');
  const platePoint = await page.evaluate(() => window.__preview.projectNative(55, -40, -5.8));
  const opaquePlate = await readPixel(page, platePoint.x, platePoint.y);
  await page.locator('[data-plate="transparent"]').click();
  state = await snapshot(page);
  const transparentPlate = await readPixel(page, platePoint.x, platePoint.y);
  check(state.cooler.plate === 'transparent' && state.cooler.plateTransparent && state.cooler.plateOpacity < 1 && state.cooler.plateVisible
    && await page.locator('[data-plate="transparent"]').getAttribute('aria-pressed') === 'true' && colourDistance(opaquePlate, transparentPlate) > 6,
  'pd15: Transparent plate mode renders the plate translucent', { opaquePlate, transparentPlate });
  await shot(page, 'pd15-rear-transparent-plate');
  await page.locator('[data-plate="hidden"]').click();
  state = await snapshot(page);
  const hiddenPlate = await readPixel(page, platePoint.x, platePoint.y);
  check(state.cooler.plate === 'hidden' && !state.cooler.plateVisible && colourDistance(opaquePlate, hiddenPlate) > 6,
    'pd15: Hidden plate mode removes the plate and exposes the board rear', { opaquePlate, hiddenPlate });
  await page.locator('[data-plate="opaque"]').click();
  state = await snapshot(page);
  check(state.cooler.plate === 'opaque' && !state.cooler.plateTransparent && state.cooler.plateOpacity === 1
    && colourDistance(opaquePlate, await readPixel(page, platePoint.x, platePoint.y)) <= 3, 'pd15: Opaque plate mode restores the plate');

  await page.locator('[data-view="front"]').click();
  await stableCamera(page);
  state = await snapshot(page);
  [h8, h9] = [await screen('H8'), await screen('H9')];
  check(await page.locator('[data-view="front"]').innerText() === 'Front' && /Front view/.test(state.viewNote) && /not mirrored/.test(state.viewNote)
    && h9.x > h8.x && h9.y < h8.y, 'pd15: front view states and shows the unmirrored PCB front drawing orientation', { note: state.viewNote, h8, h9 });
  await shot(page, 'pd15-front');
  const head = await page.evaluate(([x, y]) => window.__preview.projectNative(x, -y, 1.8), cooler.holes.find((hole) => hole.ref === 'H8').xy);
  const blocked = await page.evaluate(({ x, y }) => window.__preview.hitAt(x, y), head);
  await page.locator('input[data-board="board-p15"]').uncheck();
  const access = await page.evaluate(({ x, y }) => window.__preview.hitAt(x, y), head);
  check(blocked?.board === 'board-p15' && /^(screwHead|frontWasher):H8$/.test(access?.accessory ?? ''),
    'pd15: P15 covers H8 from the front and hiding P15 exposes the H8 screw head', { blocked, access });
  await shot(page, 'pd15-front-p15-hidden');
  await page.locator('input[data-board="board-p15"]').check();

  await page.locator('#hardware-toggle').uncheck();
  await page.locator('#legs-toggle').uncheck();
  state = await snapshot(page);
  check(state.cooler.visibleAccessories === 1 && state.cooler.plateVisible, 'pd15: hardware and leg toggles hide pads, mount hardware and legs');
  await page.locator('#hardware-toggle').check();
  await page.locator('#legs-toggle').check();
  await page.locator('[data-view="overview"]').click();
  await page.locator('[data-mode="exploded"]').click();
  const exploded = await page.evaluate(() => window.__preview.accessoryBounds());
  const low = (kind) => Math.min(...exploded.accessories.filter((item) => item.kind === kind).map((item) => item.installed[2]));
  const high = (kind) => Math.max(...exploded.accessories.filter((item) => item.kind === kind).map((item) => item.installed[5]));
  check(low('pad') > stack.pad_and_stop[0] && low('stop') > high('pad') && low('plate') > high('stop') && low('rearWasher') > high('plate')
    && low('nut') > high('rearWasher') && high('screwShaft') < stack.screw_shaft[1] && near(low('leg'), 0),
  'pd15: exploded mode separates pads, stops, plate, washers and nuts along Z', { pad: low('pad'), stop: low('stop'), plate: low('plate'), nut: low('nut') });
  await page.locator('[data-mode="assembled"]').click();
  await page.locator('[data-view="overview"]').click();
}

async function pd20CoolerChecks(page) {
  let state = await snapshot(page);
  check(state.installed && state.cooler && state.cooler.plate === 'opaque' && state.cooler.plateVisible,
    'pd20: default scene is installed with an opaque PD20-Cooler-A1 plate', state.cooler);
  check(/Installed orientation/.test(state.viewNote) && /component face down/.test(state.viewNote), 'pd20: default view states the installed orientation', state.viewNote);
  const bounds = await page.evaluate(() => window.__preview.accessoryBounds());
  const byKind = {};
  for (const item of bounds.accessories) (byKind[item.kind] ??= []).push(item);
  const counts = Object.fromEntries(Object.entries(byKind).map(([kind, items]) => [kind, items.length]));
  check(JSON.stringify(counts) === JSON.stringify({ plate: 1, pad: 2, stop: 4, washer: 4, cornerScrewHead: 4, cornerScrewShaft: 4, leg: 4 }),
    'pd20: one plate, two pads, four corner stops, washers and M3 screws, four corner supports; no PD15 front washers or nuts', counts);
  const stack = cooler20.installed_stack_mm;
  const installedZ = { plate: stack.plate, pad: stack.stop_and_pad_gap, stop: stack.stop_and_pad_gap, washer: stack.washer,
    cornerScrewHead: stack.screw_head, cornerScrewShaft: stack.screw_shaft, leg: [0, legSpec.seat_height_mm] };
  const zErrors = bounds.accessories.filter((item) => !near(item.installed[2], installedZ[item.kind][0]) || !near(item.installed[5], installedZ[item.kind][1]))
    .map((item) => ({ kind: item.kind, id: item.id, z: [item.installed[2], item.installed[5]], expected: installedZ[item.kind] }));
  check(zErrors.length === 0, 'pd20: every accessory mesh spans its PD20 contract installed Z range', zErrors.slice(0, 6));
  const boardZ = Object.fromEntries(bounds.boards.map((board) => [board.id, [board.installed[2], board.installed[5]]]));
  check(near(boardZ['board-b20-draft'][0], stack.b20_front, 0.02) && near(boardZ['board-b20-draft'][1], stack.b20_rear, 0.02)
    && near(boardZ['board-p'][0], stack.board_p_substrate[0], 0.02) && near(boardZ['board-p'][1], stack.board_p_substrate[1], 0.02),
  'pd20: installed B20 front/rear 18/19.6 and Board P r3 substrate 5.3..6.9', boardZ);
  const plate = byKind.plate[0];
  check(near(plate.native[5], stack.native_plate_contact_face_z) && near(plate.native[0], cooler20.plate.bounds[0]) && near(plate.native[3], cooler20.plate.bounds[2])
    && near(plate.native[1], -cooler20.plate.bounds[3]) && near(plate.native[4], -cooler20.plate.bounds[1]),
  'pd20: plate contact face sits at the PD20 stop height inside the contract profile', plate.native);
  const mountErrors = [];
  for (const mount of cooler20.mounts) {
    for (const kind of ['stop', 'washer', 'cornerScrewHead', 'cornerScrewShaft', 'leg']) {
      const item = byKind[kind].find((entry) => entry.id === mount.ref);
      const cx = item ? (item.native[0] + item.native[3]) / 2 : NaN, cy = item ? (item.native[1] + item.native[4]) / 2 : NaN;
      if (!near(cx, mount.xy[0], 1e-3) || !near(cy, -mount.xy[1], 1e-3)) mountErrors.push({ ref: mount.ref, kind, center: [cx, -cy] });
    }
  }
  check(mountErrors.length === 0 && byKind.cornerScrewHead.map((item) => item.id).sort().join() === 'H4,H5,H6,H7',
    'pd20: corner hardware and supports are centred on the shared B20 supports H4-H7 (including H4/H7 at y=-6)', mountErrors);
  const padErrors = cooler20.pad.patches.filter((patch) => {
    const item = byKind.pad.find((entry) => entry.id === patch.id);
    return !item || !near(item.native[3] - item.native[0], cooler20.pad.cut_size[0]) || !near(item.native[4] - item.native[1], cooler20.pad.cut_size[1])
      || !near((item.native[0] + item.native[3]) / 2, patch.center[0], 1e-3) || !near((item.native[1] + item.native[4]) / 2, -patch.center[1], 1e-3);
  });
  check(padErrors.length === 0, 'pd20: P1/P3 pads are 16 x 16 mm at their contract centres', padErrors);
  const listed = await page.locator('#accessory-list li').evaluateAll((items) => items.map((item) => [item.dataset.accessory, Number(item.dataset.count), item.textContent]));
  check(await page.locator('#cooler-section').isVisible() && listed.length === 6
    && listed.some(([kind, , text]) => kind === 'pad' && /1\.20 mm/.test(text) && /not simulated/.test(text) && /U2 has no pad/.test(text))
    && listed.some(([kind, , text]) => kind === 'leg' && /PD20 corner supports/.test(text) && /7 mm blind M3 bore/.test(text))
    && (await page.locator('#cooler-revision').textContent()) === 'PD20-Cooler-A1' && /H7\/H4\/H5\/H6 and pad labels/.test(await page.locator('#labels-toggle-text').textContent()),
  'pd20: accessory list names the six PD20 groups, the stop gap and the U2 exclusion', listed.map(([kind, count]) => `${kind}:${count}`));
  check(/not fitted electrical parts/.test(await page.locator('#accessory-note').innerText()) && !/PD15|H8|PEEK screw/.test(await page.locator('#accessory-note').innerText()),
    'pd20: accessories are labelled separately and carry no PD15 wording');
  for (const query of ['PD20-CS-A1', 'ISO 7380', 'plate']) {
    await page.locator('#part-search').fill(query);
    check(await page.locator('#search-results button').count() === 0, `pd20: component search excludes accessory query "${query}"`);
  }
  await page.locator('#part-search').fill('');
  check(state.parts === 338, 'pd20: accessories do not change the fitted electrical model count', state.parts);
  const labels = await page.locator('.cooler-label').evaluateAll((nodes) => nodes.map((node) => ({ id: node.dataset.label, text: node.textContent, visible: !node.hidden })));
  check(['H4', 'H5', 'H6', 'H7', 'P1', 'P3'].every((id) => labels.some((row) => row.id === id && row.visible)) && labels.some((row) => row.text === 'P3 · U3'),
    'pd20: H4-H7 and P1/P3 labels are on screen', labels);
  const screen = (ref) => page.evaluate(([x, y]) => window.__preview.projectNative(x, -y, -1.6), cooler20.mounts.find((m) => m.ref === ref).xy);
  await page.locator('[data-view="back"]').click();
  await stableCamera(page);
  state = await snapshot(page);
  let [h7, h4] = [await screen('H7'), await screen('H4')];
  check(/Rear view/.test(state.viewNote) && /mirrored in X relative to the PCB front drawing/.test(state.viewNote) && h7.x > h4.x,
    'pd20: rear view states and shows X mirroring', { note: state.viewNote, h7, h4 });
  await shot(page, 'pd20-rear');
  const platePoint = await page.evaluate(() => window.__preview.projectNative(70, -55, -5.8));
  const opaquePlate = await readPixel(page, platePoint.x, platePoint.y);
  await page.locator('[data-plate="transparent"]').click();
  state = await snapshot(page);
  const transparentPlate = await readPixel(page, platePoint.x, platePoint.y);
  check(state.cooler.plate === 'transparent' && state.cooler.plateTransparent && colourDistance(opaquePlate, transparentPlate) > 6,
    'pd20: Transparent plate mode renders the plate translucent', { opaquePlate, transparentPlate });
  await page.locator('[data-plate="hidden"]').click();
  state = await snapshot(page);
  const hiddenPlate = await readPixel(page, platePoint.x, platePoint.y);
  check(state.cooler.plate === 'hidden' && !state.cooler.plateVisible && colourDistance(opaquePlate, hiddenPlate) > 6,
    'pd20: Hidden plate mode removes the plate and exposes the B20 rear', { opaquePlate, hiddenPlate });
  await shot(page, 'pd20-rear-plate-hidden');
  await page.locator('[data-plate="opaque"]').click();
  await page.locator('[data-view="front"]').click();
  await stableCamera(page);
  state = await snapshot(page);
  [h7, h4] = [await screen('H7'), await screen('H4')];
  check(/Front view/.test(state.viewNote) && /not mirrored/.test(state.viewNote) && h4.x > h7.x, 'pd20: front view is unmirrored', { h7, h4 });
  await page.locator('input[data-board="board-p"]').uncheck();
  state = await snapshot(page);
  check(state.boards.find((b) => b.id === 'board-p').visible === false && state.cooler.plateVisible, 'pd20: the input module can be hidden with the cooler kept');
  await page.locator('input[data-board="board-p"]').check();
  await page.locator('#hardware-toggle').uncheck();
  await page.locator('#legs-toggle').uncheck();
  state = await snapshot(page);
  check(state.cooler.visibleAccessories === 1 && state.cooler.plateVisible, 'pd20: hardware and support toggles hide pads, corner hardware and supports');
  await page.locator('#hardware-toggle').check();
  await page.locator('#legs-toggle').check();
  await page.locator('[data-view="overview"]').click();
  await page.locator('[data-mode="exploded"]').click();
  const exploded = await page.evaluate(() => window.__preview.accessoryBounds());
  const low = (kind) => Math.min(...exploded.accessories.filter((item) => item.kind === kind).map((item) => item.installed[2]));
  const high = (kind) => Math.max(...exploded.accessories.filter((item) => item.kind === kind).map((item) => item.installed[5]));
  check(low('pad') > stack.stop_and_pad_gap[0] && low('plate') > high('stop') && low('washer') > high('plate') && low('cornerScrewHead') > high('washer') && near(low('leg'), 0),
    'pd20: exploded mode separates pads, stops, plate, washers and screws along Z', { pad: low('pad'), plate: low('plate'), screw: low('cornerScrewHead') });
  await shot(page, 'pd20-exploded-cooler');
  await page.locator('[data-mode="assembled"]').click();
  await page.locator('[data-view="overview"]').click();
}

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
  {
    // Footer size must come from the product's own conversion-board outline in the source projection.
    // Compare against the data embedded in the page under test, and require it to match the current source projection.
    const data = await page.evaluate(() => JSON.parse(document.querySelector('#preview-data').textContent));
    const projection = JSON.parse(fs.readFileSync(path.join(here, 'view-data.json'), 'utf8'));
    const variant = data.variants.find((v) => v.id === id);
    const source = data.boards.find((board) => board.id === variant.conversionBoardId);
    const [x0, y0, x1, y1] = source.bounds;
    const expectedText = { pd15: '110 × 85 mm', pd20: '110 × 95 mm' }[id];
    const expectedBoard = { pd15: 'board-b', pd20: 'board-b20-draft' }[id];
    const footer = page.locator('#panel-foot-size');
    const shown = (await footer.innerText()).trim();
    check(variant.conversionBoardId === expectedBoard && source.path === `boards/${expectedBoard}/${expectedBoard}.kicad_pcb`
      && data.inputs[source.path] === source.sha256 && projection.inputs[source.path] === source.sha256,
      `${id}: footer reads the ${expectedBoard} conversion board`, { conversionBoardId: variant.conversionBoardId, path: source.path });
    check(await footer.isVisible() && shown === `${+(x1 - x0).toFixed(3)} × ${+(y1 - y0).toFixed(3)} mm` && shown === expectedText,
      `${id}: visible footer shows ${expectedText} from the source outline bounds`, { shown, bounds: source.bounds });
    check(/conversion board/.test(await page.locator('.panel-foot').innerText()), `${id}: footer keeps its conversion-board wording`);
  }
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
  if (id === 'pd15') await coolerChecks(page);
  else await pd20CoolerChecks(page);
  await xrayRegressionChecks(page, id);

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
    // Test-only renderer handle for program inspection; never embedded in the viewer.
    await page.addInitScript(installDepthProbe);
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
