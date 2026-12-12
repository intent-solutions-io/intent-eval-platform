# 002-AA-AACR — Modernization Foundation and Internal Readiness after-action report

> **Status: IN PROGRESS — opened 2026-12-11, last updated 2026-12-12, not final.** Sections are
> filled as the program runs; the final version is written at the readiness decision.

The Intent Eval Platform is six public repositories (contracts, methodology, deterministic gates,
behavioral evaluation, release gating, a dashboard) plus this umbrella. This program first makes
the platform internally trustworthy — one task record, compliant documentation, reconciled stale
work, and proof that its gates fail closed — and then writes a modernization plan grounded in what
leading evaluation, reinforcement-learning and testing groups actually do, so the plan closes real
gaps rather than guessed ones.

- **Lane:** full (multi-repo program with an open privacy-related follow-up)
- **Epic or milestone:** Intent Eval Platform — Modernization Foundation and Internal Readiness
  (bead: modernization epic in the shared umbrella Beads store)
- **Acceptance test:** an independent review signs a readiness decision backed by: one verified
  Beads home; a filing audit of all seven repositories; a stale-work ledger; a contract
  compatibility matrix; negative-control proof for gates, grading and release decisions; one
  end-to-end evaluation-to-release run with a passing and a refused control; and a
  dependency-ordered modernization plan tied to Beads.
- **GitHub:** to be linked when the umbrella tracking issue is opened
- **Period:** 2026-12-11 → open
- **Author:** Jeremy Longshore (with agent assistance)
- **Template:** 000-AA-TMPL v1.1.0 (this report is the first validation of v1.1.0's new §2, §4
  and §9 fields)

## 1. Summary and business value

*In progress.* Starting point recorded in
[001-RA-AUDT](../001-RA-AUDT-modernization-baseline-and-authority-map.md).

## 2. Scope — planned, completed, deferred

Planned, in order:

1. Baseline and authority map, and this report opened. **Done 2026-12-11.**
2. In parallel: make the umbrella the single verified Beads home; review the AAR template;
   audit all seven repositories against `/doc-filing` v4.5; reconcile stale Beads, issues, PRs and
   branches into a ledger. **Filing audit matrix filed 2026-12-12; AAR template v1.1.0 proposed.**
3. Technical verification: contract compatibility matrix; deterministic gates fail closed on
   missing tools, empty scopes and invalid input; execution and grading on real good and bad
   skills; release-decision negative controls; dashboard ingest trust checks. **Compatibility
   matrix and release-decision controls done 2026-12-12.**
4. The smallest end-to-end evaluation-to-release run, with a passing and a refused control.
5. Landscape research on evaluation, RL-environment and testing leaders, mapped against the
   platform as a ranked gap list (owner direction 2026-12-11: the plan is built around what the
   leaders do). **Done 2026-12-11** (landscape pass, 15 ranked gaps).
6. The modernization plan, ordered by dependency and tied to Beads. **Direction decided and strategy
   map created 2026-12-12:** [003-PP-PLAN](../003-PP-PLAN-platform-strategy-trust-layer-and-rigor.md),
   program issue #61, pillar issues #62–#72. It is final once the readiness findings are folded in.
7. Readiness decision with an independent review; this report finalized.

Deferred so far: nothing. The engineering context-layer program is a related, separate effort.

### Repositories and revisions covered (to 2026-12-12)

Merged pull requests, with squash-merge commits. Some serve the strategy program in
[003](../003-PP-PLAN-platform-strategy-trust-layer-and-rigor.md), which this program feeds.

| Repository | Pull requests (merge commit) |
|---|---|
| umbrella | #60 (`78b151a`), #73 (`e1b3022`), #75 (`d935bd8`), #76 (`bde8b96`), #77 (`6ebf9b4`) |
| Core | #140 (`dd7568f`), #143 (`d0aa158`), #144 (`48bb02c`), #145 (`05214d3`) |
| Lab | #445 (`1c04884`), #446 (`1c771ff`), #447 (`d1c911c`), #448 (`cc1c0f3`), #449 (`ff10529`), #451 (`5a24dea`) |
| Audit Harness | #285 (`16e6055`), #286 (`413db4e`), #287 (`6376c7e`), #289 (`fc3d863`), #290 (`c3d0f7c`) |
| J-Rig | #502 (`d5e9965`), #503 (`8a35173`), #504 (`73dd2ae`), #506 (`d99593d`), #508 (`98c3fd7`) |
| Gate | #125 (`94703e9`), #128 (`f3db7a1`), #129 (`3310f1f`) |

### Delivery state

**Everything above is merged. Nothing is released.** No repository has published a release since
the program opened (latest releases: Core v0.12.1 on 2026-12-02, Audit Harness v3.0.0 and Gate
v1.1.0 on 2026-12-07, `jrig-cli` v0.5.1 on 2026-10-27). Each release needs owner authorization.
Changes that reach users only through a release:

| Change | Repository | State |
|---|---|---|
| Escape scan keeps findings on large diffs; empty-scope and fixture fixes | Audit Harness | merged, not released |
| `gate-result/v1` reader schemas that tolerate later fields | Core | merged, not released |
| Revision binding (`expected-commit-sha`) and authentication failure classes | Gate | merged, not released |
| Refiner zero-variance fix, per-criterion calibration, `require_evaluated_dimensions` | J-Rig | merged, not released |

