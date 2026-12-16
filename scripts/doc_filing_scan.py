#!/usr/bin/env python3
"""Classify every file under 000-docs/ against the /doc-filing v4.6 standard.

Each file lands in one class:

- ``compliant``
- ``needs-correction``: breaks a structural rule (filename shape, a code the
  standard does not list, uncoded or doubly nested folder, canonical ``000-*``
  doc nested or suffixed, non-AA doc in ``000-aars/``).
- ``exception``: a description longer than the standard's word limit. Without
  a baseline this is reported but does not fail, because the scanner cannot
  tell an existing file from a new one.
- ``legacy-frozen`` (only with ``--baseline``): a file with any finding that
  the repo's committed baseline lists. The owner froze the legacy names on
  2026-12-16 because renaming them breaks links; the baseline only shrinks.
- ``governed-elsewhere``: under a folder another process owns, listed in
  ``GOVERNED_ELSEWHERE`` for the repo (frozen evidence, tool-consumed trees).

With ``--baseline`` the scan is strict: any finding on a file the baseline does
not list is ``needs-correction``, including a long description, and a baseline
entry whose file is gone or now clean is reported as stale.

Repo-level findings: a missing ``000-INDEX.md`` and any NNN number reused by
two different documents (the sequence is global and never reused). A baseline
may freeze the numbers already reused.

Usage:
    python3 scripts/doc_filing_scan.py --path .            # this checkout's git index
    python3 scripts/doc_filing_scan.py --path . --repo intent-eval-dashboard
        # a member scanning itself, so its GOVERNED_ELSEWHERE rules apply
    python3 scripts/doc_filing_scan.py --path . --baseline 000-docs/.filing-baseline.json --check
        # what CI runs: new findings, new reuse and stale baseline entries fail
    python3 scripts/doc_filing_scan.py --path . --write-baseline 000-docs/.filing-baseline.json
        # freeze today's findings; an existing baseline can shrink but not grow
    python3 scripts/doc_filing_scan.py --members [--json OUT]
        # each member checkout's origin/main, located through ecosystem.json;
        # --members-root DIR when the checkouts live elsewhere

Exit 0 unless ``--check`` is given: then 1 when any file needs correction, the
index is missing, a number is reused or a baseline entry is stale. Exit 2 when
a baseline cannot be read: a gate that could not run has not passed.
"""

import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STANDARD = "4.6"
BASELINE_SCHEMA = "iep/doc-filing-baseline/v1"

# §4 and §5 of the standard (v4.6), verbatim.
TYPES = {
    "PP": "PROD PLAN RMAP BREQ FREQ SOWK KPIS OKRS",
    "AT": "ADEC ARCH DSGN APIS SDKS INTG DIAG SPEC DECR STND",
    "DC": "DEVN CODE LIBR MODL COMP UTIL",
    "TQ": "TEST CASE QAPL BUGR PERF SECU PENT",
    "OD": "OPNS DEPL INFR CONF ENVR RELS CHNG INCD POST",
    "LS": "LOGS WORK PROG STAT CHKP",
    "RA": "REPT ANLY AUDT REVW RCAS DATA METR BNCH",
    "MC": "MEET AGND ACTN SUMM MEMO PRES WKSP",
    "PM": "TASK BKLG SPRT RETR STND RISK ISSU",
    "DR": "REFF GUID MANL FAQS GLOS SOPS TMPL CHKL STND INDEX INDX",
    "UC": "USER ONBD TRNG FDBK SURV INTV PERS",
    "BL": "CNTR NDAS LICN CMPL POLI TERM PRIV",
    "RL": "RSRC LERN EXPR PROP WHIT CSES",
    "RR": "LAND INTL BIBL RUNB REFF",
    "AA": "AACR LESN PMRT REPT TMPL AUDT EVAL",
    "WA": "WFLW N8NS AUTO HOOK",
    "DD": "DSET CSVS SQLS EXPT",
    "MS": "MISC DRFT ARCH OLDV WIPS INDX",
    "PR": "PRDC",
    "TM": "MODL",
    "AD": "ADRD",
    "OP": "RUNB",
    "PL": "POLC",
    "RP": "",
}
TYPES = {cc: set(codes.split()) for cc, codes in TYPES.items()}

# Folders another process owns. Paths are relative to 000-docs/.
GOVERNED_ELSEWHERE = {
    "intent-eval-dashboard": ("evidence/",),
}

FILE = re.compile(
    r"^(?P<nnn>\d{3})(?P<sfx>[a-z]|-\d+)?-(?P<cc>[A-Z]{2})-(?P<type>[A-Z]{4,5})"
    r"-(?P<desc>[a-z0-9]+(?:-[a-z0-9]+)*)\.(?P<ext>[A-Za-z0-9]+)$"
)
FOLDER = re.compile(r"^\d{3}-(?P<cc>[A-Z]{2})-[a-z0-9]+(?:-[a-z0-9]+){0,2}$")
IGNORED = {".gitkeep", ".filing-baseline.json"}


