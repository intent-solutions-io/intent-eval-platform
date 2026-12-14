#!/usr/bin/env python3
"""Classify every file under 000-docs/ against the /doc-filing v4.5 standard.

Each file lands in one class:

- ``compliant``
- ``needs-correction``: breaks a structural rule (filename shape, unknown
  code with no platform registration, uncoded or doubly nested folder,
  canonical ``000-*`` doc nested or suffixed, non-AA doc in ``000-aars/``).
- ``exception``: an accepted, documented deviation. That is a platform house
  code listed in ``HOUSE_CODES`` (awaiting registration in the standard), or a
  description longer than the standard's word limit on a file that already
  exists (renaming would break links; new files must comply).
- ``governed-elsewhere``: under a folder another process owns, listed in
  ``GOVERNED_ELSEWHERE`` for the repo (frozen evidence, tool-consumed trees).

Repo-level findings: a missing ``000-INDEX.md`` and any NNN number reused by
two different documents (the sequence is global and never reused).

Usage:
    python3 scripts/doc_filing_scan.py --path .            # this checkout's git index
    python3 scripts/doc_filing_scan.py --path . --repo intent-eval-dashboard
        # a member scanning itself, so its GOVERNED_ELSEWHERE rules apply
    python3 scripts/doc_filing_scan.py --members [--json OUT]
        # each member checkout's origin/main, located through ecosystem.json;
        # --members-root DIR when the checkouts live elsewhere

Exit 0 always, unless ``--check`` is given: then 1 when any file needs
correction, the index is missing, or a number is reused.
"""

import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# §4 and §5 of the standard, verbatim.
TYPES = {
    "PP": "PROD PLAN RMAP BREQ FREQ SOWK KPIS OKRS",
    "AT": "ADEC ARCH DSGN APIS SDKS INTG DIAG",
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
    "AA": "AACR LESN PMRT REPT TMPL",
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

# Codes the platform uses on purpose that v4.5 does not list. Registering them
# in the canonical standard is an owner decision; until then they are a
# documented exception, not a filing error.
HOUSE_CODES = {
    "RR": {"*"},  # research and reconnaissance category, any type
    "AT": {"SPEC", "DECR", "STND"},
    "AA": {"AUDT", "EVAL"},
}

# Folders another process owns. Paths are relative to 000-docs/.
GOVERNED_ELSEWHERE = {
    "intent-eval-dashboard": ("evidence/",),
}

FILE = re.compile(
    r"^(?P<nnn>\d{3})(?P<sfx>[a-z]|-\d+)?-(?P<cc>[A-Z]{2})-(?P<type>[A-Z]{4,5})"
    r"-(?P<desc>[a-z0-9]+(?:-[a-z0-9]+)*)\.(?P<ext>[A-Za-z0-9]+)$"
)
FOLDER = re.compile(r"^\d{3}-(?P<cc>[A-Z]{2})-[a-z0-9]+(?:-[a-z0-9]+){0,2}$")
IGNORED = {".gitkeep"}


def house_code(cc, doc_type):
    allowed = HOUSE_CODES.get(cc, set())
    return "*" in allowed or doc_type in allowed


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
        elif match["cc"] not in TYPES and not house_code(match["cc"], "*"):
            hard.append(f"folder category '{match['cc']}' not in standard")
        elif match["cc"] not in TYPES:
            soft.append(f"house category '{match['cc']}' on folder")
    if rel == "000-INDEX.md":
        return "compliant", []
    match = FILE.match(name)
    if not match:
        hard.append("filename is not NNN-CC-ABCD-description.ext")
    else:
        cc, doc_type, nnn = match["cc"], match["type"], match["nnn"]
        if cc in TYPES and doc_type in TYPES[cc]:
            pass
        elif house_code(cc, doc_type):
            soft.append(f"house code {cc}-{doc_type}")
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


def scan(paths, repo=""):
    """Classify a list of paths that all start with 000-docs/."""
    governed = GOVERNED_ELSEWHERE.get(repo, ())
    rows, stems = [], defaultdict(set)
    for path in sorted(paths):
        rel = path[len("000-docs/"):]
        if rel.split("/")[-1] in IGNORED:
            continue
        cls, issues = classify_file(rel, governed)
        rows.append({"path": path, "class": cls, "issues": issues})
        match = FILE.match(rel.split("/")[-1])
        if match and match["nnn"] != "000" and not match["sfx"] and cls != "governed-elsewhere":
            stems[match["nnn"]].add(f"{match['cc']}-{match['type']}-{match['desc']}")
    reused = {nnn: sorted(docs) for nnn, docs in stems.items() if len(docs) > 1}
    counts = defaultdict(int)
    for row in rows:
        counts[row["class"]] += 1
    return {
        "repo": repo,
        "files": len(rows),
        "has_index": "000-docs/000-INDEX.md" in paths,
        "reused_numbers": reused,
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
        report["counts"].get("needs-correction") or not report["has_index"] or report["reused_numbers"]
    )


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
    parser.add_argument("--json", type=Path, help="write the full report here")
    parser.add_argument("--check", action="store_true", help="exit 1 on any finding")
    args = parser.parse_args(argv)

    manifest = json.loads((ROOT / "ecosystem.json").read_text())
    known = ["intent-eval-platform", *(r["name"] for r in manifest["repos"])]
    if args.repo and not args.path:
        parser.error("--repo applies only with --path")
    if args.repo and args.repo not in known:
        parser.error(f"--repo must be one of: {', '.join(known)}")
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
        report = scan(tree(checkout, ref), name)
        reports.append(report)
        counts = " ".join(f"{k}={v}" for k, v in report["counts"].items())
        print(
            f"{name:<26} files={report['files']:<4} index={'yes' if report['has_index'] else 'NO'} "
            f"reused={len(report['reused_numbers'])} {counts}"
        )
    if args.json:
        args.json.write_text(json.dumps(reports, indent=1) + "\n")
    return 1 if args.check and any(failed(r) for r in reports) else 0


if __name__ == "__main__":
    sys.exit(main())
