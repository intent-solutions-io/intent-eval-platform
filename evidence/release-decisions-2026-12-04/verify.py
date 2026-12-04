"""Verify the released study offline, optionally checking an outside replay."""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path

from score import ARMS, summarize

ROOT = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_digest(path, expected):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == expected, f"digest mismatch: {path.name}")


def read_rows(path):
    rows = []
    for line in path.read_text().splitlines():
        row = json.loads(line)
        verdict, status = row["verdict"], row["exit"]
        require(type(row["round"]) is int, "invalid round")
        require(verdict in ("allow", "block", "error"), "invalid verdict")
        require(status is None or type(status) is int, "invalid exit status")
        if verdict != "error":
            require(status == 0, "adjudication requires successful exit")
        for field in ("wall_seconds", "cpu_user_seconds", "cpu_system_seconds"):
            value = row[field]
            if value is None and field != "wall_seconds" and verdict == "error":
                continue
            require(type(value) in (int, float) and math.isfinite(value) and value >= 0,
                    f"invalid timing: {field}")
        rows.append(row)
    return rows


def verify(replay=None, show_score=False):
    manifest = json.loads((ROOT / "freeze.json").read_text())
    check_digest(ROOT / "custodian.json", manifest["custodian_commitment"])
    for path, expected in manifest["sources"].items():
        check_digest(ROOT / path, expected)
    for case, expected in manifest["cases"].items():
        check_digest(ROOT / "cases" / case / "signed-rows.json", expected)
    for name, expected in manifest["config"].items():
        check_digest(ROOT / "config" / name, expected)
    check_digest(ROOT / "truth.json", manifest["truth_sha256"])
    truth = json.loads((ROOT / "truth.json").read_text())
    check_digest(ROOT / "requirement.txt", truth["requirement_sha256"])
    raw = ROOT / "records.jsonl"
    check_digest(raw, (ROOT / "records.sha256").read_text().split()[0])
    rows = read_rows(raw)
    report = summarize(rows, truth, manifest)
    require(report == json.loads((ROOT / "summary.json").read_text()), "scorecard differs from raw records")
    print(f"Verified {len(rows)} recorded decisions, inputs, frozen sources and scorecard.")
    if replay is None:
        return
    received = read_rows(replay)
    rounds = {r["round"] for r in received}
    require(rounds in ({1}, {1, 2}), "supply a complete first round or both rounds")
    expected = set(itertools.product(ARMS, manifest["cases"], rounds))
    reference = {(r["arm"], r["case"], r["round"]): r for r in rows}
    seen = set()
    if show_score:
        require(rounds == {1, 2}, "a timing scorecard requires both rounds")
    for r in received:
        key = r["arm"], r["case"], r["round"]
        require(key in expected and key not in seen, f"unexpected or repeated observation: {key}")
        seen.add(key)
        for field in ("packet_sha256", "verdict", "exit"):
            require(r[field] == reference[key][field], f"replay differs: {key} {field}")
    require(seen == expected, "missing replay observations")
    print(f"Matched {len(seen)} replay observations including exit status.")
    if show_score:
        print(json.dumps(summarize(received, truth, manifest), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path, nargs="?")
    parser.add_argument("--score", action="store_true", help="also score a validated two-round replay")
    args = parser.parse_args()
    if args.score and args.replay is None:
        parser.error("--score requires a replay file")
    verify(args.replay, args.score)
