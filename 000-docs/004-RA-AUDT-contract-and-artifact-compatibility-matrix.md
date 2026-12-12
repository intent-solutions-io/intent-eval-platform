# 004-RA-AUDT — Contract and artifact compatibility matrix

This matrix records which version of each shared contract every platform component builds
against, whether those combinations actually agree, and how each one is proven. Where they
disagree, a defect is filed in the repository that owns the fix. It is a dated snapshot:
re-verify before reusing any number.

- **Captured:** 2026-12-12, read-only, from `origin/main` of all six member repositories, the
  published npm tarballs, the live GitHub Release assets and the dashboard's daily ingest run.
- **Program:** Modernization Foundation and Internal Readiness. This document closes the
  contract-matrix task and feeds the Evidence contract vNext design (see
  [003](003-PP-PLAN-platform-strategy-trust-layer-and-rigor.md)).
- **Baseline:** [001](001-RA-AUDT-modernization-baseline-and-authority-map.md).

## 1. Status legend

| Status | Meaning |
|---|---|
| **Supported, tested** | The pair agrees, and a named run exercises it. |
| **Supported, byte-equal** | The contract bytes the consumer uses are identical to the current release, so the pair cannot disagree on them. |
| **Defect filed** | The pair disagrees, or a consumer sits below a security floor; an issue is open in the owning repository. |

## 2. Core (`@intentsolutions/core`) versions in use

The current release is **0.12.1** (npm `latest`, 2026-12-01).

| Consumer | Lockfile | Core resolved | Core surfaces imported |
|---|---|---|---|
| J-Rig workspace | `pnpm-lock.yaml` | 0.12.0 | evidence-statement, gate-result-v1, evidence-bundle, authoring, skill-refiner-pass-v1 |
| J-Rig CI emit-evidence | `ci/emit-evidence/pnpm-lock.yaml` | 0.10.0 | evidence validators (self-check before signing) |
| Gate (Action) | `pnpm-lock.yaml` | 0.11.1 | root export, validators/v1, evidence-statement, evidence-bundle, gate-result schema |
| Dashboard | `pnpm-lock.yaml` | 0.10.0 | gate-result-v1, evidence-bundle, retraction-v1, usage-event, human-review, evidence-statement |
| Audit Harness CI | `ci/package.json` | 0.11.1 (pinned) | root export, skill-version, evidence-statement, evidence-bundle |
| Audit Harness signing reconciler | `ci/signing-reconciler/package.json` | 0.10.0 (pinned) | evidence validators |
| Lab CI and e2e | `ci/`, `e2e/` | 0.10.0 (pinned) | evidence-statement, evidence-bundle, gate-result-v1 |

## 3. What changed between the Core versions in use

All four published tarballs (0.10.0, 0.11.1, 0.12.0, 0.12.1) were unpacked and compared byte
for byte.

- **JSON Schemas (`schemas/v1/`):** every evidence and predicate schema is identical from 0.10.0
  to 0.12.1. This covers `gate-result`, `evidence-bundle`, `skill-refiner-pass`,
  `rollout-gate`, `retraction`, `human-review`, `usage-event` and the rest. The only changed file
  is `eval-spec.schema.json`: trajectory assertions were added in 0.12.0 and a description was
  corrected in 0.12.1.
- **Runtime validators (`dist/`):**
  - **0.11.0:** `skill-refiner-pass-v1` became stricter. It now enforces the subject-digest
    binding and rejects duplicate dimension ids, and the v2 authoring `agent-definition` gained
    upstream fields.
  - **0.12.0:** eval-spec and trajectory-assertion validators were added, and the v2 MCP
    authoring profile was scoped.
  - **0.12.1:** trajectory-assertion descriptions were fixed.
- **Runtime dependency:** Zod's floor rose from `^4.4.3` to `^4.6.7` in 0.12.0 for
  GHSA-mrhx-c7xc-m3w5, a constrained-collection validation bypass.

## 4. The matrix

