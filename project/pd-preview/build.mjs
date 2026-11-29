/** Build the two offline, source-bound PD board previews. Never writes CAD inputs. */
import { build as bundle } from 'esbuild';
import { createHash } from 'node:crypto';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../..');
const outputDirectory = path.join(root, 'doc/public/assets/pd-preview');
const pageBudget = 24_000_000;
const variantIds = ['pd15', 'pd20'];
const referenceCommit = 'd999b9294e7f78d4cff384ba3511597bba7894d7';

const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const htmlText = value => String(value).replace(/[&<>"']/g, character => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
})[character]);
const inlineJson = value => JSON.stringify(value)
  .replaceAll('<', '\\u003c').replaceAll('\u2028', '\\u2028').replaceAll('\u2029', '\\u2029');

async function readFile(relativePath) {
  try {
    return await fs.readFile(path.join(root, relativePath));
  } catch (error) {
    if (error.code === 'ENOENT') throw new Error(`Missing input: ${relativePath}. Run pnpm previews:3d:generate.`);
    throw error;
  }
}

async function verifyInputs(data) {
  if (data.schemaVersion !== 1 || !data.inputs || !Object.keys(data.inputs).length) {
    throw new Error('Unsupported or empty preview input manifest. Run pnpm previews:3d:generate.');
  }
  const stale = [];
  for (const [relativePath, expected] of Object.entries(data.inputs)) {
    const destination = path.resolve(root, relativePath);
    if (path.isAbsolute(relativePath) || !destination.startsWith(root + path.sep)) {
      throw new Error(`Input path must stay inside the repository: ${relativePath}`);
    }
    if (!/^[a-f\d]{64}$/.test(expected)) throw new Error(`Invalid input SHA-256: ${relativePath}`);
    const resolved = await fs.realpath(destination).catch(error => {
      if (error.code === 'ENOENT') throw new Error(`Missing input: ${relativePath}. Run pnpm previews:3d:generate.`);
      throw error;
    });
    if (!resolved.startsWith(root + path.sep)) throw new Error(`Input symlink leaves the repository: ${relativePath}`);
    if (digest(await readFile(relativePath)) !== expected) stale.push(relativePath);
  }
  if (stale.length) throw new Error(`Stale preview inputs:\n${stale.join('\n')}\nRun pnpm previews:3d:generate.`);
}

function selectVariant(data, id) {
  const variants = data.variants.filter(variant => variant.id === id);
  if (variants.length !== 1) throw new Error(`Expected exactly one ${id} variant.`);
  const variant = variants[0];
  if (!variant.boardIds.includes(variant.conversionBoardId)) throw new Error(`Variant ${id} conversion board ${variant.conversionBoardId} is not one of its boards.`);
  const boards = variant.boardIds.map(boardId => {
    const matches = data.boards.filter(board => board.id === boardId);
    if (matches.length !== 1) throw new Error(`Expected exactly one board ${boardId} for ${id}.`);
    return matches[0];
  });
  const modelKeys = new Set(boards.flatMap(board => board.footprints.flatMap(footprint =>
    footprint.models.map(model => model.key))));
  const models = {};
  for (const key of [...modelKeys].sort()) {
    if (!Object.hasOwn(data.models, key)) throw new Error(`Missing model ${key} for ${id}.`);
    const model = data.models[key];
    if (digest(model.source) !== model.sha256 || data.inputs[model.path] !== model.sha256) {
      throw new Error(`Model ${key} no longer matches its input receipt. Run pnpm previews:3d:generate.`);
    }
    models[key] = model;
  }
  for (const board of boards) {
    if (data.inputs[board.path] !== board.sha256) throw new Error(`Board ${board.id} has an inconsistent source receipt.`);
  }
  // Mechanical accessories belong only to their own variant (PD15-Cooler-A1 for PD15, PD20-Cooler-A1 for PD20).
  const accessories = data.accessories?.[id] ?? null;
  if (accessories) {
    for (const [file, sha] of [[accessories.contract, accessories.contractSha256], [accessories.plate.path, accessories.plate.sha256],
      [accessories.legs.source, accessories.legs.sha256]]) {
      if (!/^[a-f\d]{64}$/.test(sha) || data.inputs[file] !== sha) throw new Error(`Accessory input ${file} has an inconsistent source receipt.`);
    }
  }
  // Each page embeds only its own variant's input manifest (shared runtime plus its own
  // boards, receipt, models and accessories), so each product's cooler inputs never touch the other page.
  const listed = data.variantInputs?.[id];
  if (!Array.isArray(listed) || !listed.length) throw new Error(`Missing per-variant input list for ${id}. Run pnpm previews:3d:generate.`);
  const inputs = {};
  for (const file of [...listed].sort()) {
    if (!Object.hasOwn(data.inputs, file)) throw new Error(`Variant ${id} lists unknown input ${file}.`);
    inputs[file] = data.inputs[file];
  }
  for (const required of [...boards.map((board) => board.path), ...Object.values(models).map((model) => model.path)]) {
    if (!Object.hasOwn(inputs, required)) throw new Error(`Variant ${id} input list omits ${required}.`);
  }
  if (accessories) {
    for (const required of [accessories.contract, accessories.plate.path, accessories.legs.source]) {
      if (!Object.hasOwn(inputs, required)) throw new Error(`Variant ${id} input list omits ${required}.`);
    }
  }
  const { variantInputs: _all, ...rest } = data;
  return { ...rest, inputs, variant, variants, boards, models, accessories };
}

