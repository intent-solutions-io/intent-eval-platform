# Advisory Brain lane for CI and off-box agents

**Status:** built and tested against a stub; not yet configured · **Scope:** the umbrella
repository · **Bead:** `bd_000-projects-31azs.8.3` · **Decision:** owner, 2026-12-16

The governed Brain is the estate's reviewed knowledge service. On its origin host it runs
in-process. Everywhere else it is reached in *team mode*: an HTTP API on a private network, with
one bearer token per actor. This lane lets a CI job or an agent on another machine use team mode
without holding more authority than a reader who may also propose.

Nothing in this lane is a required check. A job that uses it stays green when the Brain is away.

## What the lane may do

| Action | Allowed | How |
| --- | --- | --- |
| Check that the Brain is up | yes | `status` |
| Search and get citations | yes | `search` |
| Propose a lesson for review | yes | `propose`, only for a lesson the gate accepts |
| Promote, approve, reject, transition, edit policy, revoke | **no** | no command, no tool, and the token cannot |

A proposal from a member token lands in the server's review queue. Only the server promotes it.

## Commands

`scripts/brain_team.mjs` uses Node built-ins only. It starts the pinned plugin package
(`governed-second-brain`, version and sha512 fixed in the script) as an MCP server over stdio and
calls its tools. It does not post captures itself: the plugin owns capture shaping and provenance.

```bash
node scripts/brain_team.mjs status
node scripts/brain_team.mjs search [--limit N] [--] "<query>"
node scripts/brain_team.mjs propose proposal.json --spec spec.json [--verify-tracked]
```

Every run prints `brain-team: <outcome>: <detail>`. The outcome is `ok`, `skipped`, `refused` or
`not delivered`. All four exit 0. Only a usage error, such as an unknown command, exits 2.

| Command | What it sends | What it prints |
| --- | --- | --- |
| `status` | a health check, no token needed by the route | healthy or not, and the API version |
| `search` | the screened query, curated scope, at most 10 hits | citations as a Markdown list, with scores |
| `propose` | the four `brain_capture` arguments the gate built | delivered or not, and the candidate id |

## Guarantees

Each of these is enforced by the script and covered by `scripts/test-brain-team.mjs`.

1. **Advisory and graceful.** Settings missing, API unreachable, a timeout, HTTP 5xx, a plugin
   that does not start: one `skipped` line, exit 0. Every network wait has a hard limit
   (15 seconds by default, `BRAIN_TEAM_TIMEOUT_MS` to change it).
2. **Member only.** Before a search or a proposal the script asks the API who the token is
   (`GET /api/auth/whoami`, read-only). A role other than `member` is refused with a loud line and
   the token is not used. If the API cannot answer that question, the run is skipped.
3. **One tenant.** The token must be bound to exactly the configured tenant. A token with no
   tenant restriction, several tenants or another tenant is refused.
4. **No promotion path.** The commands are `status`, `search` and `propose`. The script will call
   three tools, `brain_status`, `brain_search` and `brain_capture`, and refuses any other name
   before writing to the plugin.
5. **Screen before send.** A query passes the same text screens as a lesson: partner names,
   credential shapes, home paths and IPv4 addresses
   (`scripts/lesson_proposal.py --screen-text`). A query that fails never leaves the machine. If
   the screen cannot run, nothing is sent.
6. **Only gated proposals.** `propose` re-runs the lesson gate on the spec and sends the gate's
   own output. A proposal file that differs from it is refused. The file is never trusted.
7. **Nothing dropped silently.** If the pinned plugin does not accept a field the gate produced,
   the proposal is not sent. Today that applies to `subjects`: see Limits.
8. **Isolated plugin process.** The plugin sees `PATH`, a temporary `HOME` and the three
   settings. No other variable of the job reaches it. The lesson gate runs with `PATH` only.
9. **Nothing secret in output.** The address, the token and the tenant are never printed.
   Plugin diagnostics are discarded because they name the address.
