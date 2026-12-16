#!/usr/bin/env node
/**
 * Advisory team-mode Brain launcher for CI and off-box agents.
 *
 * It drives the pinned `governed-second-brain` plugin over MCP stdio. It never
 * posts a capture itself: the plugin owns capture shaping, provenance and the
 * outbox. The launcher adds the rules a shared runner needs:
 *
 *   - Advisory. Not configured, unreachable, timed out, HTTP 5xx or a plugin
 *     that will not start all print one "skipped" line and exit 0.
 *   - Least privilege. Before a search or a proposal it asks the Brain who the
 *     token is (GET /api/auth/whoami, read-only) and refuses any token that is
 *     not a member bound to exactly the configured tenant.
 *   - No promotion path. Three commands, three tools. Nothing else is callable.
 *   - Screen before send. A query passes the lesson text screens; a proposal is
 *     sent only if re-running the lesson gate on its spec reproduces it.
 *   - Nothing secret is printed, and the plugin sees only PATH, a temporary
 *     HOME and the three TEAMKB_* settings.
 *
 * Usage:
 *   node scripts/brain_team.mjs status
 *   node scripts/brain_team.mjs search [--limit N] [--] <query>
 *   node scripts/brain_team.mjs propose <proposal.json> --spec <spec.json> [--verify-tracked]
 *   Gate options for search and propose: [--members-root DIR] [--partner-pattern-file FILE]
 *
 * Settings (environment): TEAMKB_API_URL, TEAMKB_API_TOKEN, TEAMKB_TENANT_ID.
 * Optional: BRAIN_TEAM_TIMEOUT_MS (per network wait, default 15000) and
 * BRAIN_PLUGIN_TARBALL (a pre-fetched plugin tarball; still integrity-checked).
 *
 * Every run prints "brain-team: <outcome>: <detail>" where the outcome is ok,
 * skipped, refused or not delivered. Exit 0 for all of them; 2 for a usage error.
 */
