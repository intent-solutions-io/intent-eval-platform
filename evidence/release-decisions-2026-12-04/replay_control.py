"""Replay the unscored metadata control using the published signed cases."""
import argparse
import base64
import json

from run import ARMS, ROOT, digest, measure, sandbox

CONTROL = ROOT / "metadata-control"


def verify_control():
    receipt = json.loads((CONTROL / "receipt.json").read_text())
    cases = {}
    for name in ("baseline", "optional-stub"):
        path = CONTROL / name / "signed-rows.json"
        cases[name] = [json.loads(base64.b64decode(row["dsseEnvelope"]["payload"], validate=True))
                       for row in json.loads(path.read_text())["rows"]]
    baseline = cases["baseline"]
    changed = cases["optional-stub"]
    if len(baseline) != 2 or len(changed) != 2 or "metadata" in baseline[0]["predicate"]:
        raise ValueError("unexpected development baseline")
    if changed[0]["predicate"].pop("metadata", None) != {"provider": "stub"} or changed != baseline:
        raise ValueError("control must differ only in metadata.provider")
    rows = receipt["results"]
    expected = {(name, arm) for name in cases for arm in ARMS}
    if len(rows) != len(expected) or {(r["case"], r["arm"]) for r in rows} != expected:
        raise ValueError("incomplete development receipt")
    for row in rows:
        if row["packet_sha256"] != digest(CONTROL / row["case"] / "signed-rows.json"):
            raise ValueError("control receipt packet hash mismatch")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true", help="verify case difference and receipt hashes")
    args = parser.parse_args()
    for row in verify_control():
        if args.check_only:
            continue
        arm, name = row["arm"], row["case"]
        actual = measure(sandbox(arm, ROOT / ("gate" if arm == "intent" else "alternatives"),
                                 CONTROL / name, CONTROL / "config"))
        print(f"{name} {arm}: {actual['verdict']}")
        if (actual["verdict"], actual["exit"]) != (row["verdict"], row["exit"]):
            raise SystemExit("development control changed")