| Producer or consumer | Contract | Versions | Status | Evidence |
|---|---|---|---|---|
| Dashboard ingest | gate-result, evidence-bundle, evidence-statement, retraction, human-review, usage-event | Core 0.10.0 vs 0.12.1 | Supported, byte-equal | §3 schema diff. The 0.10.0 `evidence-statement` validator has no refiner-pass branch, and the dashboard does not ingest refiner-pass rows. |
| Dashboard ingest ← all signed producers | signed manifests and bundles | eight repositories | Supported, tested | Daily "Regenerate site" run 48940746850 (2026-12-12): all eight report `VERIFIED`. |
| Gate ← J-Rig refiner-pass rows | skill-refiner-pass/v1 | Core 0.11.1 (stricter validator) vs J-Rig 0.12.0 | Supported, tested | The Gate validates with the stricter 0.11.0+ rules; fixture `tests/fixtures/evidence/refiner-pass-bundle.json`. |
| Gate ← rollout decision logic | `@intentsolutions/rollout-gate` | 2.3.0 pinned = npm latest = J-Rig `main` | Supported, tested | Gate CI. Published 2.3.0 ships `descriptive_metadata_gates` defaulting to empty (§7). |
| Gate, J-Rig, Audit Harness ← each other's gate-result rows | gate-result/v1 | Core 0.10.0–0.12.1 | Supported, byte-equal | §3. |
| Audit Harness tests | a fixture claiming the gate-result `$id` | legacy draft envelope vs Core GateResultV1 | **Defect filed** | jeremylongshore/intent-audit-harness#288 (§5). |
| J-Rig published packages ← Core 0.12.x consumers | `refiner-core@0.5.1`, `jrig-cli@0.5.1` | depend on Core 0.11.0 exactly; peer `^0.11.0` excludes 0.12 | **Defect filed** | jeremylongshore/j-rig-skill-binary-eval#505. |
| CI evidence lanes ← Zod | Zod runtime | 4.4.3 or 4.6.6 vs floor 4.6.7 | **Defect filed** | jeremylongshore/intent-audit-harness#288, jeremylongshore/j-rig-skill-binary-eval#505, jeremylongshore/intent-eval-lab#450. |
| Consumers ← Audit Harness gates | escape-scan and related scripts | 1.1.8–2.0.0 vs 3.0.0, and the fix after it | **Defect filed** | intent-solutions-io/intent-eval-platform#74 (§6). |
| Umbrella drift report ← J-Rig releases | `ecosystem.json` channels | repository tag only | **Defect filed** | intent-solutions-io/intent-eval-platform#74 (§6). |

### Lockfiles below the Zod floor

| Lockfile | Zod |
|---|---|
| J-Rig `ci/emit-evidence/pnpm-lock.yaml` (with Core 0.10.0) | 4.4.3 |
| Lab `e2e/package-lock.json` | 4.4.3 |
| Lab `ci/package-lock.json` | 4.6.6 |
| Audit Harness `ci/package-lock.json` | 4.6.6 |

Every other lockfile in the six repositories resolves 4.6.7. The affected lanes validate
self-produced evidence before signing, so exploitability is low; the validators that gate signing
should still sit at the fixed version.

## 5. Vendored snapshots of Core schemas

Every JSON file outside `node_modules` whose `$id` sits under `evals.intentsolutions.io` was
compared with Core 0.12.1.

| File | Finding |
|---|---|
| Lab `specs/evidence-bundle/v0.1.0-draft/schema/gate-result.schema.json` | A redirect stub (`$ref` plus `x-redirect` to the kernel). Intentional; not a second contract. |
| Lab `specs/state-machines/…`, `specs/drift-classification/…` | Lab-owned ids, not kernel-owned. |
| Audit Harness `schemas/conform/v1/…`, `schemas/audit-profile/v1…` | Harness-owned structural floors under their own ids. |
| Audit Harness `tests/fixtures/gate-result.schema.json` | **Disagrees.** It claims the kernel's `gate-result/v1` id, but its content is the retired draft envelope (`result`, `timestamp`; no `gate_decision`, `evaluated_at`, `coverage` or `policy_ref`). Four suites validate against it. `kernel-shadow-check` allowlists the path as "a frozen offline copy of the kernel schema", which it is not. |

## 6. Signing envelopes, and published, pinned and deployed versions