import { execFile, spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { isDeepStrictEqual } from 'node:util';

/** The plugin release this launcher runs. Bump both fields together, in a reviewed change. */
export const PLUGIN = Object.freeze({
  name: 'governed-second-brain',
  version: '1.2.0',
  tarball: 'https://registry.npmjs.org/governed-second-brain/-/governed-second-brain-1.2.0.tgz',
  integrity: 'sha512-VLfiR2680697f85DqsaafOp147/EDWYAlJrWboWGtz9xqeyTwBKOmBdXr7IOGTre69qtLQeSFo98P11Am9Mnwg==',
});

/** The only MCP tools this launcher will call. There is no promote, transition or review tool here. */
export const ALLOWED_TOOLS = Object.freeze(['brain_status', 'brain_search', 'brain_capture']);
export const COMMANDS = Object.freeze(['status', 'search', 'propose']);
export const SETTINGS = Object.freeze(['TEAMKB_API_URL', 'TEAMKB_API_TOKEN', 'TEAMKB_TENANT_ID']);

const GATE = join(dirname(fileURLToPath(import.meta.url)), 'lesson_proposal.py');
const CAPTURE_KEYS = ['content', 'filePaths', 'subjects', 'title'];
const DEFAULT_TIMEOUT_MS = 15000;
const GATE_TIMEOUT_MS = 30000;
const MAX_QUERY = 500;
const MAX_LIMIT = 10;
const NOT_QUEUED =
  'Treat it as not delivered. Nothing is queued for a retry: the plugin keeps its outbox under a temporary ' +
  'home that is deleted with this run. Run propose again when the Brain is reachable; repeating the same proposal is idempotent.';

/** An outcome that ends the run without failing it. */
export class Advisory extends Error {
  constructor(kind, message) {
    super(message);
    this.kind = kind;
  }
}

/** A caller mistake: unknown command, missing argument. The only non-zero exit. */
export class UsageError extends Error {}

const skipped = (message) => new Advisory('skipped', message);
const refused = (message) => new Advisory('refused', message);

function isSet(value) {
  const text = typeof value === 'string' ? value.trim() : '';
  return text !== '' && !text.startsWith('${');
}

/** The three settings, or a skip that names the missing ones (names only). */
export function readSettings(env) {
  const missing = SETTINGS.filter((name) => !isSet(env[name]));
  if (missing.length > 0) throw skipped(`not configured (missing ${missing.join(', ')})`);
  const [url, token, tenant] = SETTINGS.map((name) => env[name].trim());
  let parsed;
  try {
    parsed = new URL(url);
  } catch {
    parsed = undefined;
  }
  if (!parsed || !/^https?:$/.test(parsed.protocol) || parsed.username || parsed.password || parsed.search || parsed.hash) {
    throw skipped('TEAMKB_API_URL is not a plain http(s) base address');
  }
  return { url: url.replace(/\/+$/, ''), token, tenant, host: parsed.host, hostname: parsed.hostname };
}

/** Exactly what the plugin process may see. Nothing is inherited from the parent. */
export function childEnvironment(settings, home, parentEnv) {
  return {
    PATH: parentEnv.PATH || '/usr/local/bin:/usr/bin:/bin',
    HOME: home,
    TEAMKB_API_URL: settings.url,
    TEAMKB_API_TOKEN: settings.token,
    TEAMKB_TENANT_ID: settings.tenant,
  };
}

/** Replace the address, token and tenant wherever they would appear in output. */
export function redactor(settings) {
  const pairs = settings
    ? [
        [settings.token, '<token>'],
        [settings.url, '<brain>'],
        [settings.host, '<brain>'],
        [settings.hostname, '<brain>'],
        [settings.tenant, '<tenant>'],
      ].filter(([value]) => typeof value === 'string' && value.length > 0)
    : [];
  return (text) => pairs.reduce((line, [value, label]) => line.split(value).join(label), String(text));
}

export function timeoutFrom(env) {
  const value = Number.parseInt(env.BRAIN_TEAM_TIMEOUT_MS ?? '', 10);
  return Number.isFinite(value) ? Math.min(Math.max(value, 100), 60000) : DEFAULT_TIMEOUT_MS;
}

/** Run the lesson gate with nothing but PATH: it needs no setting and must not see the token. */
function runGate(args, input, parentEnv) {
  return new Promise((resolve) => {
    const child = execFile(
      'python3',
      [GATE, ...args],
      { env: { PATH: parentEnv.PATH || '/usr/local/bin:/usr/bin:/bin', LANG: 'C.UTF-8' }, timeout: GATE_TIMEOUT_MS, maxBuffer: 4 * 1024 * 1024 },
      (error, stdout, stderr) => {
        const code = error ? (typeof error.code === 'number' ? error.code : 2) : 0;
        resolve({ code, stdout, stderr });
      },
    );
    child.stdin.on('error', () => {});
    child.stdin.end(input ?? '');
  });
}

function gateOptions(flags) {
  const options = [];
  if (flags['members-root']) options.push('--members-root', flags['members-root']);
  if (flags['partner-pattern-file']) options.push('--partner-pattern-file', flags['partner-pattern-file']);
  return options;
}

const findingLines = (stderr) => stderr.split('\n').filter((line) => line.includes('REFUSE '));

/** True when the lesson text screens pass; false on a finding; a skip when the screen cannot run. */
async function screenPasses(text, label, flags, parentEnv) {
  const result = await runGate(['--screen-text', '--label', label, ...gateOptions(flags)], text, parentEnv);
  if (result.code === 0) return { clean: true, findings: [] };
  if (result.code === 1) {
    const findings = findingLines(result.stderr).map((line) => line.replace(/^.*REFUSE [^:]+: /, ''));
    return { clean: false, findings };
  }
  throw skipped('the text screen could not run (no partner-name pattern, or python3 is missing); nothing was sent (fail closed)');
}

/** Ask the Brain who the token is, and refuse anything but a member bound to the configured tenant. */
export async function proveLeastPrivilege(settings, timeout) {
  let response;
  try {
    response = await fetch(`${settings.url}/api/auth/whoami`, {
      method: 'GET',
      headers: { authorization: `Bearer ${settings.token}`, accept: 'application/json' },
      redirect: 'error',
      signal: AbortSignal.timeout(timeout),
    });
  } catch (error) {
    const timedOut = error?.name === 'TimeoutError' || error?.name === 'AbortError';
    throw skipped(timedOut ? 'the Brain did not answer the identity probe in time' : 'the Brain is unreachable');
  }
  if (response.status === 401 || response.status === 403) {
    throw skipped(`the Brain rejected the configured token (HTTP ${response.status}); nothing was sent`);
  }
  if (response.status >= 500) throw skipped(`the Brain answered the identity probe with HTTP ${response.status}`);
  if (!response.ok) {
    throw skipped(`the Brain offers no identity probe (HTTP ${response.status}), so the token's role cannot be proven; nothing was sent`);
  }
  let who;
  try {
    who = await response.json();
  } catch {
    who = undefined;
  }
  if (!who || typeof who !== 'object') throw skipped('the identity probe returned an unreadable answer; nothing was sent');
  if (who.role !== 'member') {
    const role = who.role === 'admin' ? 'admin' : 'unknown';
    throw refused(
      `THE CONFIGURED TOKEN HAS ROLE "${role}", NOT "member". An admin or unknown-role token must not be ` +
        'configured for CI: remove it and issue a tenant-scoped member token. The token was not used and nothing was sent.',
    );
  }
  const tenants = Array.isArray(who.tenants) ? who.tenants : [];
  if (tenants.length !== 1 || tenants[0] !== settings.tenant || who.tenant !== settings.tenant) {
    throw refused(
      'the configured token is not bound to exactly the configured tenant (it is unscoped, bound to another ' +
        'tenant or bound to several). The token was not used and nothing was sent.',
    );
  }
}

/** The pinned plugin, unpacked under workdir, after its sha512 matched the pin. Returns its entry point. */
export async function acquirePlugin(env, workdir, timeout) {
  let bytes;
  const local = isSet(env.BRAIN_PLUGIN_TARBALL) ? env.BRAIN_PLUGIN_TARBALL.trim() : undefined;
  if (local) {
    try {
      bytes = readFileSync(local);
    } catch {
      throw skipped('the plugin tarball named by BRAIN_PLUGIN_TARBALL cannot be read');
    }
  } else {
    try {
      const response = await fetch(PLUGIN.tarball, { redirect: 'error', signal: AbortSignal.timeout(Math.max(timeout, 30000)) });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      bytes = Buffer.from(await response.arrayBuffer());
    } catch {
      throw skipped(`the pinned plugin package (${PLUGIN.name}@${PLUGIN.version}) could not be downloaded`);
    }
  }
  if (`sha512-${createHash('sha512').update(bytes).digest('base64')}` !== PLUGIN.integrity) {
    throw refused(`the plugin package does not match the pinned integrity of ${PLUGIN.name}@${PLUGIN.version}; it was not run`);
  }
  // Only bytes that matched the pin reach this point. They go to tar on stdin; no archive is written.
  const target = join(workdir, 'plugin');
  mkdirSync(target, { recursive: true });
  await new Promise((resolve, reject) => {
    const tar = execFile(
      'tar',
      ['-xzf', '-', '-C', target, '--no-same-owner'],
      { env: { PATH: env.PATH || '/usr/local/bin:/usr/bin:/bin' }, timeout: GATE_TIMEOUT_MS },
      (error) => (error ? reject(skipped('the plugin package could not be unpacked')) : resolve()),
    );
    tar.stdin.on('error', () => {});
    tar.stdin.end(bytes);
  });
  let manifest;
  try {
    manifest = JSON.parse(readFileSync(join(target, 'package', 'package.json'), 'utf8'));
  } catch {
    manifest = {};
  }
  if (manifest.name !== PLUGIN.name || manifest.version !== PLUGIN.version) {
    throw refused('the unpacked plugin is not the pinned package; it was not run');
  }
  return join(target, 'package', 'plugin-runtime', 'bootstrap.cjs');
}

/** A minimal MCP stdio client: newline-delimited JSON-RPC, one hard timeout per request. */
export class McpClient {
  constructor(child, timeout) {
    this.child = child;
    this.timeout = timeout;
    this.nextId = 1;
    this.pending = new Map();
    this.buffer = '';
    this.exited = new Promise((resolve) => {
      child.once('exit', resolve);
      child.once('error', resolve);
    });
    const fail = () => this.failAll(skipped('the plugin stopped before it answered'));
    child.once('exit', fail);
    child.once('error', () => this.failAll(skipped('the plugin could not be started')));
    child.stdin.on('error', () => {});
    // The plugin logs its target address on stderr. Drain it and never show it.
    child.stderr.resume();
    child.stdout.setEncoding('utf8');
    child.stdout.on('data', (chunk) => this.receive(chunk));
  }

  static start(entry, env, cwd, timeout) {
    const child = spawn(process.execPath, [entry], { env, cwd, stdio: ['pipe', 'pipe', 'pipe'] });
    return new McpClient(child, timeout);
  }

  failAll(error) {
    for (const { reject, timer } of this.pending.values()) {
      clearTimeout(timer);
      reject(error);
    }
    this.pending.clear();
  }

  receive(chunk) {
    this.buffer += chunk;
    let end;
    while ((end = this.buffer.indexOf('\n')) !== -1) {
      const line = this.buffer.slice(0, end).trim();
      this.buffer = this.buffer.slice(end + 1);
      if (line === '') continue;
      let message;
      try {
        message = JSON.parse(line);
      } catch {
        continue;
      }
      const waiting = this.pending.get(message?.id);
      if (!waiting) continue;
      this.pending.delete(message.id);
      clearTimeout(waiting.timer);
      if (message.error) waiting.reject(skipped('the plugin answered with a protocol error'));
      else waiting.resolve(message.result);
    }
  }

  request(method, params) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(skipped(`timed out waiting for the plugin (${method})`));
      }, this.timeout);
      this.pending.set(id, { resolve, reject, timer });
      this.child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', id, method, params })}\n`);
    });
  }

  async initialize() {
    await this.request('initialize', {
      protocolVersion: '2024-11-05',
      capabilities: {},
      clientInfo: { name: 'iep-brain-team', version: '1' },
    });
    this.child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', method: 'notifications/initialized' })}\n`);
    const listed = await this.request('tools/list', {});
    this.tools = new Map((Array.isArray(listed?.tools) ? listed.tools : []).map((tool) => [tool.name, tool]));
  }

  /** Call one allowlisted tool and return its JSON answer. Anything else is refused before it is written. */
  async callTool(name, args) {
    if (!ALLOWED_TOOLS.includes(name)) {
      throw refused(`tool "${String(name).slice(0, 40)}" is not one this launcher may call (${ALLOWED_TOOLS.join(', ')})`);
    }
    if (!this.tools?.has(name)) throw skipped(`the plugin does not offer ${name}`);
    const result = await this.request('tools/call', { name, arguments: args });
    const text = Array.isArray(result?.content) ? result.content.find((part) => part?.type === 'text')?.text : undefined;
    try {
      return JSON.parse(text);
    } catch {
      throw skipped(`the plugin gave an unreadable answer to ${name}`);
    }
  }

  async close() {
    this.failAll(skipped('the plugin was stopped'));
    if (this.child.exitCode === null && this.child.signalCode === null) {
      this.child.stdin.end();
      this.child.kill('SIGTERM');
      const force = setTimeout(() => this.child.kill('SIGKILL'), 1000);
      await this.exited;
      clearTimeout(force);
    }
  }
}

