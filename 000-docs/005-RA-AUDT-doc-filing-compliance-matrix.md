# 005-RA-AUDT — Document-filing compliance across the seven repositories

This matrix records how every file under `000-docs/` in the umbrella and the six member
repositories measures against the `/doc-filing` v4.5 standard. It also records what is corrected,
what is accepted as a documented exception, and what needs an owner decision. It is a dated
snapshot: re-run the scanner before reusing any number.

- **Captured:** 2026-12-12, read-only, from `origin/main` of each repository.
- **Program:** Modernization Foundation and Internal Readiness (the doc-filing audit task).
- **Reproduce:**

  ```bash
  python3 scripts/doc_filing_scan.py --members --json /tmp/doc-filing.json
  ```

  The command needs the member checkouts beside the umbrella, fetched. Run
  `python3 scripts/doc_filing_scan.py --path .` to check one checkout.

## 1. Classes

| Class | Meaning |
|---|---|
| **compliant** | Meets every rule. |
| **exception** | A documented, accepted deviation. It is one of two things: a platform house code from §3, or a description longer than the word limit on a file that already exists. |
| **needs-correction** | Breaks a structural rule: the filename shape, an unknown code, an uncoded or doubly nested folder, a misplaced `000-*` doc, or a non-AA doc in `000-aars/`. |
| **governed-elsewhere** | Under a folder another process owns. Today that is only the dashboard's frozen `evidence/` tree. |

Two findings apply to a whole repository: a missing `000-INDEX.md`, and an `NNN` reused by two
different documents. The standard says the sequence is global and is never reused.

## 2. Matrix

| Repository | Files | Compliant | Exception | Needs correction | Governed elsewhere | Index | Reused numbers |
|---|---:|---:|---:|---:|---:|---|---|
| umbrella | 6 | 2 | 4 | 0 | 0 | added here | none |
| Core | 22 | 1 | 15 | 6 | 0 | yes | none |
| Lab | 188 | 6 | 120 | 62 | 0 | yes | `040` |
| Audit Harness | 17 | 0 | 9 | 8 | 0 | **missing** | none |
| J-Rig | 96 | 3 | 32 | 61 | 0 | yes | `010` |
| Gate | 16 | 2 | 9 | 5 | 0 | yes | `012` |
| Dashboard | 18 | 0 | 5 | 1 | 12 | **missing** | none |

The umbrella row is after this change. Its four exceptions are descriptions longer than four
words.

## 3. Platform house codes (registered in v4.6 on 2026-12-16)

Every member repository uses some codes that the v4.5 master tables do not list. Counts are
files across all seven repositories:

| Code | Used for | Files |
|---|---|---:|
| `AT-SPEC` | Normative specifications | 68 |
| `AT-DECR` | Decision records. The `exec-decision-council` skill also mandates this code. | 36 |
| `AT-STND` | Platform standards | 12 |
| `AA-AUDT` | Audits | 10 |
| `AA-EVAL` | Evaluation reports | 5 |
| `RR-*` | Research and reconnaissance, a category the standard does not list | 18 |

These codes are deliberate and consistent, and other documents cite them. The scanner treats them
as a documented exception, not a filing error. Whether to register them in the canonical standard
is decision **F1** in §6.

## 4. Findings that need correction

### 4.1 Uncoded or doubly nested folders

| Repository | Folder | Files | Why it matters |
|---|---|---:|---|
| Lab | `audit/` | 46 | Two levels deep, and named for a doc type, which §3.1.2 bans. |
| J-Rig | `epics/` | 11 | Uncoded. |
| J-Rig | `references/` | 25 | Uncoded and doubly nested. |
| J-Rig | `templates/` | 8 | Uncoded and doubly nested. |

These folders are also wired into each repository's tooling: link-check, prettier, vale, typos and
review configuration. Moving one needs a source-to-destination map and those configs repaired in
the same change, so each is a separate per-repository task.

### 4.2 Filename shape and unlisted types (legacy)

There are 53 legacy files. Their faults fall into four patterns:

