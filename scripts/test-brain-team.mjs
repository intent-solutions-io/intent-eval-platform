// Tests for scripts/brain_team.mjs, the advisory team-mode Brain launcher.
//
// Nothing here contacts a real Brain or uses a real token. Every HTTP request
// goes to a stub server started in this file on the loopback interface.
//
// Two kinds of MCP server stand behind the launcher:
//   - the real plugin package, at the launcher's pinned version, unpacked only
//     after its sha512 matched the pin. These tests need the package: they use
//     BRAIN_PLUGIN_TARBALL when it names one, otherwise they fetch it with
//     `npm pack`, and they skip with a message when that fails (offline).
//   - a fake MCP server written by this file. Those tests always run.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import http from 'node:http';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import test, { after, before } from 'node:test';
import { fileURLToPath } from 'node:url';

import {
  Advisory,
  ALLOWED_TOOLS,
  COMMANDS,
  McpClient,
  PLUGIN,
  acquirePlugin,
  childEnvironment,
  readSettings,
  redactor,
  run,
} from './brain_team.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const LAUNCHER = join(HERE, 'brain_team.mjs');
const GATE = join(HERE, 'lesson_proposal.py');
const WIRE = join(HERE, 'wire-ci-secrets.sh');
const TOKEN = 'stub-token-0123456789-not-a-real-credential';
const TENANT = 'acme-test';
const CANARY = 'canary-value-that-must-not-leak';
const SHA = '0123456789abcdef0123456789abcdef01234567';
const ADMIN_PATH = /promote|transition|reject|polic|import|revoke|holds|memories/;

const scratch = mkdtempSync(join(tmpdir(), 'brain-team-test-'));
const patternFile = join(scratch, 'pattern.txt');
writeFileSync(patternFile, 'Acmecorp|Globex Labs');
process.env.BRAIN_TEST_CANARY = CANARY;

let pluginTarball;
let pluginEntry;
let pluginSkip = false;

before(async () => {
  const local = process.env.BRAIN_PLUGIN_TARBALL;
  if (local && existsSync(local)) {
    pluginTarball = local;
  } else {
    // npm fetches the pinned release into the scratch directory. Only a failed fetch skips:
    // a package that arrives with the wrong hash fails in acquirePlugin below.
    const packed = await new Promise((resolve) => {
      const child = spawn('npm', ['pack', `${PLUGIN.name}@${PLUGIN.version}`, '--pack-destination', scratch, '--silent', '--ignore-scripts'], {
        env: { PATH: process.env.PATH, HOME: scratch, npm_config_cache: join(scratch, 'npm-cache') },
        stdio: 'ignore',
        timeout: 60000,
      });
      child.on('error', () => resolve(false));
      child.on('close', (code) => resolve(code === 0));
    });
    pluginTarball = join(scratch, `${PLUGIN.name}-${PLUGIN.version}.tgz`);
    if (!packed || !existsSync(pluginTarball)) {
      pluginSkip = `the pinned plugin package (${PLUGIN.name}@${PLUGIN.version}) could not be fetched with npm pack, probably offline`;
      return;
    }
  }
  const unpacked = join(scratch, 'unpacked');
  mkdirSync(unpacked);
  // acquirePlugin refuses any package whose sha512 is not the pinned one.
  pluginEntry = await acquirePlugin({ PATH: process.env.PATH, BRAIN_PLUGIN_TARBALL: pluginTarball }, unpacked, 30000);
});

after(() => rmSync(scratch, { recursive: true, force: true }));

/**
 * A stub Brain API. Every request under /api/ is logged; `shape` chooses the
 * answers. Every Brain route is under /api/, so a request for any other path
 * comes from an unrelated local process probing a reused port: it gets a 404
 * and is not counted.
 */
async function stub(t, shape = {}) {
  const log = [];
  const sockets = new Set();
  const server = http.createServer((request, response) => {
    let body = '';
    request.on('data', (chunk) => (body += chunk));
    request.on('end', () => {
      const path = request.url.split('?')[0];
      if (!path.startsWith('/api/')) {
        response.writeHead(404);
        return response.end();
      }
      log.push({ method: request.method, path, body, authorization: request.headers.authorization ?? null });
      if (shape.hang?.includes(path)) return;
      const send = (status, value) => {
        response.writeHead(status, { 'content-type': 'application/json' });
        response.end(JSON.stringify(value));
      };
      if (path === '/api/health') return send(shape.healthStatus ?? 200, { status: 'healthy', version: '0.1.0' });
      if (path === '/api/auth/whoami') {
        if (shape.whoamiStatus) return send(shape.whoamiStatus, { error: 'no' });
        return send(200, shape.whoami ?? { actor: 'platform-ci', role: 'member', agent: true, tenants: [TENANT], tenant: TENANT });
      }
      if (path === '/api/search') {
        if (shape.searchStatus) return send(shape.searchStatus, { error: 'no' });
        return send(200, {
          hits: shape.hits ?? [
            { citation: `qmd://${TENANT}-curated/decisions/strict-consumers.md`, snippet: 'SNIPPET-BODY-TEXT', score: 0.8123, title: 'TITLE-TEXT' },
            { citation: 'qmd://kb/patterns/screen-first.md', snippet: 'SNIPPET-BODY-TEXT', score: 0.5 },
          ],
        });
      }
      if (path === '/api/candidates' && request.method === 'POST') {
        if (shape.candidatesStatus) return send(shape.candidatesStatus, { error: 'no' });
        return send(201, { intake: 'created' });
      }
      return send(404, { error: 'not found' });
    });
  });
  server.on('connection', (socket) => {
    sockets.add(socket);
    socket.on('close', () => sockets.delete(socket));
  });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  t.after(() => {
    for (const socket of sockets) socket.destroy();
    server.close();
  });
  return { url: `http://127.0.0.1:${server.address().port}`, log, paths: () => log.map((entry) => `${entry.method} ${entry.path}`) };
}

