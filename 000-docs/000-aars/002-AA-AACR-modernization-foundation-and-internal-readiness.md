# 002-AA-AACR — Modernization Foundation and Internal Readiness after-action report

> **Status: IN PROGRESS — opened 2026-12-11, last updated 2026-12-17, not final.** Sections are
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
- **Template:** 000-AA-TMPL v1.2.0 (from 2026-12-17; the seven delivery states in §2 replace
  v1.1.0's four)

## 1. Summary and business value

*In progress.* Starting point recorded in
[001-RA-AUDT](../001-RA-AUDT-modernization-baseline-and-authority-map.md).

Position on 2026-12-17: the three corrective releases the owner authorized on 2026-12-16 are
published and independently verified (Audit Harness 3.1.0, Core 0.13.0, Rollout Gate library 2.4.0
and Action v1.2.0). The large-diff escape-scan fix runs in all five first-party consumers. On the
released Gate, a release decision that binds the revision and artifact and requires evaluated
dimensions now refuses all four kinds of evidence that v1.1.0 let through. Still open: real-skill
execution and grading, the end-to-end run, the Beads store split, and the readiness decision.

## 2. Scope — planned, completed, deferred

Planned, in order:

1. Baseline and authority map, and this report opened. **Done 2026-12-11.**
2. In parallel: make the umbrella the single verified Beads home; review the AAR template;
   audit all seven repositories against `/doc-filing` v4.5; reconcile stale Beads, issues, PRs and
   branches into a ledger. **Filing audit matrix filed 2026-12-12. Filing standard enforced on new
   documents in all seven repositories, with a frozen legacy baseline, 2026-12-16. AAR template
   v1.2.0 merged 2026-12-16. Beads split rehearsed 2026-12-16; cutover waits on owner decisions.**
3. Technical verification: contract compatibility matrix; deterministic gates fail closed on
   missing tools, empty scopes and invalid input; execution and grading on real good and bad
   skills; release-decision negative controls; dashboard ingest trust checks. **Compatibility
   matrix and release-decision controls done 2026-12-12; controls re-run on the released Gate
   v1.2.0 2026-12-17.**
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

### Repositories and revisions covered (2026-12-13 to 2026-12-17)

| Repository | Pull requests (merge commit) |
|---|---|
| umbrella | #80 (`e9a4dda`), #81 (`633b641`), #82 (`b61ad05`), #83 (`5196b4a`), #84 (`71e69de`), #85 (`4cc2960`), #86 (`845237b`) |
| Core | #146 (`34db99d`), #147 (`35e060d`), #148 (`0d3385d`), #149 (`04783e2`), #150 (`075d616`) |
| Lab | #439 (`9c7e53e`), #452 (`38942bd`), #453 (`bf9df02`), #454 (`ab5b7b1`), #455 (`e58ceff`), #456 (`f93d17c`), #457 (`027cc26`), #458 (`5283b45`), #459 (`3c98886`), #462 (`ad686b3`) |
| Audit Harness | #280 (`91c5f50`), #282 (`1772cbd`), #292 (`033e2d2`), #296 (`5683856`), #297 (`bb0b5a4`), #298 (`e5bf076`) |
| J-Rig | #499 (`e076bab`), #509 (`7bd5b52`), #517 (`63b786e`), #518 (`3fd7edb`), #519 (`b16bd87`), #520 (`bef1ba91e7892bb1fe77d741bb7b0aca4e490ba7`), #521 (`8543f02`) |
| Gate | #121 (`382db32`), #130 (`40b9428`), #138–#141, #142 (`bfee7f8`), #150 (`5653ca0`), #151 (`7169de3`), #152 (`a04758e`), #153 (`a7f6c39`) |
| Dashboard | #135 (`d186d66`), #139 (`4c1466f`), #140 (`592213f`), #141 (`d532802`), #142 (`4d4effb`), #143 (`5e3b14b`) |
| AAR template (private skills repository) | #74, template v1.2.0 |

Releases published (all from tags on merged commits, each with provenance):

| Release | Tag commit | Published | Verified independently by |
|---|---|---|---|
| `@intentsolutions/audit-harness` 3.1.0 (npm, crates.io, signed installer assets) | `bb0b5a4` | 2026-12-16 | registry tarball equal to the tagged source; npm signature and SLSA provenance naming the tag and commit; release assets checked with the harness verifier |
| `@intentsolutions/core` 0.13.0 (npm, PyPI) | `0d3385d` | 2026-12-16 | npm tarball and PyPI sdist equal to the tagged source; provenance names the tag and commit |
| `@intentsolutions/rollout-gate` 2.4.0 (npm) | `8543f02` | 2026-12-16 | tarball sha512 equals the provenance subject; provenance names the publish workflow at the tag and commit; clean install run on the frozen controls |
| Intent Rollout Gate Action v1.2.0 (alias `v1` moved) | `a04758e` | 2026-12-17 | `dist/index.js` pinned by SHA-256 and run on the 19 frozen controls (`evidence/release-decision-controls-2026-12-16/`) |

Not released, by decision: J-Rig `refiner-core`, `refiner` and `jrig-cli`. Their `main` differs from
the published 0.5.1 in ways that are not corrective (a new Core peer range, a nullable usage field,
a removed fallback in `refine score`). Publishing them is a feature release and needs an owner
decision.

### Delivery state on 2026-12-12 (superseded)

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

### Delivery state on 2026-12-17

Seven states per template v1.2.0. A row is at the furthest state it has reached; every state to
its left is also reached.

| Item | Repository | Proposed | Implemented | Tested | Merged | Published | Adopted by consumers | Independently verified |
|---|---|---|---|---|---|---|---|---|
| Escape scan keeps findings on large diffs | Audit Harness | ✓ | ✓ | ✓ | ✓ | 3.1.0 | all five first-party consumers (Lab #455, Core #150, Dashboard #142, Gate #142, J-Rig #519); each ran a large-diff negative control that passes on the old version and fails on 3.1.0 | ✓ |
| Forward-compatible reader schemas | Core | ✓ | ✓ | ✓ | ✓ | 0.13.0 | Dashboard #143, Gate #151, J-Rig #520 (rollout-gate library and `@j-rig/core`); J-Rig CLI on `main` only | ✓ (registry bytes); dashboard's first production regenerate on the new code not yet observed |
| `require_evaluated_dimensions` policy field | J-Rig (rollout-gate library) | ✓ | ✓ | ✓ | ✓ | 2.4.0 | Gate v1.2.0; first-party production policy in the Gate repository | ✓ |
| Revision and artifact binding | Gate | ✓ | ✓ | ✓ | ✓ | v1.2.0 | Gate's own reusable release workflow (#153) | ✓ (19 frozen controls, production profile) |
| Escape-scan gate on dashboard changes | Dashboard | ✓ | — | — | — | — | — | — |
| Reader for signed bundle metadata | Core | ✓ | — | — | — | — | — | — |
| Evidence contract vNext, revision 2 (draft namespace) | Core | ✓ | ✓ | ✓ | in review (Core #151) | — reserved: production signing is the owner's | — | adversarial review running |
| Advisory Brain lane for CI | umbrella | ✓ | ✓ | ✓ (stub only) | ✓ (#85) | n/a | waits for an owner-issued token | — |
| Filing enforcement on new documents | all seven | ✓ | ✓ | ✓ | ✓ | n/a | in effect on merge | ✓ (scanner run per repository) |
| Trust-root two-party control | Lab (standard) | ✓ | standard written (#456), configuration prepared | — | standard merged | n/a | not active: needs a second authorized human | — |

### Tracker state

On 2026-12-17: the corrective releases, consumer adoption of the escape-scan fix, and the
release-decision controls on the released Gate are recorded on their beads. Open and waiting on the
owner: the Beads store split, J-Rig feature releases, the Decision Record ledger, the trust-root
second approver, and the Brain CI token.

On 2026-12-12: closed: the baseline; the compatibility matrix; the release-decision negative controls; the CI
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
- Owner direction 2026-12-16 on the evidence contract: an additive `measurement` object on
  `gate-result/v1`; `judge-card/v1` and `split-manifest/v1`; an independently signed case ledger
  referenced by content digest; controlled, versioned reason codes; size limits from measured
  workloads; strict producers and forward-compatible readers. The first production signature stays
  with the owner. Recorded in Lab #453 (council record 132).
- Corrective releases only, in dependency order: harness, then Core readers, then the J-Rig
  rollout-gate library, then the Gate Action. Chose to hold the other J-Rig packages over
  publishing them as a "corrective" 0.5.2 from `main`, because `main` carries breaking changes for
  their callers.
- New Gate features are opt-in for callers in a minor release (revision and artifact binding, the
  evaluated-dimensions field). First-party production policies opt in. Chose this over changing
  defaults because a minor release must not change decisions for callers who change nothing; the
  defaults move in a future major.
- One loosening is accepted in that minor release: a row with an unknown later predicate field now
  decides on its known fields instead of blocking, as DR-064 requires of a v1 reader.
- Evidence contract vNext lives in a draft namespace with draft identifiers, so emitters and the gate
  can validate against it without minting a permanent identifier.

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
| Audit Harness 3.1.0 escape-scan fix reaches consumers | PASS in all five | Per consumer, a diff over 300 KB with a skip marker: exit 0 on the old version, exit 1 on 3.1.0 (Lab #455, Core #150, Dashboard #142, Gate #142, J-Rig #519). Kind: fact |
| Released packages equal their tagged source | PASS for the four releases | §2 release table. Kind: fact |
| Release-decision negative controls on released Gate v1.2.0 | PASS: production profile closes all four v1.1.0 gaps; compatibility profile unchanged except the intended loosening | `evidence/release-decision-controls-2026-12-16/`, re-run in CI by `release-decision-evidence.yml` (#86). Kind: fact |
| Lab required link check verifies links | PASS after fix: 0 of 2,093 links verified before, 380 relative links after, with a floor guard | Lab #459. Kind: fact |
| Real-skill execution and grading | NOT RUN | Plan and spend ledger prepared; no model spend yet |
| End-to-end evaluation-to-release run | NOT RUN | — |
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
- A required check that checked nothing: the Lab's link check excluded every relative link, so it
  passed on 2,093 excluded links and zero verified. Root cause: an exclusion meant for absolute
  file URLs matched every relative link once offline mode rewrote them. Fixed with a floor guard.
- The Lab's Decision Record ledger covers 21 of 31 records and its verify step fails. Root cause:
  six ledgered records were later edited (a formatter pass, a tooling cross-reference block, one
  rewritten status line), and nothing in CI ran the verify. Waits on an owner decision.
- J-Rig `main` drifted from its published packages with breaking changes, so a "corrective"
  release of the CLI and refiner was not possible. Root cause: no release since 2026-10-27 while
  `main` kept moving.
- A privacy-related finding in task tracking is handled privately with the owner.

## 6. Lessons learned

- A gate that runs is not a gate that checks. The link check and the release-decision gaps had the
  same shape: green, and evaluating nothing. Every required gate now needs a negative control that
  fails it.
- "Merged" overstated the escape-scan fix for days. Separating published, adopted and
  independently verified (template v1.2.0) is what exposed that consumers still ran the old
  scanner.
- Holding new behaviour behind opt-in inputs let a minor release close the gaps for first-party
  callers without changing decisions for anyone else.

## 7. Operational impact, including cost

- **Model spend:** USD 0.00 of the USD 50 the owner authorized for real-skill validation. Every run
  so far used offline fixtures.
- **Releases:** four, all with provenance, none with a breaking change for existing callers.

- **Recovery objectives:** *to be argued at close.*

## 8. Rollback procedure and validation

- **Gate Action:** callers pinned to `v1.1.0` or to commit `06210a4` are unaffected. To roll back
  callers of the `v1` alias, move `v1` back to `e906c09` (owner action; the release workflow only
  advances it).
- **npm releases:** a bad version is deprecated (`npm deprecate`) and superseded by a patch; npm does
  not allow republishing a version.
- **Merged changes:** revert the squash commit in the owning repository.

- **Last relevant restore drill:** *to be recorded at close.*

## 9. Next steps

Tracked in the modernization epic's child beads and the external-research epic.

**Open risks:**

| Risk | Owner | Trigger |
|---|---|---|
| External Gate callers stay exposed to wrong-revision, wrong-artifact and nothing-evaluated evidence until they opt in | Owner (decides when defaults change) | A caller on `v1` that passes no binding input |
| J-Rig CLI and refiner on npm still read evidence with the old schemas | Owner (feature release decision) | A CLI user reading a row from a later producer |
| Dashboard's reader change has not run in production yet | Platform | The next scheduled regenerate |
| Decision Record ledger is not verified | Owner (restore or re-base decision) | An edit to a ledgered record |
| Two public repositories rely on the merge guard, not GitHub-enforced checks | Owner | A merge outside `safe-merge` |
| The live skills checkout must be pulled after the template release | Owner of the live checkout | The template PR merging while other sessions hold uncommitted edits there |
