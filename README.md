# Intent Eval Platform

<!-- intent-select-partner:start -->
<p><a href="https://intentsolutions.io/"><img src="https://raw.githubusercontent.com/intent-solutions-io/.github/b82af5d3e7951d85e39ea9e65cc24ee8278722a7/assets/brand/claude-select-partner.svg" alt="Intent Solutions: Claude Partner Network Select Services Partner" width="300" height="95" /></a></p>

Intent Solutions is a Claude Partner Network Select Services Partner.
<!-- intent-select-partner:end -->

> **Audit-first AI evaluation.** Six composable, agent-native, Apache-2.0 repos that let any engineering org *prove* — not just claim — that an AI change works, with a cryptographically signed receipt anyone can verify.
>
> *Measure the behavior. Sign the result. Gate the ship.*

<p>
  <a href="https://labs.intentsolutions.io/"><img src="https://img.shields.io/badge/live-labs.intentsolutions.io-2c5282" alt="live dashboard"></a>
  <a href="https://www.npmjs.com/package/@intentsolutions/core"><img src="https://img.shields.io/npm/v/@intentsolutions/core?label=%40intentsolutions%2Fcore" alt="core on npm"></a>
  <a href="https://www.npmjs.com/package/@intentsolutions/audit-harness"><img src="https://img.shields.io/npm/v/@intentsolutions/audit-harness?label=%40intentsolutions%2Faudit-harness" alt="audit-harness on npm"></a>
<a href="https://ko-fi.com/U5S225PTME"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="ko-fi"></a>
  <img src="https://img.shields.io/badge/license-Apache--2.0-blue" alt="Apache-2.0">
</p>

This repo is the **umbrella** for the Intent Eval Platform. Each component is its own
independently developed and released repository; this repo is the map — **what they
are, what they do, how they converge, and why it matters.** No application code lives
here.

---

## The problem

AI evaluation has a trust gap. Anyone can publish a benchmark number. The question that
matters when something ships — to a compliance officer, an on-call engineer, a customer's
security team — isn't *"what's the score?"* It's *"how do I know that score is real, that
it wasn't quietly edited after the run, and that it came from the code you actually
shipped?"*

Most eval tooling answers the first question and skips the second. **A number is not
evidence.** Evidence is a number you can independently verify.

## How we're different

The category optimizes one axis: produce a score. We compete on a different one:
**produce signed, reproducible evidence — and gate the ship on it.**

| Capability | Eval frameworks<br><sub>OpenAI evals · Braintrust · Langfuse</sub> | Memory-eval boards<br><sub>gbrain-evals · LongMemEval</sub> | **Intent Eval Platform** |
|---|:---:|:---:|:---:|
| Behavioral scoring | ✅ | ✅ | ✅ |
| Binary, non-laundered verdicts (no aggregate PASS%) | ◑ | ◑ | ✅ |
| Canonical cross-tool contract (one schema, many emitters) | ❌ | ❌ | ✅ Evidence Bundle |
| **Cryptographic receipt** — sigstore-signed, Rekor-anchored | ❌ | ❌ | ✅ public transparency log |
| Reproducible-by-signature (not just by transparency) | ◑ | ✅ transparency | ✅ **+ signature** |
| Ship/no-ship gate consuming the evidence | ◑ | ❌ | ✅ rollout gate |
| Deterministic test-policy enforcement (AI-proof) | ❌ | ❌ | ✅ audit-harness |

<sub>✅ first-class · ◑ partial / varies · ❌ not in the architecture. An architectural
contrast, not a feature-by-feature audit.</sub>

**The differentiator in one line:** every validator in this platform emits the same
**Evidence Bundle**, and an Evidence Bundle can be signed into the public sigstore
transparency log — so a third party verifies the result *without trusting us*. That's a
layer a scoreboard of unsigned numbers structurally cannot offer.

## What's in the stack