const settings = (url, extra = {}) => ({
  PATH: process.env.PATH,
  TEAMKB_API_URL: url,
  TEAMKB_API_TOKEN: TOKEN,
  TEAMKB_TENANT_ID: TENANT,
  BRAIN_TEAM_TIMEOUT_MS: '5000',
  BRAIN_TEST_CANARY: CANARY,
  ...extra,
});

/** Run the launcher as a separate process. Async, so the stub in this process can answer it. */
function cli(args, env) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, [LAUNCHER, ...args], { env, stdio: ['ignore', 'pipe', 'pipe'] });
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (chunk) => (stdout += chunk));
    child.stderr.on('data', (chunk) => (stderr += chunk));
    child.on('close', (code) => resolve({ code, stdout, stderr, all: stdout + stderr }));
  });
}

/** Run the launcher in this process, optionally against another MCP server script. */
async function inProcess(args, env, serverEntry) {
  const lines = [];
  const code = await run(args, { env, out: (line) => lines.push(line), serverEntry });
  return { code, lines, text: lines.join('\n') };
}

function assertNoSecrets(text, url) {
  assert.ok(!text.includes(TOKEN), 'the token must never be printed');
  assert.ok(!text.includes(url), 'the address must never be printed');
  assert.ok(!text.includes(new URL(url).host), 'the host must never be printed');
  assert.ok(!text.includes(CANARY), 'an unrelated parent variable must never be printed');
}

function lesson(overrides = {}) {
  return {
    title: 'Screen a query before it leaves the runner',
    repo: 'intent-eval-platform',
    commit: SHA,
    source_refs: ['#63', 'scripts/lesson_proposal.py'],
    file_paths: ['scripts/lesson_proposal.py'],
    subjects: [],
    problem: 'A query could carry private text to a remote service.',
    verified_cause: 'Nothing screened the query.',
    fix: 'Run the lesson text screens on the query first.',
    tests: 'A screened query never reaches the stub.',
    scope: 'The advisory Brain lane.',
    lesson: 'Screen text before it leaves the machine.',
    ...overrides,
  };
}

/** Write a spec and the proposal the real gate builds from it. */
async function gated(name, overrides) {
  const spec = join(scratch, `${name}.spec.json`);
  const proposal = join(scratch, `${name}.proposal.json`);
  writeFileSync(spec, JSON.stringify(lesson(overrides)));
  const built = await new Promise((resolve) => {
    const child = spawn('python3', [GATE, spec, '--partner-pattern-file', patternFile], { stdio: ['ignore', 'pipe', 'pipe'] });
    let stdout = '';
    child.stdout.on('data', (chunk) => (stdout += chunk));
    child.on('close', (code) => resolve({ code, stdout }));
  });
  assert.equal(built.code, 0, 'the gate accepts the fixture spec');
  writeFileSync(proposal, built.stdout);
  return { spec, proposal, expected: JSON.parse(built.stdout) };
}

const proposeArgs = (files) => ['propose', files.proposal, '--spec', files.spec, '--partner-pattern-file', patternFile];
const searchArgs = (query) => ['search', '--partner-pattern-file', patternFile, '--', query];

const TOOL = (name, properties = {}) => ({ name, description: name, inputSchema: { type: 'object', properties } });
const FAKE_TOOLS = [
  TOOL('brain_search', { query: {}, scope: {}, limit: {} }),
  TOOL('brain_status'),
  TOOL('brain_capture', { title: {}, content: {}, filePaths: {}, subjects: {} }),
  TOOL('brain_transition', { memoryId: {}, to: {} }),
  TOOL('brain_approve', { candidateId: {} }),
];

/** A fake MCP stdio server. It records its environment and every message it receives. */
function fakeServer(name, config = {}) {
  const dir = mkdtempSync(join(scratch, `${name}-`));
  const logFile = join(dir, 'log.jsonl');
  const script = join(dir, 'server.cjs');
  const full = { tools: FAKE_TOOLS, answers: {}, ...config };
  writeFileSync(
    script,
    `const fs = require('node:fs');
const config = ${JSON.stringify(full)};
const log = (entry) => fs.appendFileSync(${JSON.stringify(logFile)}, JSON.stringify(entry) + '\\n');
log({ started: true, env: Object.keys(process.env).sort(), home: process.env.HOME, canary: process.env.BRAIN_TEST_CANARY ?? null });
if (config.exitAtStart) process.exit(3);
const reply = (id, result) => process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id, result }) + '\\n');
let buffer = '';
process.stdin.on('data', (chunk) => {
  buffer += chunk;
  let end;
  while ((end = buffer.indexOf('\\n')) !== -1) {
    const line = buffer.slice(0, end);
    buffer = buffer.slice(end + 1);
    if (line.trim() === '') continue;
    const message = JSON.parse(line);
    log({ method: message.method, params: message.params ?? null });
    if (config.silent || message.id === undefined) continue;
    if (message.method === 'initialize') reply(message.id, { protocolVersion: '2024-11-05', capabilities: { tools: {} }, serverInfo: { name: 'fake', version: '0' } });
    else if (message.method === 'tools/list') reply(message.id, { tools: config.tools });
    else if (message.method === 'tools/call') {
      const answer = config.answers[message.params.name];
      reply(message.id, { content: [{ type: 'text', text: typeof answer === 'string' ? answer : JSON.stringify(answer ?? {}) }] });
    }
  }
});
`,
  );
  const entries = () => (existsSync(logFile) ? readFileSync(logFile, 'utf8').trim().split('\n').map((line) => JSON.parse(line)) : []);
  return { script, entries, calls: () => entries().filter((entry) => entry.method === 'tools/call').map((entry) => entry.params) };
}

// ── Settings, commands and the tool allowlist ───────────────────────────────