function safeScript(source, label) {
  // The bootstrap and attribution are placed in HTML. Refuse an unsafe delimiter
  // rather than allowing it to truncate or change the surrounding document.
  if (/<\/script|<!--/i.test(source)) throw new Error(`${label} contains an unsafe inline-script delimiter.`);
  return source;
}

function offlineBootstrap(bytes) {
  // Third-party libraries may legitimately contain HTML template strings. Preserve
  // every bundled byte in base64 instead of rewriting those strings for HTML.
  const encoded = Buffer.from(bytes).toString('base64');
  return safeScript(`(() => {
    const bytes = Uint8Array.from(atob(${JSON.stringify(encoded)}), character => character.charCodeAt(0));
    const url = URL.createObjectURL(new Blob([bytes], { type: 'text/javascript' }));
    const script = document.createElement('script');
    script.src = url;
    script.onload = () => URL.revokeObjectURL(url);
    script.onerror = () => {
      URL.revokeObjectURL(url);
      document.querySelector('#loading-message').textContent = 'The embedded viewer could not load. Reload this page in a browser with JavaScript enabled.';
      document.querySelector('#loading .loader').hidden = true;
      document.querySelector('#status-text').textContent = 'Preview unavailable';
      window.__preview = { ready: false, error: 'Embedded viewer load failed' };
    };
    document.body.append(script);
  })();`, 'Offline viewer bootstrap');
}

async function main() {
  const args = process.argv.slice(2);
  if (args.some(argument => argument !== '--check')) throw new Error('Usage: node project/pd-preview/build.mjs [--check]');
  const check = args.includes('--check');
  const data = JSON.parse(await readFile('project/pd-preview/view-data.json'));
  await verifyInputs(data);
  const threeDirectory = path.join(root, 'doc/node_modules/three');
  const threePackage = JSON.parse(await fs.readFile(path.join(threeDirectory, 'package.json'), 'utf8'));
  if (threePackage.version !== '0.185.1') throw new Error(`Expected the pinned Three.js 0.185.1, found ${threePackage.version}.`);
  const threeLicense = await fs.readFile(path.join(threeDirectory, 'LICENSE'), 'utf8');
  const licenses = safeScript([
    `Three.js ${threePackage.version}, including OrbitControls and VRMLLoader (MIT):`,
    threeLicense.trim(),
    '',
    'Preview design and read-only KiCad parser adapted from Takazudo/zudo-osc-hole-field:',
    `https://github.com/Takazudo/zudo-osc-hole-field/tree/${referenceCommit}/project/osc-hole-field/instrument-preview`,
    'Source files: kicad_pcb.py, shell.html, viewer.js and the offline build approach.',
    'Board geometry and retained model inputs are from Takazudo/zudo-pd; see the input SHA-256 manifest.',
  ].join('\n\n'), 'Licenses');
  const result = await bundle({
    entryPoints: [path.join(here, 'viewer.js')],
    absWorkingDir: root,
    nodePaths: [path.join(root, 'doc/node_modules')],
    bundle: true,
    format: 'iife',
    platform: 'browser',
    target: ['es2022'],
    minify: true,
    legalComments: 'inline',
    charset: 'utf8',
    write: false,
    logLevel: 'warning',
  });
  const app = offlineBootstrap(result.outputFiles[0].contents);
  const shell = await fs.readFile(path.join(here, 'shell.html'), 'utf8');
  for (const name of ['TITLE', 'VARIANT', 'DATA', 'APP', 'LICENSES']) {
    if (!shell.includes(`@@${name}@@`)) throw new Error(`Shell is missing @@${name}@@.`);
  }
  const pages = variantIds.map(id => {
    const selected = selectVariant(data, id);
    const substitutions = {
      TITLE: htmlText(`${selected.variant.title} · 3D preview`),
      VARIANT: htmlText(id),
      DATA: inlineJson(selected),
      APP: app,
      LICENSES: licenses,
    };
    // Cooler markup ships only on a page that has cooler accessories.
    const variantShell = shell.replace(/<!--@@COOLER-->([\s\S]*?)<!--@@\/COOLER-->/g, (_, block) => (selected.accessories ? block : ''));
    if (variantShell.includes('@@COOLER')) throw new Error('Unbalanced cooler markup markers in shell.html.');
    const html = variantShell.replace(/@@(TITLE|VARIANT|DATA|APP|LICENSES)@@/g, (_, name) => substitutions[name]);
    const bytes = Buffer.from(html);
    if (bytes.length > pageBudget) throw new Error(`${id} preview exceeds ${pageBudget} bytes (${bytes.length}).`);
    return { id, bytes, destination: path.join(outputDirectory, `${id}-3d.html`) };
  });
  const stale = [];
  if (!check) await fs.mkdir(outputDirectory, { recursive: true });
  for (const page of pages) {
    const relativePath = path.relative(root, page.destination);
    if (check) {
      const previous = await fs.readFile(page.destination).catch(error => {
        if (error.code === 'ENOENT') return null;
        throw error;
      });
      if (!previous || !previous.equals(page.bytes)) stale.push(relativePath);
      else console.log(`PASS ${relativePath} (${page.bytes.length} bytes; source hashes match)`);
    } else {
      await fs.writeFile(page.destination, page.bytes);
      console.log(`Wrote ${relativePath} (${page.bytes.length} bytes)`);
    }
  }
  if (stale.length) throw new Error(`Missing or stale preview pages:\n${stale.join('\n')}\nRun pnpm previews:3d:generate.`);
}

main().catch(error => {
  console.error(`FAIL ${error.message}`);
  process.exitCode = 1;
});