function parseArguments(argv) {
  const [command, ...rest] = argv;
  if (!COMMANDS.includes(command)) {
    const shown = command === undefined ? 'none given' : `"${String(command).slice(0, 40)}"`;
    throw new UsageError(`unknown command (${shown}). This launcher offers ${COMMANDS.join(', ')} and nothing else.`);
  }
  const valued = new Set(['limit', 'spec', 'members-root', 'partner-pattern-file']);
  const flags = {};
  const positional = [];
  for (let index = 0; index < rest.length; index += 1) {
    const item = rest[index];
    if (item === '--') {
      positional.push(...rest.slice(index + 1));
      break;
    }
    if (!item.startsWith('--')) {
      positional.push(item);
      continue;
    }
    const name = item.slice(2);
    if (name === 'verify-tracked') flags[name] = true;
    else if (valued.has(name) && index + 1 < rest.length) flags[name] = rest[(index += 1)];
    else throw new UsageError(`unknown or incomplete option --${name.slice(0, 40)}`);
  }
  const expected = command === 'status' ? 0 : 1;
  if (positional.length !== expected) {
    throw new UsageError(`${command} takes ${expected === 0 ? 'no argument' : 'exactly one argument'}`);
  }
  if (command === 'propose' && !flags.spec) throw new UsageError('propose needs --spec <spec.json>, the lesson spec the proposal was built from');
  return { command, flags, argument: positional[0] };
}