def classify_file(rel, governed=()):
    """Return (class, [issues]) for one path relative to 000-docs/."""
    if any(rel.startswith(prefix) for prefix in governed):
        return "governed-elsewhere", []
    parts = rel.split("/")
    name = parts[-1]
    folder = parts[0] if len(parts) > 1 else None
    hard, soft = [], []
    if len(parts) > 2:
        hard.append("nested more than one level")
    if folder and folder != "000-aars":
        match = FOLDER.match(folder)
        if not match:
            hard.append(f"uncoded folder '{folder}'")
        elif match["cc"] not in TYPES:
            hard.append(f"folder category '{match['cc']}' not in standard")
    if rel == "000-INDEX.md":
        return "compliant", []
    match = FILE.match(name)
    if not match:
        hard.append("filename is not NNN-CC-ABCD-description.ext")
    else:
        cc, doc_type, nnn = match["cc"], match["type"], match["nnn"]
        if cc in TYPES and doc_type in TYPES[cc]:
            pass
        elif cc not in TYPES:
            hard.append(f"category '{cc}' not in standard")
        else:
            hard.append(f"type '{doc_type}' not listed for category {cc}")
        limit = 5 if nnn == "000" else 4
        words = len(match["desc"].split("-"))
        if words > limit:
            soft.append(f"description has {words} words (limit {limit})")
        if nnn == "000" and match["sfx"]:
            hard.append("suffix on a 000-* canonical doc")
        if nnn == "000" and folder:
            hard.append("000-* canonical doc nested in a folder")
        if folder == "000-aars" and cc != "AA":
            hard.append("non-AA doc in 000-aars/")
    if hard:
        return "needs-correction", hard + soft
    if soft:
        return "exception", soft
    return "compliant", []


def load_baseline(path):
    """Read a frozen-legacy baseline. A malformed file is an error, never 'no baseline'."""
    data = json.loads(Path(path).read_text())
    if not isinstance(data, dict) or data.get("schema") != BASELINE_SCHEMA:
        raise ValueError(f"{path}: schema must be {BASELINE_SCHEMA}")
    frozen, reused = data.get("frozen"), data.get("reused_numbers", [])
    for name, value in (("frozen", frozen), ("reused_numbers", reused)):
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            raise ValueError(f"{path}: {name} must be a list of strings")
        if len(set(value)) != len(value):
            raise ValueError(f"{path}: {name} lists an entry twice")
    if not all(v.startswith("000-docs/") for v in frozen):
        raise ValueError(f"{path}: every frozen path must start with 000-docs/")
    return {"frozen": set(frozen), "reused_numbers": set(reused)}


def scan(paths, repo="", baseline=None):
    """Classify a list of paths that all start with 000-docs/.

    With a ``baseline`` (see ``load_baseline``) the result is strict: a file with
    any finding is ``legacy-frozen`` when the baseline lists it and
    ``needs-correction`` otherwise, so a long description on a new file fails
    too. A baseline entry that no longer has a finding is ``stale``: the
    baseline may only shrink, so it has to be removed.
    """
    governed = GOVERNED_ELSEWHERE.get(repo, ())
    rows, stems = [], defaultdict(set)
    frozen = baseline["frozen"] if baseline else set()
    for path in sorted(paths):
        rel = path[len("000-docs/"):]
        if rel.split("/")[-1] in IGNORED:
            continue
        cls, issues = classify_file(rel, governed)
        if baseline is not None and cls in ("needs-correction", "exception"):
            cls = "legacy-frozen" if path in frozen else "needs-correction"
        rows.append({"path": path, "class": cls, "issues": issues})
        match = FILE.match(rel.split("/")[-1])
        if match and match["nnn"] != "000" and not match["sfx"] and cls != "governed-elsewhere":
            stems[match["nnn"]].add(f"{match['cc']}-{match['type']}-{match['desc']}")
    reused = {nnn: sorted(docs) for nnn, docs in stems.items() if len(docs) > 1}
    stale = []
    if baseline is not None:
        with_findings = {row["path"] for row in rows if row["class"] == "legacy-frozen"}
        stale = sorted(frozen - with_findings)
        stale += sorted(f"reused number {nnn}" for nnn in baseline["reused_numbers"] - set(reused))
        reused = {nnn: docs for nnn, docs in reused.items() if nnn not in baseline["reused_numbers"]}
    counts = defaultdict(int)
    for row in rows:
        counts[row["class"]] += 1
    return {
        "repo": repo,
        "files": len(rows),
        "has_index": "000-docs/000-INDEX.md" in paths,
        "reused_numbers": reused,
        "stale_baseline": stale,
        "counts": dict(sorted(counts.items())),
        "rows": rows,
    }


