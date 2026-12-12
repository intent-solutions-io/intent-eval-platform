# 003-PP-PLAN — Platform strategy: the trust layer, built on statistical rigor

The Intent Eval Platform will become the harness-neutral layer that turns any evaluation run into
**signed, statistically sound, policy-gated evidence**. J-Rig remains the reference harness, and it
leads on statistics, validated judges and held-out evaluation sets. This document records the
direction, the evidence behind it, the rules it must respect, and the strategy map that delivers it.

- **Decided:** 2026-12-12, by the owner, after a landscape review of evaluation, reinforcement-learning
  (RL) and testing leaders (public sources, accessed 2026-12-11) and a code-level inventory of all six
  platform repositories.
- **Status:** active strategy. It is the modernization plan for the
  [readiness program (#59)](https://github.com/intent-solutions-io/intent-eval-platform/issues/59),
  and it is finalized when that program's readiness evidence is folded in.
- **Strategy map:** program issue
  [#61](https://github.com/intent-solutions-io/intent-eval-platform/issues/61) and pillar issues
  #62–#72, each mirrored to Beads.

## 1. Where the field is (December 2026)

- **Running evaluations is becoming a commodity.**
  - Claude Code ships a first-party `claude plugin eval`. It runs with and without the plugin, repeats
    each case three times, grades with judges, sets CI exit codes and pins models.
  - SkillsBench, which runs on the open BenchFlow and Harbor tooling, measures whether agent skills help.
    Curated skills helped (+16.2 percentage points); skills the model wrote for itself did not (−1.3).
  - Inspect is the common harness for government and independent evaluators.
- **Rigor is the leaders' baseline.** Repeated trials with confidence intervals, pass^k, judges
  calibrated against humans, held-out sets, a reference solution for every task, and transcript
  review for reward hacking are standard practice at METR, Terminal-Bench, Ai2 and in Anthropic's
  published guidance.
- **Evals now double as RL environments.** Prime Intellect's `verifiers` environments and OpenAI's
  graders both serve as evaluations and as reward functions.
- **Nobody signs results.** We found no widely adopted way to bind a numeric evaluation result to the
  computation that produced it, and no one gating releases on signed evidence plus a declared policy.

## 2. Where we are

**Strengths (keep and build on):**

- Signed, transparency-log-anchored evidence using an in-toto predicate. It is verified at ingest and,
  since rollout gate v1.1.0, row by row at the gate.
- Release decisions (ship, no-ship or advisory) made from signed bundles by a declarative policy.
- Deterministic gates that stop AI agents weakening a repository's tests: hash-pinning, escape-scan,
  credential checks, recomputed report arithmetic, and measured false-positive rates for the gates
  themselves.
- A contracts-first kernel, plus established rules: fail closed, be honest about coverage, and never
  publish an aggregate pass percentage.
- More rigor machinery than the signed path uses:
  - intervals and balanced sampling in the generic suite runner;
  - re-grading;
  - cost budgets;
  - a two-arm with/without-skill baseline;
  - judge replay against human labels.

**Weaknesses (what this strategy fixes):**

- The rigor sits beside the signed decision, not inside it:
  - A signed skill evaluation runs each case once.
  - The gate reads no intervals.
  - The baseline is optional, is a yes/no per criterion, and can be skipped for promotion.
- Judges are not validated against human agreement statistics.
- No held-out split. No reference solutions or agent-free sanity runs. No scanning of agent
  transcripts for gaming.
- No ingestion of external formats (plugin eval, Harbor/BenchFlow, Inspect, Every Eval Ever).
- Runs are not containerized, model aliases are accepted, and the rollout export carries no reward.
- Four findings from the 2026-09 adversarial audit of the trust root are still open.

## 3. The decision

1. **Direction:** be the trust layer, built on statistical rigor. Do not race the harness market
   feature for feature. Rejected alternatives:
   - "best skill-eval harness": it competes with free first-party tooling;
   - "both with equal weight": it splits a small team across two fronts.
2. **RL scope:** eval-as-reward interoperability only. Our graders become usable as reward functions,
   with one scoring definition shared by the evaluation, the refiner and the gate. No model training.
3. **Audience order:** our own skill releases, then client delivery, then standards and research, then
   the open-source community.

This continues existing doctrine rather than replacing it: "the notary, not the judge" (lab research
079), the governed-judgment layer "above harnesses" (lab DR-109), and "every validator emits an
Evidence Bundle" (lab DR-010).

## 4. Rules the strategy must respect

- **No aggregate score.** No skill-level rollup, leaderboard or headline statistic. Statistics are
  per criterion and per task × configuration × model cell (lab DR-035 C3, DR-103 B6).
- **Predicates are one-way doors.** They freeze at their first production signature (DR-064,
  DR-085/086), and identities stay on `evals.intentsolutions.io` (DR-004). So **every new evidence
  field goes through one reviewed, additive contract release**, designed against at least two emitters
  (DR-018) and reviewed by the decision council before release.
- **Evidence is append-only.** Raw runs are immutable, and corrections are new bundles.
- **Scope limits:**
  - No in-tree harness (DR-109).
  - No skill-generation product. Blueprint A's Phase D re-open trigger is self-generated-skill lift
    above +8 percentage points, and this strategy builds the instrument that measures it.
- **Readiness first.** No external-framework expansion before the readiness decision.
- **Held owner decisions stay with the owner.**
- **No partner or client is named publicly without written consent.**

## 5. Strategy map

| Pillar | Issue | Goal | Wave |
|---|---|---|---|
| E0 Direction and doctrine | #62 | Lab decision record plus methods for statistics, judge validity, task validity and held-out splits | 0 (now) |
| E1 Evidence contract vNext | #63 | One reviewed additive contract for statistics, baselines, judge cards, splits, pins, flags, lineage, cost; council review; Core release | 1 |
| E2 Statistics in the decision | #64 | Repeated trials and per-criterion intervals signed; gate thresholds on the lower bound and pass^k | 2 |
| E3 What a skill adds | #65 | Paired numeric uplift with intervals; policy can require it; self-generated-skill arm as the Phase D instrument | 2 |
| E4 Judges you can trust | #66 | Human gold sets with at least two annotators; signed judge cards with agreement statistics; gate refuses missing or stale cards | 2 |
| E5 Valid tasks, no gaming | #67 | Reference solution and null run per case; dev and held-out splits; trajectory scanner; checklist lint; suite roles | 2 |
| E6 Clean, pinned runs | #68 | Resolved model pins; hardened containers and recorded tool replays; lineage-based re-grading | 2 |
| E7 Harden the trust root | #69 | Signed gate decision rows; pinned signing supply chain; two-party trust-root control; public verification procedure | 0–1 |
| E8 Harness-neutral ingest | #70 | Provenance-labelled ingest; adapters for plugin eval, Harbor/BenchFlow and Inspect; Every Eval Ever export; SkillsBench demonstration | 3 |
| E9 Eval-as-reward | #71 | Rewards in the rollout export; one rubric as a `verifiers` environment; one grader digest across all paths | 3 |
| E10 Prove it | #72 | Dogfood our releases; client evidence pack; signed-result standard proposal; public methods and transcripts; benchmark re-run | 2–3 |

**Waves:**

- **0** starts now.
- **1** waits for the readiness program's contract compatibility matrix.
- **2** waits for the contract release and the readiness program's proof that the gates fail closed.
- **3** waits for the readiness decision.

The trust-root pillar runs from the start, because a trust layer is only as strong as its signing chain.

## 6. Gap traceability

Every gap from the landscape review maps to a pillar or to a stated reason it needs none.

| # | Gap | Where it is addressed |
|---|---|---|
| 1 | Statistics inside the gate decision | E2 (method in E0, fields in E1) |
| 2 | With/without-skill uplift as the primary skill metric | E3. A two-arm baseline already exists; E3 makes it numeric, interval-backed and enforceable |
| 3 | Judges validated against humans | E4 |
| 4 | Refiner overfitting control | E5 held-out split; E9 keeps held-out cases out of rewards |
| 5 | Transcript scanning for reward hacking | E5 trajectory scanner |
| 6 | Reference solution and agent-free sanity run per task | E5 |
| 7 | Interoperable task formats | E8 adapters (we ingest; we do not replace other harnesses) |
| 8 | Clean-room isolation and pinning per trial | E6 |
| 9 | Interoperable results schema | E8 export; E10 standards proposal |
| 10 | Human annotation workflow | E4 gold sets, using an external annotation tool |
| 11 | Suite lifecycle and saturation retirement | E5 suite roles; saturation detection already exists |
| 12 | Environments as versioned artifacts and RL rewards | E9 (interop only, by decision) |
| 13 | Per-sample transcripts published with scores | E10, redacted and signed by digest |
| 14 | Cost accounting and partial-run semantics | Largely present (budgets, refused partial runs); the signed fields are in E1 |
| 15 | Re-scoring without re-running, under immutability | Present in the suite runner; E6 extends it to signed runs through lineage |

## 7. How we will know it worked

- Our own skill releases ship only through a gate that reads:
  - intervals;
  - measured uplift;
  - a fresh judge card;
  - held-out evidence.
- The gate's false-block and false-ship rates are measured and published.
- At least two outside harness formats become signed, gated evidence without a second scoring
  definition.
- A stranger can verify any published result from public documentation alone.
- The release-decision benchmark, re-run with statistics, shows the new pillars change decisions that
  single runs got wrong. If it does not, we say so.