async function status(session) {
  const answer = await session.tool('brain_status', {});
  if (answer?.mode !== 'team') throw refused('the plugin did not start in team mode; nothing was sent');
  if (answer.healthy !== true) throw skipped('the Brain is unreachable or reports itself unhealthy');
  const version = typeof answer.version === 'string' && /^[\w.+-]{1,40}$/.test(answer.version) ? ` (API version ${answer.version})` : '';
  session.say(`brain-team: ok: the Brain is healthy${version}`);
}

async function search(session, query, flags) {
  const limit = flags.limit === undefined ? 5 : Number.parseInt(flags.limit, 10);
  if (!Number.isInteger(limit) || limit < 1 || limit > MAX_LIMIT) throw new UsageError(`--limit must be 1 to ${MAX_LIMIT}`);
  if (query.trim() === '' || query.length > MAX_QUERY) throw refused(`the query is empty or longer than ${MAX_QUERY} characters; nothing was sent`);
  const screen = await screenPasses(query, 'query', flags, session.parentEnv);
  if (!screen.clean) throw refused(`the query did not pass the text screens (${screen.findings.join('; ')}); it never left this machine`);

  const answer = await session.tool('brain_search', { query, scope: 'curated', limit }, { identity: true });
  if (!Array.isArray(answer?.results)) {
    const http = Number.isInteger(answer?.status) ? ` (HTTP ${answer.status})` : '';
    throw skipped(`the Brain did not answer the search${http}`);
  }
  const shown = [];
  let withheld = 0;
  for (const hit of answer.results.slice(0, limit)) {
    const citation = typeof hit?.citation === 'string' ? hit.citation : '';
    const wellFormed = /^qmd:\/\/[\x21-\x5f\x61-\x7e]{1,400}$/.test(citation);
    if (wellFormed && (await screenPasses(citation, 'citation', flags, session.parentEnv)).clean) {
      const score = Number.isFinite(hit.score) ? ` (score ${hit.score.toFixed(2)})` : '';
      shown.push(`\`${citation}\`${score}`);
    } else {
      withheld += 1;
    }
  }
  session.say(`brain-team: ok: ${shown.length} citation(s) from the curated scope${withheld ? `, ${withheld} withheld by the output screen` : ''}`);
  session.say('');
  session.say('### Brain citations (advisory)');
  session.say('');
  if (shown.length === 0) session.say('No citation to show.');
  shown.forEach((line, index) => session.say(`${index + 1}. ${line}`));
  session.say('');
  session.say('Titles and snippets are withheld because this output may land in a public log. Resolve a citation with your own Brain access.');
}