def tree(checkout, ref=None):
    """Paths under 000-docs/ at ``ref``, or in the git index when ``ref`` is None."""
    cmd = ["ls-files"] if ref is None else ["ls-tree", "-r", "--name-only", ref]
    out = subprocess.run(
        ["git", "-C", str(checkout), *cmd, "--", "000-docs"],
        capture_output=True, text=True, check=True,
    ).stdout
    return [line for line in out.splitlines() if line]


def failed(report):
    return bool(
        report["counts"].get("needs-correction") or not report["has_index"]
        or report["reused_numbers"] or report.get("stale_baseline")
    )


def baseline_from(report):
    """The baseline that freezes exactly what ``report`` (scanned without one) found."""
    return {
        "schema": BASELINE_SCHEMA,
        "standard": STANDARD,
        "frozen": [r["path"] for r in report["rows"] if r["class"] in ("needs-correction", "exception")],
        "reused_numbers": sorted(report["reused_numbers"]),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--path", type=Path, help="scan the git index of this checkout")
    target.add_argument("--members", action="store_true", help="scan every member's origin/main")
    parser.add_argument(
        "--members-root", type=Path, default=ROOT,
        help="directory holding the umbrella and member checkouts (default: this repo)",
    )
    parser.add_argument(
        "--repo",
        help="with --path: the repo being scanned, so its GOVERNED_ELSEWHERE rules apply "
             "(default: the umbrella)",
    )
    parser.add_argument(
        "--baseline", type=Path,
        help="with --path: frozen legacy list; files it names are legacy-frozen, every other "
             "finding fails, and an entry with no finding left is stale",
    )
    parser.add_argument(
        "--write-baseline", type=Path,
        help="with --path: write the baseline that freezes today's findings; refuses to add "
             "an entry to a baseline that already exists",
    )
    parser.add_argument("--json", type=Path, help="write the full report here")
    parser.add_argument("--check", action="store_true", help="exit 1 on any finding")
    args = parser.parse_args(argv)

    manifest = json.loads((ROOT / "ecosystem.json").read_text())
    known = ["intent-eval-platform", *(r["name"] for r in manifest["repos"])]
    if args.repo and not args.path:
        parser.error("--repo applies only with --path")
    if args.repo and args.repo not in known:
        parser.error(f"--repo must be one of: {', '.join(known)}")
    if (args.baseline or args.write_baseline) and not args.path:
        parser.error("--baseline and --write-baseline apply only with --path")
    if args.baseline and args.write_baseline:
        parser.error("--baseline and --write-baseline cannot be combined")
    baseline = None
    if args.baseline:
        try:
            baseline = load_baseline(args.baseline)
        except (OSError, ValueError) as err:
            print(f"doc-filing: cannot use baseline: {err}", file=sys.stderr)
            return 2
    if args.path:
        targets = [(args.repo or "intent-eval-platform", args.path, None)]
    else:
        base = args.members_root
        targets = [("intent-eval-platform", base, "origin/main")] + [
            (r["name"], base / (r.get("checkout_dir") or r["name"]), "origin/main")
            for r in manifest["repos"]
        ]
    reports = []
    for name, checkout, ref in targets:
        report = scan(tree(checkout, ref), name, baseline)
        reports.append(report)
        counts = " ".join(f"{k}={v}" for k, v in report["counts"].items())
        print(
            f"{name:<26} files={report['files']:<4} index={'yes' if report['has_index'] else 'NO'} "
            f"reused={len(report['reused_numbers'])} {counts}"
        )
        if args.check or baseline is not None:
            for row in report["rows"]:
                if row["class"] == "needs-correction":
                    print(f"  needs-correction: {row['path']}: {'; '.join(row['issues'])}")
            for nnn, docs in report["reused_numbers"].items():
                print(f"  reused number {nnn}: {', '.join(docs)}")
            for entry in report["stale_baseline"]:
                print(f"  stale baseline entry (remove it; the baseline only shrinks): {entry}")
            if not report["has_index"]:
                print("  missing 000-docs/000-INDEX.md")
    if args.write_baseline:
        new = baseline_from(reports[0])
        if args.write_baseline.exists():
            try:
                old = load_baseline(args.write_baseline)
            except (OSError, ValueError) as err:
                print(f"doc-filing: cannot read the existing baseline: {err}", file=sys.stderr)
                return 2
            added = sorted(set(new["frozen"]) - old["frozen"]) + sorted(
                f"reused number {n}" for n in set(new["reused_numbers"]) - old["reused_numbers"]
            )
            if added:
                print("doc-filing: refusing to grow the baseline with:", file=sys.stderr)
                for entry in added:
                    print(f"  {entry}", file=sys.stderr)
                return 1
        args.write_baseline.write_text(json.dumps(new, indent=1) + "\n")
        print(f"baseline: {len(new['frozen'])} frozen file(s), "
              f"{len(new['reused_numbers'])} reused number(s) -> {args.write_baseline}")
    if args.json:
        args.json.write_text(json.dumps(reports, indent=1) + "\n")
    return 1 if args.check and any(failed(r) for r in reports) else 0


if __name__ == "__main__":
    sys.exit(main())