Docs, methods and CI changes are in effect on merge.

### Tracker state

Closed: the baseline; the compatibility matrix; the release-decision negative controls; the CI
Zod floor; per-package J-Rig drift reporting; the Audit Harness fixture id. In progress: the
single Beads home, the AAR template review, deterministic-gate proof, the
nothing-evaluated policy question. Open: filing corrections, the stale-work ledger, real-skill
execution and grading, dashboard ingest checks, the end-to-end run, the plan, and the readiness
decision. Two releases are tracked as open tasks: J-Rig packages against Core 0.12, and
consumers onto the Audit Harness release that carries the escape-scan fix.

## 3. Architecture and tradeoffs

*To be filled.* Decisions taken so far:

- Keep the prior evolution plan's phase numbering and do not reopen delivered work; treat its
  deferred agent-trajectory cluster as a gap-analysis input.
- Research runs alongside internal readiness, not after it, because the owner wants the plan
  shaped by the field. Chose this over "readiness first, research later" because a plan written
  without the external comparison would have to be redone.
- Strategic direction (owner, 2026-12-12): become the harness-neutral trust layer (signed,
  statistically sound, policy-gated evidence) and lead on rigor. Chose this over racing first-party
  and open-source harnesses feature for feature because running evaluations is commoditizing while
  signed, gated, statistically sound evidence is not offered by anyone we found.
- RL scope limited to eval-as-reward interoperability; no model training.
- All new evidence fields go through one reviewed additive contract release, because predicates
  become permanent at their first production signature.

## 4. Verification evidence

| Item | Result | Evidence |
|---|---|---|
| Baseline captured before any change | PASS | 001-RA-AUDT, captured read-only |
| Contract and artifact compatibility matrix | PASS, 4 defect issues filed | 004-RA-AUDT; daily dashboard ingest verifies all eight signed producers |
| Gates cannot pass on empty scope or lose findings (#248, #252) | Fixed on Audit Harness `main`; release pending | Audit Harness #286, #287 (new tests fail on the old code) |
| Release-decision negative controls on released Gate v1.1.0 | PASS (controls run); 4 gaps found and filed | `evidence/release-decision-controls-2026-12-12/`; `python3 -B check.py` re-runs it in CI (#77). Kind: fact |
| Revision binding and failure classes close two of those gaps | Merged; NOT RUN on a released Gate | Gate #128, #129; new tests fail with the change disabled. Kind: fact for the tests, inference for released behaviour |
| Filing audit of all seven repositories | PASS (matrix filed); corrections open | `python3 scripts/doc_filing_scan.py --members` on each `origin/main`, 2026-12-12. Kind: fact |
| Evidence contract vNext validated against two emitters | PASS for J-Rig; plugin-eval mapped from its documented fields only | Core #145. Kind: fact for J-Rig, claim for the plugin-eval field names (no paid run) |
| All other items | NOT RUN | — |

Provenance: each row names the revision (the PR's merge commit) and the command that produced it.

## 5. Issues and root causes

- Local checkouts of three member repositories still track a Beads export that the hooks rewrite
  with the whole shared store (see baseline §4). Root cause: the shared store is reached through a
  redirect, so any tracked export in a member repository is an export of everything. `main` is
  fixed; the stale checkouts are not yet.
- The escape scan dropped findings on diffs over 64 KB. `grep -q` exits at its first match, the
  piped `echo` then dies of SIGPIPE, and under `pipefail` the `if` read the failure as "no match".
  Every consumer still runs an affected version until the next Audit Harness release and sync.
- An Audit Harness test fixture claims the kernel's `gate-result/v1` id while holding the retired
  draft envelope, behind an allowlist whose stated reason no longer holds (004 §5).
- Two public repositories (umbrella, dashboard) have no GitHub-enforced required checks; the merge
  guard is the only enforcement. To be assessed in the gate-verification step.

## 6. Lessons learned

*To be filled.*

## 7. Operational impact, including cost

*To be filled.*

- **Recovery objectives:** *to be argued at close.*

## 8. Rollback procedure and validation

*To be filled.*

- **Last relevant restore drill:** *to be recorded at close.*

## 9. Next steps

Tracked in the modernization epic's child beads and the external-research epic.

**Open risks:**

| Risk | Owner | Trigger |
|---|---|---|
| Fixes are merged but not released, so consumers still run the affected versions | Owner (release authorization) | Any consumer relying on revision binding or the escape-scan fix before a release |
| The Gate allows evidence that evaluated nothing under a required gate unless the new policy field is set | Owner (decides the default) | A required gate emitting a pass with no evaluated dimension |
| Artifact binding is designed but not built | Platform | A release decided on evidence about different artifact bytes |
| Two public repositories rely on the merge guard, not GitHub-enforced checks | Owner | A merge outside `safe-merge` |
| The live skills checkout must be pulled after the template release | Owner of the live checkout | The template PR merging while other sessions hold uncommitted edits there |