| Repo | Role | What it does |
|------|------|--------------|
| **[intent-eval-core](https://github.com/jeremylongshore/intent-eval-core)** (`@intentsolutions/core`) | **Contracts kernel** | The canonical schema everything converges on — TypeScript types, JSON Schemas, Zod validators, and state machines for the platform's canonical entities (incl. the Evidence Bundle + `gate-result/v1` predicate). No runtime, no judges — just the contract. Published to npm with sigstore provenance. |
| **[intent-eval-lab](https://github.com/jeremylongshore/intent-eval-lab)** | **Methodology + specs** | The constitution: vendor-neutral evaluation methodology, normative spec modules, Decision Records, the canonical glossary. Where the *why* and the *rules* live. |
| **[intent-audit-harness](https://github.com/jeremylongshore/intent-audit-harness)** | **Deterministic gates** | AI-proof test-policy enforcement. Hash-pins engineer-owned testing config so AI-proposed threshold-weakening is blocked at pre-commit. Ships escape-scan, CRAP, architecture, bias, and Gherkin-lint gates — each emits Evidence Bundle rows. |
| **[j-rig-skill-binary-eval](https://github.com/jeremylongshore/j-rig-skill-binary-eval)** | **Behavioral eval** | Binary-criteria evaluation for Claude skills (extending to plugins, agents, MCP servers). Scores every change yes/no across 7 layers — package integrity, trigger quality, functional quality, regression, baseline value, model variance, rollout safety. Never gradients. |
| **[intent-rollout-gate](https://github.com/jeremylongshore/intent-rollout-gate)** | **Ship decision** | A GitHub Action that consumes an Evidence Bundle + a repo policy and decides ship / no-ship / advisory. The platform's user-facing CI gate. |
| **[intent-eval-dashboard](https://github.com/jeremylongshore/intent-eval-dashboard)** | **Public surface** | The reports dashboard at **[labs.intentsolutions.io](https://labs.intentsolutions.io/)** — eval-set browser + the Evidence Bench scorecard where signed results are published and independently verifiable. |

All six are **Apache-2.0**.

## How it converges

The repos don't merge into a monolith — they compose at the **schema layer**. One fact's
journey from a code change to a signed, ship-gating verdict:

```mermaid
%%{init: {'theme':'base','themeVariables':{
  'primaryColor':'#2c5282','primaryBorderColor':'#1e3a5f','primaryTextColor':'#ffffff',
  'lineColor':'#4a7fb5','signalColor':'#4a7fb5','signalTextColor':'#e5e7eb',
  'actorBkg':'#2c5282','actorBorder':'#1e3a5f','actorTextColor':'#ffffff',
  'noteBkgColor':'#1e3a5f','noteTextColor':'#e5e7eb'}}}%%
sequenceDiagram
    participant Chg as A change (skill / plugin / agent)
    participant J as j-rig + audit-harness
    participant Core as @intentsolutions/core
    participant Sig as sigstore + Rekor
    participant Dash as labs.intentsolutions.io
    participant Gate as intent-rollout-gate
    Chg->>J: evaluate (behavioral + deterministic gates)
    J->>Core: emit Evidence Bundle (canonical schema)
    Core->>Sig: sign blob → public transparency log
    Sig-->>Dash: publish signed row (verifiable receipt)
    Core->>Gate: bundle + policy → ship / no-ship
    Note over Dash,Gate: Anyone can run `cosign verify-blob` and check the result themselves.
```

The shared **Evidence Bundle** (defined in `intent-eval-core`) is the convergence point.
Every validator emits one; the dashboard renders them; the rollout gate decides on them;
sigstore signs them. Add a new emitter and it plugs into the whole platform for free.

## See it live

The [release-decision comparison](evidence/release-decisions-2026-12-04/README.md) compares the released Intent gate, Promptfoo and DeepEval on the same signed evidence. It includes the frozen policy, raw decisions, scorecard and offline replay procedure.

The Phase A.0 benchmark has a signed historical record. The subsequent input
audit found that this run does not establish comparative effectiveness.

- The [scorecard](https://labs.intentsolutions.io/eval-sets/j-rig-bench/) links to the [correction and reproducible audit](https://labs.intentsolutions.io/eval-sets/j-rig-bench/phase-a0/).
- The Lab signing workflow signed the [original Evidence Bundle](https://github.com/jeremylongshore/intent-eval-lab/blob/8485827364e67cbc9f91a023a576cf2ad570836c/evidence/phase-a-0-baseline/evidence-bundle.json). Its [Sigstore bundle](https://github.com/jeremylongshore/intent-eval-lab/blob/8485827364e67cbc9f91a023a576cf2ad570836c/evidence/phase-a-0-baseline/evidence-bundle.sigstore.json) records [Rekor entry 1689291334](https://rekor.sigstore.dev/api/v1/log/entries?logIndex=1689291334).

With Python 3 and Cosign 2.6.1 installed, run `python3 scripts/benchmark_receipt.py`
to check the original bytes against the signing workflow identity, match the
archived entry to public Rekor, and check the scorecard and walkthrough links.

---

## Working on the platform with Claude Code

Clone this umbrella, then clone the six repos inside it. Each keeps its own
git, license and CI. Two use shorter directory names, and the agents expect
these exact paths:

```bash
git clone https://github.com/intent-solutions-io/intent-eval-platform.git
cd intent-eval-platform
for r in intent-eval-core intent-eval-lab intent-rollout-gate intent-eval-dashboard; do
  git clone "https://github.com/jeremylongshore/$r.git"
done
git clone https://github.com/jeremylongshore/intent-audit-harness.git audit-harness
git clone https://github.com/jeremylongshore/j-rig-skill-binary-eval.git j-rig-binary-eval
```

### Shared task tracking

Platform tasks live in one shared Beads workspace. This checkout's
`.beads/redirect` points to `../.beads`, relative to the repository root:

```text
workspace/
├── .beads/                     # Existing shared Beads database
└── intent-eval-platform/       # This checkout, with the six member repos inside
```

From this checkout, run `bd where` to verify the workspace, `bd prime` to load
the workflow, and `bd ready` to find unblocked work. Claim a task with
`bd update <id> --claim` before implementing it. For another checkout layout,
set `BEADS_DIR` to your existing shared workspace. Do not initialize a second
database inside this umbrella or its members. Database files and exports stay
outside this repository's Git history.

### Proposing a lesson to the Brain

A verified engineering finding can become a governed Brain lesson. Write it as
a JSON spec, then run
`python3 scripts/lesson_proposal.py SPEC.json --verify-tracked`. The script
prints the `brain_capture` arguments, with repo, commit and source references
in a fixed content header. It refuses a proposal that cites a path listed in
[`lesson-exclusions.json`](./lesson-exclusions.json) or a path not tracked at
that commit. It also refuses a partner name, a credential-shaped string, a
local home path or an IPv4 address. It never calls the Brain or a model. Only
`brain_capture` and then `brain_govern` write memory. Leave `subjects` empty
unless the lesson is the source of truth for that key: the Brain treats each
subject as a supersession key, not a tag.

From CI or another machine, `node scripts/brain_team.mjs` reaches the Brain in
team mode with a member token: `status`, `search` and `propose`. It is advisory
and exits 0 when the Brain is away. It refuses an admin token, has no promotion
path, and sends a proposal only if the gate above reproduces it from the spec.
See [the lane guide](./000-docs/007-DR-GUID-brain-advisory-lane.md).

---

## Changelog — what shipped where

[`CHANGELOG.md`](./CHANGELOG.md) is the platform-wide "what shipped where" front door: a
date-ordered index of GitHub Releases and tracked public npm publications across the six repos. Each repo also keeps its
own **detailed** [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) — the umbrella file
links straight to them for the categorized per-release notes.

It's **auto-generated** from GitHub Releases and npm publication records by
[`scripts/aggregate-changelog.mjs`](./scripts/aggregate-changelog.mjs) via the
[`aggregate-changelog`](./.github/workflows/aggregate-changelog.yml) workflow — daily, on
`workflow_dispatch`, and on a `release-published` repository dispatch — so it never rots the way
a hand-maintained aggregate would. The repo set comes from [`ecosystem.json`](./ecosystem.json);
`claude-code-plugins` is intentionally excluded (it manages its own changelog).

**Staying up to date:** read [`CHANGELOG.md`](./CHANGELOG.md), or **Watch ▸ Custom ▸ Releases**
on any individual repo for push notifications.

---

## Ecosystem manifest + drift report (report-only)

[`ecosystem.json`](./ecosystem.json) is the machine-readable map of the six platform
repos — each repo's kind, its release channel (npm or git tag), and the **pinned
version** the platform considers current. [`scripts/ecosystem-drift.py`](./scripts/ecosystem-drift.py)
reports which pins differ from the observed upstream versions and which lookups failed. The
[`ecosystem-drift`](./.github/workflows/ecosystem-drift.yml) workflow runs it weekly and
on manifest changes, writing the report to the run summary.

The ecosystem version checker has read-only permissions, opens no
PRs, and mutates nothing — it always exits 0 (drift is advisory). Acting on drift means
re-verifying upstream and bumping `pinned_version` in `ecosystem.json` via a reviewed PR.

A separate job in the same workflow checks the deployed Evals registry against the
stable Core release on npm and GitHub. It verifies the advertised version and
commit, downloads the JSON linked by the reference pages, and compares canonical
predicate route bytes with the release. A mismatch or unavailable public endpoint
fails the job. Pull requests run offline fixtures. Scheduled, manual and relevant
main-branch runs check the live sites. Run it locally with
`python3 scripts/evals_registry.py`.

`claude-code-plugins` is deliberately listed under `excluded`, not automated: it has
bespoke in-flight CI/CD, so any future sync automation must be coordinated with that
pipeline first and sequenced last. Turning on auto-PR (and folding in the excluded repo)
is a separate, explicitly-reviewed change — not a config flip.

```bash
python3 scripts/ecosystem-drift.py   # prints the drift table; opens nothing
```

---

<sub>Intent Solutions · [intentsolutions.io](https://intentsolutions.io) · Apache-2.0</sub>
