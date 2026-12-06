import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { delimiter, join } from 'node:path';
import test from 'node:test';

test('publish a complete deterministic changelog or preserve the previous bytes', (t) => {
  const root = mkdtempSync(join(tmpdir(), 'aggregate-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  mkdirSync(join(root, 'scripts'));
  const script = join(root, 'scripts/aggregate-changelog.mjs');
  copyFileSync(new URL('./aggregate-changelog.mjs', import.meta.url), script);
  const change = join(root, 'CHANGELOG.md');
  const manifest = join(root, 'ecosystem.json');
  const original = 'intro\n<!-- AUTO:BEGIN -->\nprevious\n<!-- AUTO:END -->\nfooter\n';
  const repo = { name: 'one', gh: 'test/one' };
  const inventory = { repos: [repo, { name: 'two', gh: 'test/two' }], excluded: [] };
  writeFileSync(change, original);
  writeFileSync(manifest, JSON.stringify(inventory));
  writeFileSync(join(root, 'gh'), `#!/usr/bin/env node
const [api, path, paginate, slurp] = process.argv.slice(2);
if (api !== 'api' || paginate !== '--paginate' || slurp !== '--slurp') process.exit(2);
if (path === 'repos/test/one/releases') {
  console.log(JSON.stringify([[{draft:false, published_at:'2026-10-11T00:00:00Z', tag_name:'v2', name:'Fix $& rendering', html_url:'https://github.com/test/one/releases/tag/v2'}], [{draft:true}]]));
} else if (process.env.RESPONSE === 'failure') process.exit(1);
else console.log(process.env.RESPONSE);
`, { mode: 0o755 });
  const registry = join(root, 'registry.mjs');
  writeFileSync(registry, `globalThis.fetch = async (url) => {
    if (url !== 'https://registry.npmjs.org/%40intentsolutions%2Fsample') throw Error('unexpected URL');
    return { ok: !!process.env.PACK, status: process.env.PACK ? 200 : 404,
      json: async () => JSON.parse(process.env.PACK) };
  };`);
  const run = (response, pack = '') => execFileSync(process.execPath, ['--import', registry, script], {
    env: { ...process.env, PATH: root + delimiter + process.env.PATH, RESPONSE: response, PACK: pack },
    stdio: 'pipe', encoding: 'utf8',
  }).trim();
  const malformedDates = ['2026-99-99T', '2026-02-30T00:00:00Z', '2026-12-02T24:00:00Z'].map(
    (published_at) => JSON.stringify([[{ draft: false, published_at, tag_name: 'v1',
      html_url: 'https://github.com/test/two/releases/tag/v1' }]]),
  );
  for (const response of ['failure', '', '{}', '[]', '[[{}]]', ...malformedDates]) {
    assert.throws(() => run(response));
    assert.equal(readFileSync(change, 'utf8'), original);
  }
  assert.equal(run('[[]]'), 'changed');
  const complete = readFileSync(change, 'utf8');
  assert.match(complete, /Fix \$& rendering/);
  assert.match(complete, /No published releases.*two/);
  assert.equal(run('[[]]'), 'no-change');
  for (const invalid of [{}, { repos: [], excluded: [] }, { ...inventory, excluded: [repo] },
    { ...inventory, repos: [repo, repo] }]) {
    writeFileSync(manifest, JSON.stringify(invalid));
    assert.throws(() => run('[[]]'));
    assert.equal(readFileSync(change, 'utf8'), complete);
  }
  const name = '@intentsolutions/sample';
  writeFileSync(manifest, JSON.stringify({ ...inventory, repos: [{ ...repo, npm_packages: [name] }] }));
  for (const invalid of ['', 'null', '{}', JSON.stringify({ name, versions: {} }),
    JSON.stringify({ name, versions: { '2.3.0': { name, version: '2.3.0' } }, time: {} })]) {
    assert.throws(() => run('[[]]', invalid));
    assert.equal(readFileSync(change, 'utf8'), complete);
  }
  for (const config of [{ npm_packages: null }, { npm_packages: [] }, { package: false },
    { package: '' }, { package: null }, { version_source: 'npm' }]) {
    writeFileSync(manifest, JSON.stringify({ ...inventory, repos: [{ ...repo, ...config }] }));
    assert.throws(() => run('[[]]'));
    assert.equal(readFileSync(change, 'utf8'), complete);
  }
  writeFileSync(manifest, JSON.stringify({ ...inventory, repos: [{ ...repo, npm_packages: [name] }] }));
  for (const version of ['01.2.3', '1.2.3-foo..bar', '1.2.3-01']) {
    const invalid = { name, versions: { [version]: { name, version } },
      time: { [version]: '2026-12-06T06:21:54.554Z' } };
    assert.throws(() => run('[[]]', JSON.stringify(invalid)));
    assert.equal(readFileSync(change, 'utf8'), complete);
  }
  const pack = JSON.stringify({ name, versions: { '2.3.0': { name, version: '2.3.0' } },
    time: { modified: '2026-12-07T00:00:00Z', '2.3.0': '2026-12-06T06:21:54.554Z' } });
  assert.equal(run('[[]]', pack), 'changed');
  assert.match(readFileSync(change, 'utf8'), /### 2026-12-06\n\n- \*\*@intentsolutions\/sample \[2\.3\.0\]/);
  assert.equal(run('[[]]', pack), 'no-change');

});