10. **Pinned package.** The plugin tarball is used only if its sha512 matches the pin. Its
    dependencies are not installed: team mode needs none.

## Settings

The lane reads these Actions secrets and variables by name. Values are never committed.

| Name | Kind | Purpose |
| --- | --- | --- |
| `TEAMKB_API_URL` | secret | Base address of the Brain API |
| `TEAMKB_API_TOKEN` | secret | Member token for the platform CI actor |
| `TEAMKB_TENANT_ID` | secret | The tenant the token is bound to |
| `TS_OIDC_CLIENT_ID` | secret | Federated identity that lets a hosted runner join the private network |
| `TS_AUDIENCE` | secret | Audience for that identity |
| `BRAIN_TS_TAGS` | variable, optional | Network tag for the runner. Default `tag:brain-ci` |

The workflow reads them from the `brain-advisory` environment, which the owner restricts to the
`main` branch. Source of truth is the encrypted `secrets.ci.sops.yaml`.
`bash scripts/wire-ci-secrets.sh brain` pushes the values to that environment on stdin and prints
none. It refuses to run unless the environment admits `main` and nothing else.
[`secrets.example.yaml`](../secrets.example.yaml) lists the keys.

Issuing the token, granting network reach and revoking are owner steps. The procedure is kept in
the private operations notes, not in this repository.

## The workflow

`.github/workflows/brain-advisory.yml` runs on manual dispatch, with an optional `query` input,
and after a failed CI run on `main`. It has no pull-request trigger. A run that follows a failed
CI workflow searches for that workflow's name.

With no secrets the run is green and its summary says `skipped: not configured`. With the Brain
settings but no network settings, the summary says the Brain is unreachable.

## How it degrades

| Situation | Outcome line | Exit |
| --- | --- | --- |
| A setting is missing | `skipped: not configured (missing …)` | 0 |
| API unreachable, or no answer in time | `skipped: the Brain is unreachable` or `… in time` | 0 |
| Token rejected (401 or 403) | `skipped: the Brain rejected the configured token` | 0 |
| API error (5xx) | `skipped: … HTTP 5xx` | 0 |
| API cannot say who the token is | `skipped: … role cannot be proven` | 0 |
| Token is an admin or an unknown role | `refused: THE CONFIGURED TOKEN HAS ROLE …` | 0 |
| Token is not bound to the one tenant | `refused: … not bound to exactly the configured tenant` | 0 |
| Query fails a text screen | `refused: … it never left this machine` | 0 |
| Proposal differs from the gate's output | `refused: … nothing was sent` | 0 |
| Plugin package fails its integrity check | `refused: … it was not run` | 0 |
| Plugin will not start, or stops answering | `skipped: …` | 0 |
| The Brain fails or declines a proposal | `not delivered: …` | 0 |

**A failed proposal is not queued.** The plugin keeps a retry outbox under its home directory.
Here the home is temporary and is deleted when the run ends, so the launcher reports the proposal
as not delivered instead of leaving it where it would vanish. Run `propose` again when the Brain
is reachable. Repeating the same proposal is safe: the candidate id is derived from its content.

## Limits

- **Public logs.** This repository is public, so its job summaries are public. `search` prints
  citation addresses and scores only. Titles and snippets are withheld. Each citation passes the
  text screens before it is printed. Resolve a citation with your own Brain access.
- **Subjects.** The pinned plugin release does not accept `subjects` on `brain_capture` in team
  mode. A proposal that declares subjects is not sent. Move the pin when a release carries them.
- **Tested against a stub.** No test contacts a real Brain. The first configured run is the
  first real one.
- **Not a hook.** No session hook reads from or writes to the Brain (rule 4 of
  [006](006-DR-REFF-hook-responsibility-register.md)). This lane is an explicit command.

## Maintenance

To move the plugin pin, change `version`, `tarball` and `integrity` in `scripts/brain_team.mjs`
together, in a reviewed change, and run `node --test scripts/test-brain-team.mjs`. The tests that
drive the real package skip with a message when the package registry cannot be reached.
