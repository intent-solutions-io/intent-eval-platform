# 001-RA-AUDT — Modernization baseline and authority map

This is the starting snapshot for the Intent Eval Platform's modernization and internal-readiness
program. It records where each of the seven repositories stood **before anything was changed**,
and which document or system is authoritative for each kind of fact. Later work is measured
against it. It is a dated snapshot: re-verify before reusing any number.

- **Captured:** 2026-12-11, read-only (fetch, list and inspect only).
- **Program:** Modernization Foundation and Internal Readiness (Beads epic, umbrella store).
- **After-action report:** [000-aars/002](000-aars/002-AA-AACR-modernization-foundation-and-internal-readiness.md)
  (open, in progress).
- **Filing standard:** `/doc-filing` v4.5; after-action report template 000-AA-TMPL v1.0.0.

## 1. Repository baseline

`main` heads are `origin/main` at capture time. "Local checkout" is the maintainer's shared
checkout inside the umbrella directory, which other agent sessions also use.

| Repository | `main` head | Latest release | Published version(s) | Local checkout vs `main` |
|---|---|---|---|---|
| intent-eval-platform (umbrella) | `b7b560c` | none (untagged by design) | n/a | in sync |
| intent-eval-core | `2d219c0` | v0.12.1 (2026-12-02) | `@intentsolutions/core` 0.12.1 | 26 behind |
| intent-eval-lab | `58f1462` | v0.3.0 (2026-06-08) | git tag only | detached, 47 behind / 18 local-only commits |
| intent-audit-harness | `a56f9dc` | v3.0.0 (2026-12-07) | `@intentsolutions/audit-harness` 3.0.0 | 73 behind |
| j-rig-skill-binary-eval | `c82d5b3` | jrig-cli v0.5.1 (2026-10-27); tag rollout-gate-v2.3.0 | `jrig-cli` 0.5.1, `refiner` 0.5.1, `refiner-core` 0.5.1, `rollout-gate` 2.3.0, `pr-comment` 2.1.0 | on a feature branch, 36 behind |
| intent-rollout-gate | `3774a1c` | v1.1.0 (2026-12-07) | git tag (Action, committed `dist/`) | 37 behind |
| intent-eval-dashboard | `2d764db` | none | `0.1.0-pre` (untagged) | on a feature branch, 103 behind |

All seven repositories are public. The public dashboard site answered HTTP 200 at capture; its
deployed build was not traced to a commit (see §5).

## 2. Merge gates

| Repository | Required checks enforced by GitHub on `main` | Notes |
|---|---|---|
| umbrella | none (rulesets block deletion and non-fast-forward only) | The merge guard's repository list carries its required-check set; `safe-merge` enforces it, GitHub does not |
| core | 7 | |
| lab | 13 | admins enforced, linear history |
| audit-harness | 18 | |
| j-rig | 8 | |
| rollout-gate | 7 | |
| dashboard | none (rulesets block deletion and non-fast-forward only) | same as umbrella: guard-enforced only |

## 3. Open work at capture

| Repository | Open PRs | Of which dependency bumps | Open issues |
|---|---|---|---|
| umbrella | 0 | 0 | 13 |
| core | 2 | 2 | 2 |
| lab | 8 | 4 | 22 |
| audit-harness | 8 | 6 | 3 |
| j-rig | 11 | 10 | 5 |
| rollout-gate | 10 | 9 | 0 |
| dashboard | 4 | 3 | 1 |

Five of the non-dependency PRs are the same instructions-file correction (one per member repo),
green and awaiting the owner. Dependency bumps make up 34 of 43 open PRs; they are the single
largest stale-work category for the reconciliation step.

Beads (shared store, by `repo:` label): open — core 5, lab 9, audit-harness 3, j-rig 5,
rollout-gate 3, dashboard 3; umbrella-labelled beads are dominated by the two newly planned
programs. Several in-progress beads carry an `owner-decision` label (dashboard evidence integrity,
a decision-record reconciliation, a kernel-versus-marketplace measurement); they are **held** and
this program must not resolve them on the owner's behalf.

## 4. Beads and documentation topology

- **One store.** The umbrella and every member redirect to a single Beads store one directory above
  the umbrella; nothing is initialised per repository. Records are told apart by mandatory
  `repo:` labels.
- **Tracked Beads files on `main`:** core and dashboard track only `.beads/redirect`. Lab,
  audit-harness, j-rig and rollout-gate also track Beads config, README and git hook scripts. No
  repository tracks a store export on `main`.
- **Stale-checkout hazard (action required before any commit there).** The local lab, audit-harness
  and j-rig checkouts sit at commits from before the export was untracked, so git still tracks
  `.beads/issues.jsonl` there and the Beads hooks keep rewriting it with the whole shared store.
  Committing from those checkouts as they stand would publish it again. They must be refreshed to
  `main` (by whoever owns the work on them) before use.
- **Documentation:** every member has `AGENTS.md` and a tracked `CLAUDE.md`. `000-docs/` sizes:
  lab 126, j-rig 55, core 15, audit-harness 15, rollout-gate 13, dashboard 3, umbrella 0 before
  this document. Lab and j-rig exceed the ~50-file threshold where the filing standard allows
  numbered nesting; whether they should nest is for the filing audit.
- **Filing standard source.** The canonical `/doc-filing` skill (private skills repository) is v4.5;
  its reference standard and after-action template are byte-identical to the installed copy. The
  installed `SKILL.md` description line still says v4.4 (its version field says 4.5.0). Reported,
  not changed here.

## 5. What could not be inspected

- Which commit the public dashboard is serving (only reachability was checked).
- Plane tracker state for the platform projects.
- Whether the Beads Dolt history has been pushed to its remote since the last session.
- Uncommitted work inside other sessions' temporary worktrees (about 25 across the members); they
  were listed, not opened, and none were touched.

## 6. Authority map

| Fact | Authoritative source | Not authoritative |
|---|---|---|
| Which repositories form the platform, their roles and pins | umbrella `README.md` and `ecosystem.json` | member READMEs, instructions files |
| Machine-readable contracts (Evidence Bundle, `gate-result/v1`, schemas) | intent-eval-core | any vendored copy elsewhere |
| Methodology, normative specs, decision records | intent-eval-lab `specs/` and `000-docs/` | — |
| Released versions | GitHub Releases and the npm registry | `package.json` in a stale checkout |
| Cross-repo changelog | generated `CHANGELOG.md` (never hand-edited) | — |
| Task state | the shared Beads store (Dolt); GitHub issues mirror it | `issues.jsonl` exports |
| Prior cross-repo plan | lab `000-docs/112` (evolution plan) and its Beads epic | — |
| This program | the modernization Beads epic, this baseline, and the AAR in `000-aars/` | chat history |
| Merge permission | required checks on the exact head, merged through `safe-merge` | reviewer bots (advisory) |
| Filing rules and AAR shape | `/doc-filing` v4.5 and 000-AA-TMPL v1.0.0 (canonical skill copy) | local snapshots |

## 7. Reconciliation with the prior evolution plan

The evolution plan (lab `000-docs/112`) delivered its repo and integration epics: 20 of its child
records are closed. Its own epic record is still open, and one child cluster — evaluating
tool-using agent trajectories (trap-task batteries, trajectory artifacts, error-abort, two-ref
comparison, scripted user replies, hardened execution container, fake provider server, refiner
reversibility) — is **deferred**, not abandoned. This program keeps the plan's phase numbering and
does not reopen delivered work. The deferred trajectory cluster is an input to the modernization
plan's gap analysis, alongside the external landscape research.