async function propose(session, proposalPath, flags) {
  let proposal;
  try {
    proposal = JSON.parse(readFileSync(proposalPath, 'utf8'));
  } catch {
    throw refused('the proposal file is not readable JSON; nothing was sent');
  }
  const gate = await runGate([flags.spec, ...(flags['verify-tracked'] ? ['--verify-tracked'] : []), ...gateOptions(flags)], '', session.parentEnv);
  if (gate.code === 1) {
    throw refused(`the lesson gate refuses this spec (${findingLines(gate.stderr).length} finding(s); run scripts/lesson_proposal.py on it to read them); nothing was sent`);
  }
  if (gate.code !== 0) throw skipped('the lesson gate could not run on the spec (unreadable spec, no partner-name pattern, or python3 is missing); nothing was sent (fail closed)');
  let fresh;
  try {
    fresh = JSON.parse(gate.stdout);
  } catch {
    fresh = undefined;
  }
  const shaped = fresh && typeof fresh === 'object' && isDeepStrictEqual(Object.keys(fresh).sort(), CAPTURE_KEYS);
  if (!shaped || !isDeepStrictEqual(proposal, fresh)) {
    throw refused('the proposal file is not what the lesson gate produces from this spec; nothing was sent');
  }

  let answer;
  try {
    answer = await session.tool('brain_capture', fresh, {
      identity: true,
      check: (tool) => {
        if (fresh.subjects.length > 0 && !tool?.inputSchema?.properties?.subjects) {
          throw new Advisory(
            'not delivered',
            `the pinned plugin (${PLUGIN.name}@${PLUGIN.version}) does not accept subjects on brain_capture and would drop ` +
              'the supersession keys silently. Nothing was sent. Propose without subjects, or move the pin to a release that carries them.',
          );
        }
      },
    });
  } catch (error) {
    if (error instanceof Advisory && error.kind === 'skipped') throw skipped(`${error.message}. ${NOT_QUEUED}`);
    throw error;
  }
  let stranded = 0;
  try {
    stranded = readdirSync(join(session.home, '.teamkb-outbox')).length;
  } catch {
    stranded = 0;
  }
  if (answer?.ok === true && answer.queued !== true && stranded === 0) {
    const intake = ['created', 'already_exists'].includes(answer.intake) ? answer.intake : 'unknown';
    const id = typeof answer.candidateId === 'string' && /^[0-9a-f-]{36}$/.test(answer.candidateId) ? `; candidate ${answer.candidateId}` : '';
    session.say(`brain-team: ok: the proposal reached the review inbox (intake ${intake}${id}). It is a proposal: only the server can promote it.`);
    return;
  }
  const http = Number.isInteger(answer?.status) ? ` (HTTP ${answer.status})` : '';
  const why = answer?.queued === true || stranded > 0 ? 'the Brain did not accept the proposal' : `the Brain declined the proposal${http}`;
  throw new Advisory('not delivered', `${why}. ${NOT_QUEUED}`);
}