test('unconfigured: one skipped line, exit 0, missing settings named but no value shown', async (t) => {
  const brain = await stub(t);
  const none = await cli(['status'], { PATH: process.env.PATH });
  assert.equal(none.code, 0);
  assert.equal(none.stdout, 'brain-team: skipped: not configured (missing TEAMKB_API_URL, TEAMKB_API_TOKEN, TEAMKB_TENANT_ID)\n');
  for (const args of [['status'], searchArgs('anything'), ['propose', 'p.json', '--spec', 's.json']]) {
    const partial = await cli(args, { PATH: process.env.PATH, TEAMKB_API_URL: brain.url, TEAMKB_TENANT_ID: TENANT, TEAMKB_API_TOKEN: '${TEAMKB_API_TOKEN}' });
    assert.equal(partial.code, 0);
    assert.equal(partial.stdout, 'brain-team: skipped: not configured (missing TEAMKB_API_TOKEN)\n');
    assert.ok(!partial.all.includes(brain.url));
  }
  assert.deepEqual(brain.log, []);
});

test('an address with credentials, a query string or another scheme is not used', () => {
  for (const url of ['ftp://brain.example', 'http://user:pw@brain.example', 'http://brain.example/?x=1', 'not a url']) {
    assert.throws(() => readSettings({ TEAMKB_API_URL: url, TEAMKB_API_TOKEN: TOKEN, TEAMKB_TENANT_ID: TENANT }), (error) => error instanceof Advisory && error.kind === 'skipped' && !error.message.includes(url));
  }
});

test('there is no command for promotion, transition, approval, governance, policy or revocation', async (t) => {
  const brain = await stub(t);
  assert.deepEqual([...COMMANDS], ['status', 'search', 'propose']);
  assert.deepEqual([...ALLOWED_TOOLS], ['brain_status', 'brain_search', 'brain_capture']);
  for (const verb of ['promote', 'transition', 'approve', 'govern', 'policy', 'revoke', 'reject', 'call', 'brain_transition']) {
    const result = await cli([verb, 'x'], settings(brain.url));
    assert.equal(result.code, 2, verb);
    assert.match(result.stdout, /^brain-team: usage error: unknown command/);
  }
  const noSpec = await cli(['propose', 'p.json'], settings(brain.url));
  assert.equal(noSpec.code, 2);
  assert.deepEqual(brain.log, [], 'a refused command contacts nothing');
});

test('a tool outside the allowlist is refused before anything is written to the plugin', async (t) => {
  const fake = fakeServer('allowlist');
  const env = settings('http://127.0.0.1:9');
  const home = mkdtempSync(join(scratch, 'home-'));
  const client = McpClient.start(fake.script, childEnvironment(readSettings(env), home, env), home, 5000);
  t.after(() => client.close());
  await client.initialize();
  assert.ok(client.tools.has('brain_transition'), 'the fake offers an admin tool, as the real plugin does');
  for (const tool of ['brain_transition', 'brain_approve', 'brain_reject', 'brain_govern', 'brain_inbox', 'brain_audit_verify']) {
    await assert.rejects(client.callTool(tool, { memoryId: 'x', to: 'archived' }), (error) => error instanceof Advisory && error.kind === 'refused');
  }
  assert.deepEqual(fake.calls(), [], 'no tools/call reached the server');
});

// ── Availability: every failure is a skip, never a failed job ────────────────

test('unreachable Brain: skipped, exit 0, nothing printed about the address', async () => {
  const closed = await new Promise((resolve) => {
    const server = http.createServer().listen(0, '127.0.0.1', () => {
      const { port } = server.address();
      server.close(() => resolve(`http://127.0.0.1:${port}`));
    });
  });
  const result = await cli(searchArgs('strict schema consumers'), settings(closed));
  assert.equal(result.code, 0);
  assert.equal(result.stdout, 'brain-team: skipped: the Brain is unreachable\n');
  assertNoSecrets(result.all, closed);
});

test('a Brain that never answers: the identity probe times out and the run is skipped', async (t) => {
  const brain = await stub(t, { hang: ['/api/auth/whoami'] });
  const started = Date.now();
  const result = await cli(searchArgs('strict schema consumers'), settings(brain.url, { BRAIN_TEAM_TIMEOUT_MS: '400' }));
  assert.equal(result.code, 0);
  assert.equal(result.stdout, 'brain-team: skipped: the Brain did not answer the identity probe in time\n');
  assert.ok(Date.now() - started < 5000, 'the wait is bounded');
  assert.deepEqual(brain.paths(), ['GET /api/auth/whoami']);
});

