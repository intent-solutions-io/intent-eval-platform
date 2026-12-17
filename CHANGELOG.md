# Changelog — Intent Eval Platform

GitHub Releases and public npm package versions across the six Intent Eval Platform repos.

This file follows the spirit of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
The platform has **no single version number** — each repo versions independently under
[Semantic Versioning](https://semver.org/spec/v2.0.0.html) — so the aggregated section
below is organized by **release date**, newest first, rather than by one SemVer line.

- **Per-repo detail lives in each repo's own `CHANGELOG.md`** (linked below). This file is
  the cross-repo "what shipped where" index — not a replacement for them. For the full,
  categorized notes on any single release, open that repo's changelog.
- The region between the `AUTO:BEGIN` / `AUTO:END` HTML comments is **auto-generated** from
  GitHub Releases and the public npm registry by [`scripts/aggregate-changelog.mjs`](./scripts/aggregate-changelog.mjs)
  via the [`aggregate-changelog`](./.github/workflows/aggregate-changelog.yml) workflow (daily,
  on `workflow_dispatch`, and on a `release-published` repository dispatch). **Do not hand-edit
  that region — your edits will be overwritten.** Put hand-written platform-level notes under
  [Unreleased], above the generated block.
- The repo set is read from [`ecosystem.json`](./ecosystem.json); `claude-code-plugins` is
  intentionally **not** aggregated here — it manages its own changelog.

Per-repo changelogs:
[core](https://github.com/jeremylongshore/intent-eval-core/blob/main/CHANGELOG.md) ·
[lab](https://github.com/jeremylongshore/intent-eval-lab/blob/main/CHANGELOG.md) ·
[audit-harness](https://github.com/jeremylongshore/intent-audit-harness/blob/main/CHANGELOG.md) ·
[j-rig](https://github.com/jeremylongshore/j-rig-skill-binary-eval/blob/main/CHANGELOG.md) ·
[rollout-gate](https://github.com/jeremylongshore/intent-rollout-gate/blob/main/CHANGELOG.md) ·
[dashboard](https://github.com/jeremylongshore/intent-eval-dashboard/blob/main/CHANGELOG.md)

## [Unreleased]

- Published a [release-decision benchmark](evidence/release-decisions-2026-12-04/README.md) and linked it from Labs and Evals. All three configurations correctly decided the 24 preregistered cases. A subsequent signed control exposed a false block in all three when descriptive metadata changed.
- Published the [Gate v1.0.0 owner-policy replay](evidence/metadata-policy-compatibility/README.md). Decision library 2.3.0 adds authenticated, per-gate enrollment. The [signed Action workflow at its verified revision](https://github.com/jeremylongshore/intent-rollout-gate/blob/66825d1b3bcff92dc8556bcd31c6de00cbe63ae7/.github/workflows/release-gate-v1.yml) consumes the scoped policy.
- Adopted minimal umbrella instructions after a blinded comparison on a repository task. The domain-only and minimal conditions both had a median score of 10, and the full instructions scored 8. [Scorecard](evidence/context-ablation-2026-12-03/scorecard.json)
- Cross-repo aggregated changelog introduced; every platform repo now ships a detailed
  Keep a Changelog of its own, and this umbrella index regenerates from their GitHub Releases and tracked npm publications.

<!-- AUTO:BEGIN -->

### 2026-12-17

- **@intentsolutions/core [0.14.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.14.0)**
- **@intentsolutions/rollout-gate [2.5.0](https://www.npmjs.com/package/@intentsolutions/rollout-gate/v/2.5.0)**
- **intent-eval-core [v0.14.0](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.14.0)** — ci(doc-filing): enforce the filing standard on new documents and correct the stale review guidance
- **intent-rollout-gate [v1.2.0](https://github.com/jeremylongshore/intent-rollout-gate/releases/tag/v1.2.0)** — ci(review): retire the MiniMax review workflow (D237)
- **intent-rollout-gate [v1.3.0](https://github.com/jeremylongshore/intent-rollout-gate/releases/tag/v1.3.0)** — chore(release-gate): adopt the v1.2.0 Action and bind the revision inside it

### 2026-12-16

- **@intentsolutions/audit-harness [3.1.0](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/3.1.0)**
- **@intentsolutions/core [0.13.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.13.0)**
- **@intentsolutions/rollout-gate [2.4.0](https://www.npmjs.com/package/@intentsolutions/rollout-gate/v/2.4.0)**
- **intent-audit-harness [v3.1.0](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v3.1.0)**
- **intent-eval-core [v0.13.0](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.13.0)** — ci(review): retire the MiniMax review workflow (D237)

### 2026-12-07

- **@intentsolutions/audit-harness [3.0.0](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/3.0.0)**
- **intent-audit-harness [v3.0.0](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v3.0.0)**
- **intent-rollout-gate [v1.1.0](https://github.com/jeremylongshore/intent-rollout-gate/releases/tag/v1.1.0)** — Add a signed-only v1 reusable release gate and preserve existing callers

### 2026-12-06

- **@intentsolutions/rollout-gate [2.3.0](https://www.npmjs.com/package/@intentsolutions/rollout-gate/v/2.3.0)**

### 2026-12-02

- **@intentsolutions/core [0.12.1](https://www.npmjs.com/package/@intentsolutions/core/v/0.12.1)**
- **intent-eval-core [v0.12.1](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.12.1)** — fix(tooling): remediate the four affected development dependencies
- **intent-rollout-gate [v1.0.0](https://github.com/jeremylongshore/intent-rollout-gate/releases/tag/v1.0.0)** — feat: consume skill-refiner-pass/v1 rows as advisory enrichment

### 2026-12-01

- **@intentsolutions/core [0.12.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.12.0)**
- **intent-eval-core [v0.12.0](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.12.0)** — docs(test): refresh verification evidence and required-check proposal

### 2026-10-27

- **@intentsolutions/audit-harness [2.0.0](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/2.0.0)**
- **@intentsolutions/core [0.11.1](https://www.npmjs.com/package/@intentsolutions/core/v/0.11.1)**
- **@intentsolutions/jrig-cli [0.5.1](https://www.npmjs.com/package/@intentsolutions/jrig-cli/v/0.5.1)**
- **@intentsolutions/refiner [0.5.1](https://www.npmjs.com/package/@intentsolutions/refiner/v/0.5.1)**
- **@intentsolutions/refiner-core [0.5.1](https://www.npmjs.com/package/@intentsolutions/refiner-core/v/0.5.1)**
- **intent-audit-harness [v2.0.0](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v2.0.0)**
- **intent-eval-core [v0.11.1](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.11.1)** — docs: record @intentsolutions/core 0.11.0 as the published release
- **j-rig-skill-binary-eval [jrig-cli-v0.5.1](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/jrig-cli-v0.5.1)** — @intentsolutions/jrig-cli 0.5.1

### 2026-10-08

- **@intentsolutions/audit-harness [1.5.1](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/1.5.1)**
- **@intentsolutions/jrig-cli [0.5.0](https://www.npmjs.com/package/@intentsolutions/jrig-cli/v/0.5.0)**
- **@intentsolutions/rollout-gate [2.2.0](https://www.npmjs.com/package/@intentsolutions/rollout-gate/v/2.2.0)**
- **intent-audit-harness [v1.5.0](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v1.5.0)** — > Not published to any registry. The v1.5.0 tag release run failed before `npm publish` (missing PyYAML in the release lane). Install 1.5.1, which ships this…
- **intent-audit-harness [v1.5.1](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v1.5.1)** — Ships the 1.5.0 content to npm and crates.io. The `v1.5.0` tag and GitHub
- **j-rig-skill-binary-eval [jrig-cli-v0.5.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/jrig-cli-v0.5.0)** — @intentsolutions/jrig-cli 0.5.0

### 2026-10-04

- **@intentsolutions/core [0.11.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.11.0)**
- **@intentsolutions/jrig-cli [0.4.0](https://www.npmjs.com/package/@intentsolutions/jrig-cli/v/0.4.0)**
- **@intentsolutions/refiner [0.5.0](https://www.npmjs.com/package/@intentsolutions/refiner/v/0.5.0)**
- **@intentsolutions/refiner-core [0.5.0](https://www.npmjs.com/package/@intentsolutions/refiner-core/v/0.5.0)**
- **intent-eval-core [v0.11.0](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.11.0)** — docs(phase4): add SUPPORT + issue/PR templates (repo-dress drift)

### 2026-10-01

- **@intentsolutions/jrig-cli [0.3.0](https://www.npmjs.com/package/@intentsolutions/jrig-cli/v/0.3.0)**
- **@intentsolutions/refiner [0.4.0](https://www.npmjs.com/package/@intentsolutions/refiner/v/0.4.0)**
- **@intentsolutions/refiner-core [0.4.0](https://www.npmjs.com/package/@intentsolutions/refiner-core/v/0.4.0)**

### 2026-09-05

- **@intentsolutions/audit-harness [1.4.0](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/1.4.0)**
- **intent-audit-harness [v1.4.0](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v1.4.0)**

### 2026-07-23

- **@intentsolutions/audit-harness [1.3.1](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/1.3.1)**
- **@intentsolutions/pr-comment [2.1.0](https://www.npmjs.com/package/@intentsolutions/pr-comment/v/2.1.0)**
- **intent-audit-harness [v1.3.1](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v1.3.1)**

### 2026-07-17

- **j-rig-skill-binary-eval [evidence-latest](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/evidence-latest)** — Nightly skill-eval evidence (rolling)

### 2026-07-10

- **@intentsolutions/jrig-cli [0.2.0](https://www.npmjs.com/package/@intentsolutions/jrig-cli/v/0.2.0)**
- **@intentsolutions/refiner [0.3.0](https://www.npmjs.com/package/@intentsolutions/refiner/v/0.3.0)**
- **@intentsolutions/refiner-core [0.3.0](https://www.npmjs.com/package/@intentsolutions/refiner-core/v/0.3.0)**

### 2026-07-09

- **@intentsolutions/core [0.10.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.10.0)**
- **intent-eval-core [v0.10.0](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.10.0)** — docs(readme): fix status version drift v0.8.0 -> v0.9.0

### 2026-07-08

- **intent-rollout-gate [v0.3.2](https://github.com/jeremylongshore/intent-rollout-gate/releases/tag/v0.3.2)** — feat: emit signed gate-result evidence for the dashboard on tag release

### 2026-07-05

- **@intentsolutions/audit-harness [1.3.0](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/1.3.0)**
- **intent-audit-harness [v1.3.0](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v1.3.0)**
- **intent-rollout-gate [v0.3.1](https://github.com/jeremylongshore/intent-rollout-gate/releases/tag/v0.3.1)** — test(iar-E10): real internal dogfood — published Action vs kernel-valid Evidence Bundle

### 2026-07-01

- **@intentsolutions/jrig-cli [0.1.2](https://www.npmjs.com/package/@intentsolutions/jrig-cli/v/0.1.2)**

### 2026-06-28

- **@intentsolutions/jrig-cli [0.1.1](https://www.npmjs.com/package/@intentsolutions/jrig-cli/v/0.1.1)**

### 2026-06-27

- **@intentsolutions/jrig-cli [0.1.0](https://www.npmjs.com/package/@intentsolutions/jrig-cli/v/0.1.0)**

### 2026-06-26

- **@intentsolutions/core [0.9.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.9.0)**
- **@intentsolutions/refiner [0.2.0](https://www.npmjs.com/package/@intentsolutions/refiner/v/0.2.0)**
- **@intentsolutions/refiner-core [0.2.0](https://www.npmjs.com/package/@intentsolutions/refiner-core/v/0.2.0)**
- **intent-eval-core [v0.9.0](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.9.0)** — v0.9.0 — UsageEvent + HumanReview (canonical set 14->16)

### 2026-06-21

- **@intentsolutions/refiner [0.1.0](https://www.npmjs.com/package/@intentsolutions/refiner/v/0.1.0)**
- **@intentsolutions/refiner-core [0.1.0](https://www.npmjs.com/package/@intentsolutions/refiner-core/v/0.1.0)**

### 2026-06-20

- **@intentsolutions/audit-harness [1.2.3](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/1.2.3)**
- **intent-audit-harness [v1.2.3](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v1.2.3)**

### 2026-06-19

- **@intentsolutions/core [0.8.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.8.0)**
- **intent-eval-core [v0.8.0](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.8.0)** — docs: rebuild detailed Keep-a-Changelog CHANGELOG.md

### 2026-06-16

- **@intentsolutions/audit-harness [1.2.1](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/1.2.1)**
- **@intentsolutions/audit-harness [1.2.2](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/1.2.2)**
- **@intentsolutions/core [0.7.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.7.0)**
- **intent-audit-harness [v1.2.1](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v1.2.1)**
- **intent-audit-harness [v1.2.2](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v1.2.2)**
- **intent-eval-core [v0.7.0](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.7.0)** — feat(authoring): cross-schema invariant catalog + 6767-h coverage map + 3 CI gates [0h4u + 2t2p]

### 2026-06-15

- **@intentsolutions/audit-harness [1.2.0](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/1.2.0)**
- **intent-audit-harness [v1.2.0](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v1.2.0)**
- **intent-rollout-gate [v0.3.0](https://github.com/jeremylongshore/intent-rollout-gate/releases/tag/v0.3.0)** — fix(release): dispatch-only production signing with reversible dry-run (drop sigstage); pre-flight always gates
- **j-rig-skill-binary-eval [v2.1.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v2.1.0)**

### 2026-06-13

- **@intentsolutions/audit-harness [1.1.8](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/1.1.8)**
- **@intentsolutions/core [0.6.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.6.0)**
- **intent-audit-harness [v1.1.8](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v1.1.8)**
- **intent-eval-core [v0.6.0](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.6.0)** — fix(validators): scoring open-world parity + NORMATIVE gate_reasons enforcement
- **intent-rollout-gate [v0.2.0](https://github.com/jeremylongshore/intent-rollout-gate/releases/tag/v0.2.0)** — chore: record public gist id

### 2026-06-12

- **@intentsolutions/rollout-gate [2.0.0](https://www.npmjs.com/package/@intentsolutions/rollout-gate/v/2.0.0)**
- **intent-rollout-gate [v0.1.0](https://github.com/jeremylongshore/intent-rollout-gate/releases/tag/v0.1.0)** — v0.1.0 — M5 TypeScript MVP (experimental)
- **j-rig-skill-binary-eval [v2.0.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v2.0.0)**

### 2026-06-11

- **@intentsolutions/core [0.4.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.4.0)**
- **@intentsolutions/core [0.4.1](https://www.npmjs.com/package/@intentsolutions/core/v/0.4.1)**
- **@intentsolutions/core [0.5.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.5.0)**
- **intent-eval-core [v0.4.0](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.4.0)** — feat: 4-fold isMarketplace authoring-tier decomposition (SAK foundation)
- **intent-eval-core [v0.4.1](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.4.1)** — release: v0.4.1 — relax skill-frontmatter allowed-tools to string|array (CCP shadow reconciliation)
- **intent-eval-core [v0.5.0](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.5.0)** — feat(iec): authoring/v2 skill-frontmatter — strict IS-marketplace contract (v0.5.0) [DR-049 / CCP-shadow parity]

### 2026-06-08

- **@intentsolutions/audit-harness [1.1.6](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/1.1.6)**
- **@intentsolutions/audit-harness [1.1.7](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/1.1.7)**
- **@intentsolutions/core [0.3.1](https://www.npmjs.com/package/@intentsolutions/core/v/0.3.1)**
- **intent-audit-harness [v1.1.6](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v1.1.6)**
- **intent-audit-harness [v1.1.7](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v1.1.7)**
- **intent-eval-core [v0.3.0](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.3.0)** — iec-E12 — EvidenceBundlePayload + EvidenceStatement + cross-field invariants (I1 subject↔gate_id, I2 digest↔input_hash) + extensions escape hatch. Purely add…
- **intent-eval-core [v0.3.1](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.3.1)** — fix(ci): create-or-upload the GitHub Release for the evidence asset
- **intent-eval-lab [v0.3.0](https://github.com/jeremylongshore/intent-eval-lab/releases/tag/v0.3.0)**
- **j-rig-skill-binary-eval [v1.2.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v1.2.0)**

### 2026-06-07

- **@intentsolutions/core [0.3.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.3.0)**

### 2026-06-04

- **@intentsolutions/audit-harness [1.1.5](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/1.1.5)**
- **@intentsolutions/core [0.2.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.2.0)**

### 2026-05-26

- **@intentsolutions/core [0.1.1](https://www.npmjs.com/package/@intentsolutions/core/v/0.1.1)**
- **intent-eval-core [v0.1.1](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.1.1)**
- **intent-eval-lab [v0.2.0](https://github.com/jeremylongshore/intent-eval-lab/releases/tag/v0.2.0)**
- **intent-rollout-gate [v0.0.1](https://github.com/jeremylongshore/intent-rollout-gate/releases/tag/v0.0.1)**
- **j-rig-skill-binary-eval [v1.1.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v1.1.0)**

### 2026-05-17

- **@intentsolutions/core [0.1.0](https://www.npmjs.com/package/@intentsolutions/core/v/0.1.0)**
- **intent-eval-core [v0.1.0](https://github.com/jeremylongshore/intent-eval-core/releases/tag/v0.1.0)** — v0.1.0 — First public release

### 2026-05-13

- **j-rig-skill-binary-eval [v0.15.3](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.15.3)**
- **j-rig-skill-binary-eval [v0.16.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.16.0)**
- **j-rig-skill-binary-eval [v0.17.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.17.0)**
- **j-rig-skill-binary-eval [v0.18.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.18.0)**
- **j-rig-skill-binary-eval [v0.19.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.19.0)**
- **j-rig-skill-binary-eval [v0.20.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.20.0)**
- **j-rig-skill-binary-eval [v0.20.1](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.20.1)**
- **j-rig-skill-binary-eval [v0.21.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.21.0)**
- **j-rig-skill-binary-eval [v0.22.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.22.0)**
- **j-rig-skill-binary-eval [v0.23.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.23.0)**
- **j-rig-skill-binary-eval [v0.23.1](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.23.1)**
- **j-rig-skill-binary-eval [v0.23.2](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.23.2)**

### 2026-05-12

- **j-rig-skill-binary-eval [v0.15.1](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.15.1)**
- **j-rig-skill-binary-eval [v0.15.2](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.15.2)**

### 2026-05-10

- **intent-audit-harness [v0.2.0](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v0.2.0)**
- **intent-eval-lab [v0.1.0](https://github.com/jeremylongshore/intent-eval-lab/releases/tag/v0.1.0)**

### 2026-05-08

- **j-rig-skill-binary-eval [v0.15.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.15.0)**

### 2026-05-01

- **j-rig-skill-binary-eval [v0.14.1](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.14.1)**

### 2026-04-22

- **@intentsolutions/audit-harness [0.1.0](https://www.npmjs.com/package/@intentsolutions/audit-harness/v/0.1.0)**
- **intent-audit-harness [v0.1.0](https://github.com/jeremylongshore/intent-audit-harness/releases/tag/v0.1.0)** — v0.1.0 — initial release

### 2026-04-01

- **j-rig-skill-binary-eval [v0.14.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.14.0)**

### 2026-03-30

- **j-rig-skill-binary-eval [v0.10.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.10.0)**
- **j-rig-skill-binary-eval [v0.11.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.11.0)**
- **j-rig-skill-binary-eval [v0.12.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.12.0)**
- **j-rig-skill-binary-eval [v0.13.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.13.0)**
- **j-rig-skill-binary-eval [v0.7.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.7.0)**
- **j-rig-skill-binary-eval [v0.8.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.8.0)**
- **j-rig-skill-binary-eval [v0.9.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.9.0)**

### 2026-03-29

- **j-rig-skill-binary-eval [v0.3.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.3.0)**
- **j-rig-skill-binary-eval [v0.4.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.4.0)**
- **j-rig-skill-binary-eval [v0.5.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.5.0)**
- **j-rig-skill-binary-eval [v0.6.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.6.0)**

### 2026-03-25

- **j-rig-skill-binary-eval [v0.2.10](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.2.10)**
- **j-rig-skill-binary-eval [v0.2.11](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.2.11)**
- **j-rig-skill-binary-eval [v0.2.7](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.2.7)** — v0.2.7 - Templates & References Library
- **j-rig-skill-binary-eval [v0.2.8](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.2.8)**
- **j-rig-skill-binary-eval [v0.2.9](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.2.9)**

### 2026-03-24

- **j-rig-skill-binary-eval [v0.1.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.1.0)**
- **j-rig-skill-binary-eval [v0.2.0](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.2.0)**
- **j-rig-skill-binary-eval [v0.2.1](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.2.1)**
- **j-rig-skill-binary-eval [v0.2.2](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.2.2)**
- **j-rig-skill-binary-eval [v0.2.3](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.2.3)**
- **j-rig-skill-binary-eval [v0.2.4](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.2.4)**
- **j-rig-skill-binary-eval [v0.2.5](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.2.5)**
- **j-rig-skill-binary-eval [v0.2.6](https://github.com/jeremylongshore/j-rig-skill-binary-eval/releases/tag/v0.2.6)**

---

**No published releases in the tracked sources:** intent-eval-dashboard.

<!-- AUTO:END -->
