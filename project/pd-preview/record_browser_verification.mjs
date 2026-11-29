// Record browser-verification.json from an actual test_browser.mjs output directory.
//   node project/pd-preview/record_browser_verification.mjs --out DIR --browser "<name and version>"
// Counts and results are copied from DIR/browser-results.json and DIR/<variant>-depth-results.json;
// nothing is invented. Refuses to record a failed or incomplete run.
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, '../..');
const publicDir = path.join(repo, 'doc/public/assets/pd-preview');
const target = path.join(here, 'browser-verification.json');
const args = process.argv.slice(2);
const option = (name) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : undefined; };
const outDir = option('--out');
const browser = option('--browser');
if (!outDir || !browser) throw new Error('Usage: record_browser_verification.mjs --out DIR --browser "<name and version>"');

const digest = (file) => createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const results = JSON.parse(fs.readFileSync(path.join(outDir, 'browser-results.json'), 'utf8'));
if (!results.passed || results.failures.length || !results.results.length) throw new Error('Refusing to record a failed browser run.');
const depth = ['pd15', 'pd20'].flatMap((id) => JSON.parse(fs.readFileSync(path.join(outDir, `${id}-depth-results.json`), 'utf8')).results);
if (!depth.length || depth.some((probe) => !probe.ok)) throw new Error('Refusing to record missing or failed depth probes.');
const previous = JSON.parse(fs.readFileSync(target, 'utf8'));
const head = execFileSync('git', ['rev-parse', 'HEAD'], { cwd: repo, encoding: 'utf8' }).trim();
const dirty = execFileSync('git', ['status', '--porcelain'], { cwd: repo, encoding: 'utf8' }).trim() !== '';
const artifacts = {};
for (const name of ['pd15-3d.html', 'pd15-assembled.png', 'pd15-exploded.png', 'pd20-3d.html', 'pd20-assembled.png', 'pd20-exploded.png']) {
  artifacts[name] = digest(path.join(publicDir, name));
}
const { baseline_positive_control: baseline, ...depthMethod } = previous.depth_regression;
const record = {
  checked_date: new Date().toISOString().slice(0, 10),
  source_base: head,
  source_base_note: dirty ? 'Run on an uncommitted worktree based on source_base; the exact viewer and data are identified by the artifact and source-data hashes.' : 'Run on the committed source_base.',
  browser,
  viewports: previous.viewports,
  passed: true,
  check_count: results.results.length,
  checks: results.results,
  depth_regression: {
    ...depthMethod,
    pixel_probe_count: depth.length,
    ...(baseline ? { historical_baseline_positive_control: { ...baseline, note: 'Recorded for the pre-fix #335 viewer; not re-run here.' } } : {}),
  },
  source_data_sha256: digest(path.join(here, 'view-data.json')),
  artifacts,
  scope: 'Browser rendering and interaction checks, including actual fitted-model bounds against retained native CAD reports and installed PD15-Cooler-A1 accessory geometry against the cooler contract; no new native CAD run or physical qualification. The complete suite ran on the final viewer HTML bytes listed here.',
};
fs.writeFileSync(target, `${JSON.stringify(record, null, 2)}\n`);
console.log(`Wrote ${path.relative(repo, target)}: ${record.check_count} checks, ${depth.length} depth probes.`);