- **Three- or six-letter types.** `DR-RFC` appears in Core, Lab and Dashboard, including Core 017
  filed on 2026-12-12. There are also `AT-AAR`, `DR-DESIGN` and `PP-PRD`.
- **Dots or capitals in descriptions.** Examples are `release-v0.1.0` and `iep-P3`.
- **Types not listed for their category.** Examples are `OD-REPT` (eight J-Rig epic reports),
  `RL-REPT`, `DR-BRIEF`, `DR-GAPS`, `DR-BAND`, `DR-FIND`, `AT-RPRT`, `PP-BCASE`, `PP-UJRN`,
  `OD-STAT` and `TQ-SOPS`.
- **Unnumbered Lab files.** `FUTURE.md`, `SAK-INDEX.md`, `SOLO-DECISIONS.md` and five
  `trace-intel-*` files.

Only 2 of the 53 have no inbound reference anywhere on the platform. Most are cited by their
repository's index, and many by other repositories. `FUTURE.md` alone is cited in 32 files across
all six members. GitHub does not redirect a renamed file, and the Lab is public, so a rename breaks
external links. Treatment is decision **F2**.

### 4.3 Reused numbers (legacy)

| Repository | Number | Documents |
|---|---|---|
| Lab | `040` | `AT-DECR-internal-testing-dashboard-basicauth-override`, `PP-PLAN-audit-trio-comprehensive` |
| J-Rig | `010` | `AT-SPEC-eval-spec-and-contract-guide`, `TQ-SOPS-audit-harness-baseline` |
| Gate | `012` | `AT-SPEC-canonical-dashboard-evidence`, `PP-PLAN-incoming-evidence-verification` |

Renumbering would change identifiers that other documents cite. These three are recorded as
exceptions. Each sequence continues from its highest number, and no number is reused again.

## 5. Corrections made or filed

| Item | Status |
|---|---|
| Umbrella `000-INDEX.md` | Added in this change. |
| A reproducible scanner, `scripts/doc_filing_scan.py` | Added in this change. A unit test keeps the umbrella itself free of findings. |
| Audit Harness and Dashboard `000-INDEX.md` | Filed as per-repository tasks. These are additive and break no links. |
| Lab `audit/` and the three J-Rig folders | Filed as per-repository tasks. Each needs a source-to-destination map plus a config repair. |
| New documents | From now on, use listed codes: `AT-DSGN` for a design RFC, `AA-REPT` for an evaluation report, and `RA-AUDT` for an audit. Keep descriptions to four words, lowercase, with no dots. |

## 6. Owner decisions

Both decisions were made by the owner on 2026-12-16.

- **F1 — House codes: registered.** `RR` (Research & Reconnaissance, with types `LAND`, `INTL`,
  `BIBL`, `RUNB`, `REFF`), `AT-SPEC`, `AT-DECR`, `AT-STND`, `AA-AUDT` and `AA-EVAL` are listed in
  the canonical standard from v4.6. Files that use them are compliant as named, so the §2
  "Exception" column now counts only over-long descriptions.
- **F2 — Legacy names: frozen.** The legacy misnamed files stay as they are, because renaming
  them breaks links other documents and outside readers rely on. Each repository commits the list
  at `000-docs/.filing-baseline.json`. The list can only shrink: a new file is never added, and an
  entry whose file is renamed or removed must be deleted from it.

### 6.1 How the standard is enforced on new documents

`scripts/doc_filing_scan.py --path . --baseline 000-docs/.filing-baseline.json --check` fails when:

- a document that is not in the baseline has any finding, including a description over the word
  limit;
- a number is reused that the baseline does not already record;
- a baseline entry no longer has a finding (it is stale and must be removed);
- `000-INDEX.md` is missing, or the baseline cannot be read.

The umbrella runs it in its required lint job. Each member repository calls
`.github/workflows/doc-filing-reusable.yml` pinned to a commit of this repository, with its own
committed baseline.

The folder moves in §4.1 are still corrections to make, not exceptions. Until each one lands, its
files sit in that repository's baseline and leave it in the same change that moves them.
