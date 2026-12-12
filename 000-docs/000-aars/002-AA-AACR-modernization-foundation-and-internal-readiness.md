# 002-AA-AACR — Modernization Foundation and Internal Readiness after-action report

> **Status: IN PROGRESS — opened 2026-12-11, not final.** Sections are filled as the program runs;
> the final version is written at the readiness decision.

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
- **Template:** 000-AA-TMPL v1.0.0

## 1. Summary and business value

*In progress.* Starting point recorded in
[001-RA-AUDT](../001-RA-AUDT-modernization-baseline-and-authority-map.md).

## 2. Scope — planned, completed, deferred

Planned, in order:

1. Baseline and authority map, and this report opened. **Done 2026-12-11.**
2. In parallel: make the umbrella the single verified Beads home; review the AAR template;
   audit all seven repositories against `/doc-filing` v4.5; reconcile stale Beads, issues, PRs and
   branches into a ledger.
3. Technical verification: contract compatibility matrix; deterministic gates fail closed on
   missing tools, empty scopes and invalid input; execution and grading on real good and bad
   skills; release-decision negative controls; dashboard ingest trust checks.
4. The smallest end-to-end evaluation-to-release run, with a passing and a refused control.
5. Landscape research on evaluation, RL-environment and testing leaders, mapped against the
   platform as a ranked gap list (owner direction 2026-12-11: the plan is built around what the
   leaders do). **Done 2026-12-11** (landscape pass, 15 ranked gaps).
6. The modernization plan, ordered by dependency and tied to Beads. **Direction decided and strategy
   map created 2026-12-12:** [003-PP-PLAN](../003-PP-PLAN-platform-strategy-trust-layer-and-rigor.md),
   program issue #61, pillar issues #62–#72. It is final once the readiness findings are folded in.
7. Readiness decision with an independent review; this report finalized.

Deferred so far: nothing. The engineering context-layer program is a related, separate effort.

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
| All other items | NOT RUN | — |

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