test('HTTP 401, 403, 404 and 5xx on the identity probe: skipped, and no search or capture follows', async (t) => {
  for (const [status, expected] of [
    [401, /skipped: the Brain rejected the configured token \(HTTP 401\)/],
    [403, /skipped: the Brain rejected the configured token \(HTTP 403\)/],
    [404, /skipped: the Brain offers no identity probe \(HTTP 404\), so the token's role cannot be proven/],
    [500, /skipped: the Brain answered the identity probe with HTTP 500/],
    [503, /skipped: the Brain answered the identity probe with HTTP 503/],
  ]) {
    const brain = await stub(t, { whoamiStatus: status });
    const result = await cli(searchArgs('strict schema consumers'), settings(brain.url));
    assert.equal(result.code, 0, String(status));
    assert.match(result.stdout, expected);
    assert.deepEqual(brain.paths(), ['GET /api/auth/whoami']);
    assertNoSecrets(result.all, brain.url);
  }
});

// ── Least privilege ─────────────────────────────────────────────────────────

test('an admin token is refused loudly and never used for a search or a proposal', async (t) => {
  const files = await gated('admin');
  const brain = await stub(t, { whoami: { actor: 'someone', role: 'admin', agent: false, tenants: [TENANT], tenant: TENANT } });
  for (const args of [searchArgs('strict schema consumers'), proposeArgs(files)]) {
    const result = await cli(args, settings(brain.url, { GITHUB_ACTIONS: 'true' }));
    assert.equal(result.code, 0);
    assert.match(result.stdout, /^brain-team: refused: THE CONFIGURED TOKEN HAS ROLE "admin", NOT "member"\. An admin or unknown-role token must not be configured for CI/);
    assert.match(result.stderr, /^::warning title=Brain advisory refused::/);
    assertNoSecrets(result.all, brain.url);
  }
  assert.deepEqual(brain.paths(), ['GET /api/auth/whoami', 'GET /api/auth/whoami']);
});

test('an unknown or missing role is refused, and the server-supplied role text is not echoed', async (t) => {
  for (const role of ['owner', 'Member', '', null, undefined, 42, '<b>member</b>']) {
    const brain = await stub(t, { whoami: { actor: 'x', role, tenants: [TENANT], tenant: TENANT } });
    const result = await cli(searchArgs('strict schema consumers'), settings(brain.url));
    assert.equal(result.code, 0);
    assert.match(result.stdout, /refused: THE CONFIGURED TOKEN HAS ROLE "unknown", NOT "member"/);
    assert.deepEqual(brain.paths(), ['GET /api/auth/whoami']);
  }
});

test('a member token for another tenant, for several tenants or for no tenant is refused', async (t) => {
  const cases = [
    { tenants: ['other-team'], tenant: 'other-team' },
    { tenants: [TENANT, 'other-team'], tenant: null },
    { tenants: [], tenant: TENANT },
    { tenant: TENANT },
    { tenants: [TENANT], tenant: null },
  ];
  for (const scope of cases) {
    const brain = await stub(t, { whoami: { actor: 'platform-ci', role: 'member', ...scope } });
    const result = await cli(searchArgs('strict schema consumers'), settings(brain.url));
    assert.equal(result.code, 0);
    assert.match(result.stdout, /^brain-team: refused: the configured token is not bound to exactly the configured tenant/);
    assert.ok(!result.all.includes('other-team') && !result.all.includes(TENANT), 'no tenant name is printed');
    assert.deepEqual(brain.paths(), ['GET /api/auth/whoami']);
  }
});

// ── Screen before send ──────────────────────────────────────────────────────

test('a query that fails the lesson text screens never reaches the Brain, not even the identity probe', async (t) => {
  const brain = await stub(t);
  const cases = {
    'contains a partner name': 'what did Acmecorp ask for',
    'contains a GitHub token': `rotate ${'ghp_' + 'A1'.repeat(18)}`,
    'contains a local home path': `notes under /${'home'}/someone/plans`,
    'contains an IPv4 address': 'why is 10.1.2.3 slow',
    'contains a control character': 'strict\u001b[2Jschemas',
  };
  for (const [finding, query] of Object.entries(cases)) {
    const result = await cli(searchArgs(query), settings(brain.url));
    assert.equal(result.code, 0);
    assert.equal(result.stdout, `brain-team: refused: the query did not pass the text screens (${finding}); it never left this machine\n`);
    assert.ok(!result.all.includes(query), 'the refused query is not echoed');
  }
  const long = await cli(searchArgs('a'.repeat(501)), settings(brain.url));
  assert.match(long.stdout, /refused: the query is empty or longer than 500 characters/);
  assert.deepEqual(brain.log, []);
});

test('when the screen cannot run (no partner pattern), the query is not sent: fail closed', async (t) => {
  const brain = await stub(t);
  const empty = mkdtempSync(join(scratch, 'no-members-'));
  const result = await cli(['search', '--members-root', empty, '--', 'strict schema consumers'], settings(brain.url));
  assert.equal(result.code, 0);
  assert.match(result.stdout, /^brain-team: skipped: the text screen could not run .* nothing was sent \(fail closed\)/);
  assert.deepEqual(brain.log, []);
});

test('propose sends only what the gate reproduces from the spec: a changed file or a refused spec sends nothing', async (t) => {
  const brain = await stub(t);
  const good = await gated('tamper');
  const edited = join(scratch, 'edited.proposal.json');
  writeFileSync(edited, JSON.stringify({ ...good.expected, content: `${good.expected.content}\nAn unreviewed extra line.` }));
  const tampered = await cli(proposeArgs({ spec: good.spec, proposal: edited }), settings(brain.url));
  assert.equal(tampered.stdout, 'brain-team: refused: the proposal file is not what the lesson gate produces from this spec; nothing was sent\n');

  const extraKey = join(scratch, 'extra.proposal.json');
  writeFileSync(extraKey, JSON.stringify({ ...good.expected, category: 'decision' }));
  assert.match((await cli(proposeArgs({ spec: good.spec, proposal: extraKey }), settings(brain.url))).stdout, /refused: the proposal file is not what the lesson gate produces/);

  const badSpec = join(scratch, 'bad.spec.json');
  writeFileSync(badSpec, JSON.stringify(lesson({ lesson: 'Seen at Acmecorp.', file_paths: ['secrets.prod.yaml'] })));
  const refusedSpec = await cli(proposeArgs({ spec: badSpec, proposal: good.proposal }), settings(brain.url));
  assert.match(refusedSpec.stdout, /^brain-team: refused: the lesson gate refuses this spec \(2 finding\(s\)/);
  assert.ok(!refusedSpec.all.includes('Acmecorp') && !refusedSpec.all.includes('secrets.prod.yaml'), 'findings are counted, not echoed');

  const notJson = join(scratch, 'garbage.json');
  writeFileSync(notJson, 'not json');
  assert.match((await cli(proposeArgs({ spec: good.spec, proposal: notJson }), settings(brain.url))).stdout, /refused: the proposal file is not readable JSON/);
  assert.match((await cli(proposeArgs({ spec: notJson, proposal: good.proposal }), settings(brain.url))).stdout, /skipped: the lesson gate could not run on the spec/);
  assert.deepEqual(brain.log, [], 'none of these contacted the Brain');
});

// ── The launcher's MCP protocol, against a fake server (always runs) ─────────

test('fake server: search speaks initialize, tools/list and one brain_search call with a curated scope', async (t) => {
  const brain = await stub(t);
  const fake = fakeServer('search', {
    answers: { brain_search: { source: 'brain-api', count: 1, results: [{ citation: 'qmd://kb/decisions/a.md', snippet: 'SNIPPET-BODY-TEXT', score: 0.9, title: 'TITLE-TEXT' }] } },
  });
  const result = await inProcess(['search', '--limit', '3', '--partner-pattern-file', patternFile, '--', 'strict schema consumers'], settings(brain.url), fake.script);
  assert.equal(result.code, 0);
  assert.equal(result.lines[0], 'brain-team: ok: 1 citation(s) from the curated scope');
  assert.ok(result.lines.includes('1. `qmd://kb/decisions/a.md` (score 0.90)'));
  assert.ok(!result.text.includes('SNIPPET-BODY-TEXT') && !result.text.includes('TITLE-TEXT'), 'titles and snippets are withheld');
  assert.deepEqual(fake.entries().filter((entry) => entry.method).map((entry) => entry.method), ['initialize', 'notifications/initialized', 'tools/list', 'tools/call']);
  assert.deepEqual(fake.calls(), [{ name: 'brain_search', arguments: { query: 'strict schema consumers', scope: 'curated', limit: 3 } }]);
  assert.deepEqual(brain.paths(), ['GET /api/auth/whoami'], 'identity is proven before the plugin is started');
});

test('fake server: the plugin process sees PATH, a temporary HOME and the three settings, and nothing else', async (t) => {
  const brain = await stub(t);
  const fake = fakeServer('environment', { answers: { brain_status: { mode: 'team', healthy: true, version: '0.1.0', apiUrl: brain.url } } });
  assert.equal(process.env.BRAIN_TEST_CANARY, CANARY, 'the canary is in this process');
  const result = await inProcess(['status'], { ...process.env, ...settings(brain.url), SECOND_CANARY: CANARY }, fake.script);
  assert.equal(result.text, 'brain-team: ok: the Brain is healthy (API version 0.1.0)');
  const [started] = fake.entries();
  assert.deepEqual(started.env, ['HOME', 'PATH', 'TEAMKB_API_TOKEN', 'TEAMKB_API_URL', 'TEAMKB_TENANT_ID']);
  assert.equal(started.canary, null);
  assert.notEqual(started.home, process.env.HOME);
  assert.ok(started.home.startsWith(tmpdir()), 'HOME is under the temporary directory');
  assert.ok(!existsSync(started.home), 'the temporary HOME is removed when the run ends');
  assertNoSecrets(result.text, brain.url);
});

test('childEnvironment builds the five variables from scratch', () => {
  const parent = { PATH: '/usr/bin', HOME: '/parent-home', GITHUB_TOKEN: 'x', NODE_OPTIONS: '--require ./x', TEAMKB_ORIGIN_SECRET: 'y', TEAMKB_OUTBOX_DIR: '/elsewhere' };
  const env = childEnvironment({ url: 'http://brain.example', token: TOKEN, tenant: TENANT }, '/tmp/h', parent);
  assert.deepEqual(env, { PATH: '/usr/bin', HOME: '/tmp/h', TEAMKB_API_URL: 'http://brain.example', TEAMKB_API_TOKEN: TOKEN, TEAMKB_TENANT_ID: TENANT });
});

test('fake server: propose calls brain_capture with exactly the arguments the gate printed', async (t) => {
  const brain = await stub(t);
  const files = await gated('exact', { subjects: ['iep.brain-lane'] });
  const fake = fakeServer('capture', { answers: { brain_capture: { ok: true, candidateId: '1a3b1218-edc8-572b-a44a-4e92f3c4a69d', intake: 'created' } } });
  const result = await inProcess(proposeArgs(files), settings(brain.url), fake.script);
  assert.equal(result.text, 'brain-team: ok: the proposal reached the review inbox (intake created; candidate 1a3b1218-edc8-572b-a44a-4e92f3c4a69d). It is a proposal: only the server can promote it.');
  assert.deepEqual(fake.calls(), [{ name: 'brain_capture', arguments: files.expected }]);
  assert.deepEqual(Object.keys(files.expected).sort(), ['content', 'filePaths', 'subjects', 'title']);
  assert.deepEqual(files.expected.subjects, ['iep.brain-lane']);
});

test('fake server: a queued or declined capture is reported as not delivered and not queued for later', async (t) => {
  const brain = await stub(t);
  const files = await gated('queued');
  for (const [answer, expected] of [
    [{ ok: true, queued: true, candidateId: 'x', message: 'Queued to the durable outbox' }, /^brain-team: not delivered: the Brain did not accept the proposal\. Treat it as not delivered\. Nothing is queued for a retry: the plugin keeps its outbox under a temporary home that is deleted with this run/],
    [{ ok: false, status: 422, error: 'the brain declined it: reason text' }, /^brain-team: not delivered: the Brain declined the proposal \(HTTP 422\)\. Treat it as not delivered/],
    [{ ok: false, queued: false }, /^brain-team: not delivered: the Brain declined the proposal\./],
  ]) {
    const fake = fakeServer('not-delivered', { answers: { brain_capture: answer } });
    const result = await inProcess(proposeArgs(files), settings(brain.url), fake.script);
    assert.equal(result.code, 0);
    assert.match(result.text, expected);
    assert.ok(!result.text.includes('reason text'), 'server detail is not echoed');
  }
});

test('fake server: a plugin that hangs, exits, lacks the tool or answers nonsense is a skip', async (t) => {
  const brain = await stub(t);
  const files = await gated('broken');
  const fast = settings(brain.url, { BRAIN_TEAM_TIMEOUT_MS: '400' });
  const silent = await inProcess(['status'], fast, fakeServer('silent', { silent: true }).script);
  assert.deepEqual([silent.code, silent.text], [0, 'brain-team: skipped: timed out waiting for the plugin (initialize)']);
  const dead = await inProcess(['status'], fast, fakeServer('dead', { exitAtStart: true }).script);
  assert.deepEqual([dead.code, dead.text], [0, 'brain-team: skipped: the plugin stopped before it answered']);
  const missing = await inProcess(['status'], fast, join(scratch, 'no-such-server.cjs'));
  assert.deepEqual([missing.code, missing.text], [0, 'brain-team: skipped: the plugin stopped before it answered']);
  const noTool = await inProcess(['status'], fast, fakeServer('no-tool', { tools: [TOOL('brain_search')] }).script);
  assert.equal(noTool.text, 'brain-team: skipped: the plugin does not offer brain_status');
  const nonsense = await inProcess(['status'], fast, fakeServer('nonsense', { answers: { brain_status: 'not json' } }).script);
  assert.equal(nonsense.text, 'brain-team: skipped: the plugin gave an unreadable answer to brain_status');
  const local = await inProcess(['status'], fast, fakeServer('local-mode', { answers: { brain_status: { mode: 'local', healthy: true } } }).script);
  assert.match(local.text, /^brain-team: refused: the plugin did not start in team mode/);
  const unhealthy = await inProcess(['status'], fast, fakeServer('unhealthy', { answers: { brain_status: { mode: 'team', healthy: false, apiUrl: brain.url, error: `could not reach ${brain.url}` } } }).script);
  assert.equal(unhealthy.text, 'brain-team: skipped: the Brain is unreachable or reports itself unhealthy');
  const stalled = await inProcess(proposeArgs(files), fast, fakeServer('stalled', { silent: true }).script);
  assert.match(stalled.text, /^brain-team: skipped: timed out waiting for the plugin \(initialize\)\. Treat it as not delivered\. Nothing is queued for a retry/);
});

test('fake server: a citation that fails the output screen or is malformed is withheld', async (t) => {
  const brain = await stub(t);
  const fake = fakeServer('output-screen', {
    answers: {
      brain_search: {
        results: [
          { citation: 'qmd://kb/ok.md', score: 0.7 },
          { citation: 'qmd://kb/acmecorp-renewal.md', score: 0.6 },
          { citation: 'qmd://kb/host-10.1.2.3.md', score: 0.5 },
          { citation: 'qmd://kb/a`b.md\n## injected heading', score: 0.4 },
          { citation: 'https://example.com/not-a-citation', score: 0.3 },
          { snippet: 'no citation at all' },
        ],
      },
    },
  });
  const result = await inProcess(searchArgs('strict schema consumers'), settings(brain.url), fake.script);
  assert.equal(result.lines[0], 'brain-team: ok: 1 citation(s) from the curated scope, 4 withheld by the output screen');
  assert.ok(result.lines.includes('1. `qmd://kb/ok.md` (score 0.70)'));
  for (const hidden of ['acmecorp', '10.1.2.3', 'injected', 'example.com']) assert.ok(!result.text.includes(hidden), hidden);
});

test('output is redacted: the address, the token and the tenant never appear even if the plugin returns them', async (t) => {
  const brain = await stub(t);
  const fake = fakeServer('redaction', { answers: { brain_search: { results: [{ citation: `qmd://${TENANT}/x.md`, score: 1 }] } } });
  const result = await inProcess(searchArgs('strict schema consumers'), settings(brain.url), fake.script);
  assert.ok(result.lines.includes('1. `qmd://<tenant>/x.md` (score 1.00)'));
  const redact = redactor(readSettings(settings(brain.url)));
  assert.equal(redact(`${brain.url}/api Bearer ${TOKEN} for ${TENANT}`), '<brain>/api Bearer <token> for <tenant>');
});

test('a plugin package that does not match the pinned integrity is refused and not run', async (t) => {
  const brain = await stub(t);
  const bogus = join(scratch, 'bogus.tgz');
  writeFileSync(bogus, 'this is not the pinned package');
  const result = await cli(['status'], settings(brain.url, { BRAIN_PLUGIN_TARBALL: bogus }));
  assert.equal(result.code, 0);
  assert.equal(result.stdout, `brain-team: refused: the plugin package does not match the pinned integrity of ${PLUGIN.name}@${PLUGIN.version}; it was not run\n`);
  assert.deepEqual(brain.log, []);
  const absent = await cli(['status'], settings(brain.url, { BRAIN_PLUGIN_TARBALL: join(scratch, 'absent.tgz') }));
  assert.equal(absent.stdout, 'brain-team: skipped: the plugin tarball named by BRAIN_PLUGIN_TARBALL cannot be read\n');
});

// ── The real plugin, pinned and integrity-checked, against the stub ─────────

const real = (name, body) =>
  test(`real plugin: ${name}`, async (t) => {
    if (pluginSkip) return t.skip(pluginSkip);
    await body(t);
  });

real('status reports health and prints neither the address nor the token', async (t) => {
  const brain = await stub(t);
  const result = await cli(['status'], settings(brain.url, { BRAIN_PLUGIN_TARBALL: pluginTarball }));
  assert.deepEqual([result.code, result.stdout, result.stderr], [0, 'brain-team: ok: the Brain is healthy (API version 0.1.0)\n', '']);
  assert.deepEqual(brain.paths(), ['GET /api/health']);
  const down = await stub(t, { healthStatus: 503 });
  assert.equal((await cli(['status'], settings(down.url, { BRAIN_PLUGIN_TARBALL: pluginTarball }))).stdout, 'brain-team: skipped: the Brain is unreachable or reports itself unhealthy\n');
});

real('a member search returns citations as Markdown, sent with the tenant and a curated scope', async (t) => {
  const brain = await stub(t);
  const result = await cli(searchArgs('strict schema consumers'), settings(brain.url, { BRAIN_PLUGIN_TARBALL: pluginTarball }));
  assert.equal(result.code, 0);
  assert.equal(
    result.stdout,
    [
      'brain-team: ok: 2 citation(s) from the curated scope',
      '',
      '### Brain citations (advisory)',
      '',
      '1. `qmd://<tenant>-curated/decisions/strict-consumers.md` (score 0.81)',
      '2. `qmd://kb/patterns/screen-first.md` (score 0.50)',
      '',
      'Titles and snippets are withheld because this output may land in a public log. Resolve a citation with your own Brain access.',
      '',
    ].join('\n'),
  );
  assertNoSecrets(result.all, brain.url);
  assert.deepEqual(brain.paths(), ['GET /api/auth/whoami', 'POST /api/search']);
  const sent = JSON.parse(brain.log[1].body);
  assert.deepEqual([sent.query, sent.scope, sent.tenantId, sent.pagination.pageSize], ['strict schema consumers', 'curated', TENANT, 5]);
  assert.equal(brain.log[1].authorization, `Bearer ${TOKEN}`);
});

real('a search the Brain answers with 5xx, or never answers, is skipped', async (t) => {
  const failing = await stub(t, { searchStatus: 500 });
  const failed = await cli(searchArgs('strict schema consumers'), settings(failing.url, { BRAIN_PLUGIN_TARBALL: pluginTarball }));
  assert.deepEqual([failed.code, failed.stdout], [0, 'brain-team: skipped: the Brain did not answer the search (HTTP 500)\n']);
  const hanging = await stub(t, { hang: ['/api/search'] });
  const hung = await cli(searchArgs('strict schema consumers'), settings(hanging.url, { BRAIN_PLUGIN_TARBALL: pluginTarball, BRAIN_TEAM_TIMEOUT_MS: '1500' }));
  assert.deepEqual([hung.code, hung.stdout], [0, 'brain-team: skipped: timed out waiting for the plugin (tools/call)\n']);
});

real('a member proposal reaches the inbox as a candidate, and no promotion or transition call is ever made', async (t) => {
  const brain = await stub(t);
  const files = await gated('real-propose');
  const result = await cli(proposeArgs(files), settings(brain.url, { BRAIN_PLUGIN_TARBALL: pluginTarball }));
  assert.equal(result.code, 0);
  assert.match(result.stdout, /^brain-team: ok: the proposal reached the review inbox \(intake created; candidate [0-9a-f-]{36}\)\. It is a proposal: only the server can promote it\.\n$/);
  assertNoSecrets(result.all, brain.url);
  assert.deepEqual(brain.paths(), ['GET /api/auth/whoami', 'POST /api/candidates']);
  const candidate = JSON.parse(brain.log[1].body);
  assert.equal(candidate.status, 'inbox');
  assert.equal(candidate.tenantId, TENANT);
  assert.equal(candidate.title, files.expected.title);
  assert.equal(candidate.content, files.expected.content);
  assert.deepEqual(candidate.metadata.filePaths, files.expected.filePaths);
  for (const entry of brain.log) assert.doesNotMatch(entry.path, ADMIN_PATH);
});

real('a proposal the Brain fails or never answers is reported as not delivered and is not left in a vanishing outbox', async (t) => {
  const files = await gated('real-fail');
  const failing = await stub(t, { candidatesStatus: 503 });
  const failed = await cli(proposeArgs(files), settings(failing.url, { BRAIN_PLUGIN_TARBALL: pluginTarball }));
  assert.equal(failed.code, 0);
  assert.equal(
    failed.stdout,
    'brain-team: not delivered: the Brain did not accept the proposal. Treat it as not delivered. Nothing is queued for a retry: the plugin keeps its outbox under a temporary home that is deleted with this run. Run propose again when the Brain is reachable; repeating the same proposal is idempotent.\n',
  );
  const declined = await stub(t, { candidatesStatus: 422 });
  assert.match((await cli(proposeArgs(files), settings(declined.url, { BRAIN_PLUGIN_TARBALL: pluginTarball }))).stdout, /^brain-team: not delivered: the Brain declined the proposal \(HTTP 422\)/);
  const hanging = await stub(t, { hang: ['/api/candidates'] });
  const hung = await cli(proposeArgs(files), settings(hanging.url, { BRAIN_PLUGIN_TARBALL: pluginTarball, BRAIN_TEAM_TIMEOUT_MS: '1500' }));
  assert.match(hung.stdout, /^brain-team: skipped: timed out waiting for the plugin \(tools\/call\)\. Treat it as not delivered\. Nothing is queued for a retry/);
  for (const brain of [failing, declined, hanging]) for (const entry of brain.log) assert.doesNotMatch(entry.path, ADMIN_PATH);
});

real('subjects the pinned plugin would silently drop are not sent', async (t) => {
  const brain = await stub(t);
  const files = await gated('real-subjects', { subjects: ['iep.brain-lane'] });
  const result = await cli(proposeArgs(files), settings(brain.url, { BRAIN_PLUGIN_TARBALL: pluginTarball }));
  assert.equal(result.code, 0);
  assert.match(result.stdout, /^brain-team: not delivered: the pinned plugin \(governed-second-brain@1\.2\.0\) does not accept subjects on brain_capture/);
  assert.deepEqual(brain.paths(), ['GET /api/auth/whoami'], 'nothing was posted');
});

real('the plugin process cannot see any other variable of the parent', async (t) => {
  const brain = await stub(t);
  const seen = join(scratch, 'real-plugin-env.json');
  const wrapper = join(scratch, 'env-wrapper.cjs');
  // The wrapper IS the plugin process: it records its environment, then loads the plugin's own bundle.
  writeFileSync(
    wrapper,
    `require('node:fs').writeFileSync(${JSON.stringify(seen)}, JSON.stringify(process.env));\nrequire(${JSON.stringify(join(dirname(pluginEntry), 'governed-brain.cjs'))});\n`,
  );
  const result = await inProcess(['status'], { ...process.env, ...settings(brain.url), GITHUB_TOKEN: CANARY, NODE_AUTH_TOKEN: CANARY }, wrapper);
  assert.equal(result.text, 'brain-team: ok: the Brain is healthy (API version 0.1.0)');
  const env = JSON.parse(readFileSync(seen, 'utf8'));
  assert.deepEqual(Object.keys(env).sort(), ['HOME', 'PATH', 'TEAMKB_API_TOKEN', 'TEAMKB_API_URL', 'TEAMKB_TENANT_ID']);
  assert.ok(!JSON.stringify(env).includes(CANARY), 'the canary is not visible to the plugin');
  assert.ok(env.HOME.startsWith(tmpdir()) && !existsSync(env.HOME));
});

// ── scripts/wire-ci-secrets.sh brain ────────────────────────────────────────

function wire(mode, values, branches = 'main') {
  const bin = mkdtempSync(join(scratch, 'bin-'));
  const calls = join(bin, 'gh-calls.jsonl');
  writeFileSync(
    join(bin, 'sops'),
    `#!/usr/bin/env node
const values = ${JSON.stringify(values)};
const name = (process.argv.join(' ').match(/\\["([A-Z_]+)"\\]/) ?? [])[1];
if (!(name in values)) process.exit(1);
process.stdout.write(values[name] + '\\n');
`,
    { mode: 0o755 },
  );
  writeFileSync(
    join(bin, 'gh'),
    `#!/usr/bin/env node
const argv = process.argv.slice(2);
if (argv[0] === 'api') {
  // The script asks which branches the environment admits; answer as the --jq filter would.
  if (!argv[1].endsWith('/environments/brain-advisory/deployment-branch-policies')) process.exit(1);
  process.stdout.write(${JSON.stringify(branches)} + '\\n');
} else {
  let input = '';
  process.stdin.on('data', (chunk) => (input += chunk));
  process.stdin.on('end', () => require('node:fs').appendFileSync(${JSON.stringify(calls)}, JSON.stringify({ argv, input }) + '\\n'));
}
`,
    { mode: 0o755 },
  );
  return new Promise((resolve) => {
    const child = spawn('bash', [WIRE, ...(mode ? [mode] : [])], { env: { PATH: `${bin}:${process.env.PATH}` }, stdio: ['ignore', 'pipe', 'pipe'] });
    let output = '';
    child.stdout.on('data', (chunk) => (output += chunk));
    child.stderr.on('data', (chunk) => (output += chunk));
    child.on('close', (code) => resolve({ code, output, calls: existsSync(calls) ? readFileSync(calls, 'utf8').trim().split('\n').map((line) => JSON.parse(line)) : [] }));
  });
}

test('wire-ci-secrets.sh brain pipes the three settings to the main-only environment and prints no value', async () => {
  const values = { TEAMKB_API_URL: 'http://brain.example:1', TEAMKB_API_TOKEN: TOKEN, TEAMKB_TENANT_ID: TENANT };
  const result = await wire('brain', values);
  assert.equal(result.code, 0, result.output);
  assert.deepEqual(
    result.calls,
    Object.entries(values).map(([name, value]) => ({ argv: ['secret', 'set', name, '--repo', 'intent-solutions-io/intent-eval-platform', '--env', 'brain-advisory'], input: value })),
  );
  for (const value of Object.values(values)) assert.ok(!result.output.includes(value), 'no value is printed');
  assert.match(result.output, /TS_OIDC_CLIENT_ID TS_AUDIENCE not set/);

  const withNetwork = await wire('brain', { ...values, TS_OIDC_CLIENT_ID: 'client-id', TS_AUDIENCE: 'audience' });
  assert.deepEqual(withNetwork.calls.map((call) => call.argv[2]), ['TEAMKB_API_URL', 'TEAMKB_API_TOKEN', 'TEAMKB_TENANT_ID', 'TS_OIDC_CLIENT_ID', 'TS_AUDIENCE']);
});

test('wire-ci-secrets.sh brain wires nothing from a half-filled file, and the default mode is unchanged', async () => {
  const placeholder = await wire('brain', { TEAMKB_API_URL: 'http://brain.example:1', TEAMKB_API_TOKEN: 'REPLACE_ME', TEAMKB_TENANT_ID: TENANT });
  assert.deepEqual([placeholder.code, placeholder.calls], [1, []]);
  assert.match(placeholder.output, /TEAMKB_API_TOKEN is missing or still a placeholder/);
  const missing = await wire('brain', { TEAMKB_API_URL: 'http://brain.example:1', TEAMKB_API_TOKEN: TOKEN });
  assert.deepEqual([missing.code, missing.calls], [1, []]);
  const oneNetworkValue = await wire('brain', { TEAMKB_API_URL: 'u', TEAMKB_API_TOKEN: TOKEN, TEAMKB_TENANT_ID: TENANT, TS_AUDIENCE: 'audience' });
  assert.deepEqual([oneNetworkValue.code, oneNetworkValue.calls], [1, []]);
  assert.equal((await wire('other', {})).code, 2);

  // The environment must admit main and nothing else, or no secret is set.
  const full = { TEAMKB_API_URL: 'u', TEAMKB_API_TOKEN: TOKEN, TEAMKB_TENANT_ID: TENANT };
  for (const branches of ['', 'main,release', 'feature']) {
    const open = await wire('brain', full, branches);
    assert.deepEqual([open.code, open.calls], [1, []], `branches: "${branches}"`);
    assert.match(open.output, /must admit the main branch and nothing else/);
  }

  const dispatch = await wire(undefined, { UMBRELLA_DISPATCH_TOKEN: 'dispatch-value', TEAMKB_API_TOKEN: TOKEN });
  assert.equal(dispatch.code, 0, dispatch.output);
  assert.equal(dispatch.calls.length, 5);
  assert.ok(dispatch.calls.every((call) => call.argv[2] === 'UMBRELLA_DISPATCH_TOKEN' && call.input === 'dispatch-value'));
  assert.ok(!dispatch.output.includes('dispatch-value'));
});