**Signers.** Every signing job uses `cosign sign-blob --new-bundle-format`, producing a Sigstore
bundle with media type `v0.3`. All cosign installs are now exact-pinned:

- **v2.5.2:** Core, Lab, Gate, J-Rig, and Audit Harness's installer checksums;
- **v3.1.5:** Audit Harness's evidence job;
- **v2.6.1:** the umbrella's benchmark-receipt verifier.

**Verifiers.**

- The Dashboard uses `sigstore` 5 and `@sigstore/verify` 4.0.0.
- The Gate uses `@sigstore/verify` 4.1.3 and `@sigstore/bundle` 5.0.1.

**The cosign v3 / v2 mix is compatible in practice.** The Audit Harness v3.0.0 manifest bundle
(`v0.3`, `hashedrekord` 0.0.1, public Rekor v1 log) verifies in the daily dashboard ingest.

**Published, pinned and deployed.**

- `ecosystem.json` pins match upstream for all five tagged repositories; the drift report shows
  zero differing pins.
- The dashboard is untagged by design; the public site answered HTTP 200.
- **Gap:** J-Rig publishes `rollout-gate`, `refiner`, `refiner-core`, `jrig-cli` and `pr-comment`
  from per-package tags with provenance. The umbrella tracks only J-Rig's repository tag
  (v2.1.0, June 2026), so the drift report cannot see the packages consumers install.

**Audit Harness versions consumers run.**

| Consumer | Version |
|---|---|
| Core | 1.4.0 (npm) |
| Dashboard | 1.4.0 (npm) |
| Lab | 1.4.0 (vendored) |
| J-Rig | 1.4.0 (vendored) |
| Gate | 2.0.0 (npm) |
| Gate release preflight | 1.1.8 (deliberate pin for the DNSSEC and CAA checks) |

All of them carry the escape-scan fail-open fixed in jeremylongshore/intent-audit-harness#287.
That fail-open dropped findings on diffs over 64 KB. They need the next Audit Harness release
and a harness sync.

## 7. Invariant: descriptive metadata never gains release authority

- **Holds in the shipped decision logic.**
  - `@intentsolutions/rollout-gate` 2.3.0, as published, defaults `descriptive_metadata_gates` to
    an empty list.
  - Its raw `decide()` refuses any enrollment, even when the row's own metadata claims it was
    verified.
  - Enrollment needs the caller-authenticated entry point (J-Rig #487).
- **Tested on the released Gate.** Umbrella #44 exercised Gate v1.0.0 against signed controls
  and 24 frozen cases.
- **Not re-exercised on v1.1.0.** Gate v1.1.0 pins the same 2.3.0 package, but #44 has not been
  re-run against it. Re-running it there belongs to the end-to-end readiness run.

## 8. Issues revalidated

| Issue | State on 2026-12-12 |
|---|---|
| Core #13, SAK v7 remediation umbrella | Open as a tracker; last activity 2026-11-10. No contract disagreement found in its scope. |
| Core #90, proposal to adopt skill-contract, capability and eval-spec | Not adopted: no such schemas in Core. The adoption decision is in progress, and this matrix does not decide it. |
| Lab #114, kernel as single source of truth | 30 of 33 children closed. The two still open are deferred and concern the plugin marketplace validator, which is outside umbrella automation. The six platform repositories consume the kernel. |
| Lab #303, model-, provider- and harness-neutrality audit | Open and untouched since 2026-10-19. Not a compatibility defect; it stays with the harness-neutral ingest work. |

## 9. Defects filed

| Issue | Owning repository | Finding |
|---|---|---|
| jeremylongshore/intent-audit-harness#288 | Audit Harness | Kernel-id fixture shadow (§5), and the CI Zod floor. |
| jeremylongshore/j-rig-skill-binary-eval#505 | J-Rig | Published packages exclude Core 0.12; the CI emit-evidence lane is on Zod 4.4.3 with Core 0.10.0. |
| jeremylongshore/intent-eval-lab#450 | Lab | CI and e2e Zod floor. |
| intent-solutions-io/intent-eval-platform#74 | Umbrella | J-Rig npm channels are untracked; Audit Harness consumers need syncing after the escape-scan fix. |
