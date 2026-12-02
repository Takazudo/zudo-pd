import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import test from 'node:test';
import { pathToFileURL } from 'node:url';

const ledDoc = resolve(import.meta.dirname, '../../products/led-lamp/doc');
const require = createRequire(resolve(ledDoc, 'package.json'));
const history = await import(pathToFileURL(require.resolve('@takazudo/zudo-doc-history-server/git-history')));

test('migrated LED skill pages have history when their new path is absent at import', async () => {
  for (const slug of ['claude/skills', 'claude/skills/component-type-c-31-m-17']) {
    const source = resolve(ledDoc, 'src/content/docs', slug, 'index.mdx');
    const { entries } = await history.getDocHistoryAsync(source, slug);
    assert.ok(entries.length > 0, slug);
    assert.ok(entries.every(({ content }) => content.length > 0), slug);
  }
});
