// Build an offline, single-file assembly viewer. No app deployment is performed.
// Usage: node source/build_viewer.mjs [scene.json] [output.html]
// Optional PD15_REPOSITORY=/absolute/path/to/zudo-pd supplies installed dependencies.
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname, resolve, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
import { createHash } from 'node:crypto';
import { gzipSync } from 'node:zlib';

const source = dirname(fileURLToPath(import.meta.url));
const root = resolve(source, '..');
const repository = process.env.PD15_REPOSITORY || resolve(root, '../zudo-pd');
const require = createRequire(join(repository, 'package.json'));
const { build } = require('esbuild');
const scenePath = resolve(process.argv[2] || join(root, 'scene.json'));
const output = resolve(process.argv[3] || join(root, 'PD15-Cooler-A1-3D-Preview.html'));
const sceneBytes = await readFile(scenePath);
const scene = JSON.parse(sceneBytes.toString('utf8'));
if (!Array.isArray(scene.geometries) || !Array.isArray(scene.parts) || !scene.parts.length) throw new Error('Missing scene geometries/parts');
const geometryIds = new Set(scene.geometries.map((g) => g.id));
for (const part of scene.parts) if (!geometryIds.has(part.geometry)) throw new Error(`Unknown geometry ${part.geometry}`);
const compactScene = Buffer.from(JSON.stringify(scene));
const compressed = gzipSync(compactScene, { level: 9 });
const result = await build({ entryPoints: [join(source, 'viewer.js')], bundle: true, format: 'iife', minify: true,
  write: false, target: 'es2022', legalComments: 'inline',
  nodePaths: [join(repository, 'doc/node_modules'), join(repository, 'node_modules')],
});
const bundle = result.outputFiles[0].text;
const template = await readFile(join(source, 'index.html'), 'utf8');
const css = await readFile(join(source, 'viewer.css'), 'utf8');
const html = template.replace('/* INLINE_VIEWER_CSS */', css)
  .replace('INLINE_SCENE_DATA', compressed.toString('base64'))
  .replace('/* INLINE_VIEWER_JS */', () => bundle.replace(/<\/script/gi, '<\\/script'));
if (html.includes('INLINE_SCENE_DATA') || html.includes('INLINE_VIEWER_JS')) throw new Error('Unreplaced template marker');
await mkdir(dirname(output), { recursive: true });
await writeFile(output, html);
const sha = (data) => createHash('sha256').update(data).digest('hex');
const receipt = {
  revision: scene.revision, source_scene: scenePath, output,
  geometry_count: scene.geometries.length, part_count: scene.parts.length,
  bytes: { original_scene: sceneBytes.length, compact_scene: compactScene.length, gzip_scene: compressed.length,
    base64_scene: compressed.toString('base64').length, viewer_bundle: Buffer.byteLength(bundle), html: Buffer.byteLength(html) },
  sha256: { scene: sha(sceneBytes), html: sha(html), viewer_source: sha(await readFile(join(source, 'viewer.js'))),
    stylesheet: sha(css), template: sha(template) },
  runtime: 'Embedded Three.js + OrbitControls; embedded gzip scene; no fetch, external scripts, fonts or assets',
  status: 'Visualization build only; not native KiCad or physical verification',
};
await writeFile(join(root, 'build-receipt.json'), JSON.stringify(receipt, null, 2) + '\n');
console.log(JSON.stringify(receipt, null, 2));