/**
 * Run one command. Returns the exit code. `options.serverEntry` replaces the
 * pinned plugin with another MCP server script; only tests pass it, and no
 * command-line flag or environment variable can.
 */
export async function run(argv, options = {}) {
  const env = options.env ?? process.env;
  const say = options.out ?? ((line) => process.stdout.write(`${line}\n`));
  let redact = redactor(undefined);
  let workdir;
  let client;
  try {
    const { command, flags, argument } = parseArguments(argv);
    const settings = readSettings(env);
    redact = redactor(settings);
    const timeout = timeoutFrom(env);
    workdir = mkdtempSync(join(tmpdir(), 'brain-team-'));
    const home = join(workdir, 'home');
    mkdirSync(home, { mode: 0o700 });
    const session = {
      home,
      parentEnv: env,
      say: (line) => say(redact(line)),
      /** Prove identity if asked, start the plugin once, run the caller's pre-send check, then call the tool. */
      tool: async (name, args, { identity = false, check } = {}) => {
        if (!ALLOWED_TOOLS.includes(name)) throw refused(`tool "${name}" is not one this launcher may call`);
        if (identity) await proveLeastPrivilege(settings, timeout);
        if (!client) {
          const entry = options.serverEntry ?? (await acquirePlugin(env, workdir, timeout));
          client = McpClient.start(entry, childEnvironment(settings, home, env), home, timeout);
          await client.initialize();
        }
        if (check) check(client.tools.get(name));
        return client.callTool(name, args);
      },
    };
    if (command === 'status') await status(session);
    else if (command === 'search') await search(session, argument, flags);
    else await propose(session, argument, flags);
    return 0;
  } catch (error) {
    if (error instanceof UsageError) {
      say(redact(`brain-team: usage error: ${error.message}`));
      return 2;
    }
    const kind = error instanceof Advisory ? error.kind : 'skipped';
    const detail = error instanceof Advisory ? error.message : `unexpected ${error?.name ?? 'error'} in the launcher`;
    say(redact(`brain-team: ${kind}: ${detail}`));
    if (kind === 'refused' && env.GITHUB_ACTIONS === 'true') {
      process.stderr.write(`::warning title=Brain advisory refused::${redact(detail)}\n`);
    }
    return 0;
  } finally {
    if (client) await client.close();
    if (workdir) rmSync(workdir, { recursive: true, force: true });
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  process.exitCode = await run(process.argv.slice(2));
}
