"""Re-run the 2026-12-12 release-decision negative controls and fail on any drift.

Checks, in order: the pinned Gate v1.1.0 bundle checksum, the policy and trust
checksums, every case input checksum, the Gate's decision, verification status
and exact reasons for every control, and the independent per-row trace.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "release-decisions-2026-12-04" / "gate"))
from arm import action_outputs  # noqa: E402

GATE = HERE / ".cache" / "gate-v1.1.0.cjs"
EXPECTED_CLASS_DECISION = {"allow": "allow", "refuse": "block"}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_gate(case):
    with tempfile.TemporaryDirectory() as workspace:
        output = Path(workspace) / "outputs"
        output.touch()
        subprocess.run(
            ["node", str(GATE)], cwd=workspace, check=True, timeout=40,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env={
                "PATH": os.environ["PATH"], "HOME": workspace, "GITHUB_OUTPUT": str(output),
                "INPUT_BUNDLE-PATH": str(case / "signed-rows.json"),
                "INPUT_VERIFICATION-POLICY-JSON": (HERE / "config" / "trust.json").read_text(),
                "INPUT_POLICY-JSON": (HERE / "config" / "policy.json").read_text(),
                "INPUT_FAIL-ON-BLOCK": "false",
            },
        )
        out = action_outputs(output.read_text())
    return {"decision": out.get("decision"), "verification_status": out.get("verification-status"),
            "reasons": json.loads(out.get("reasons", "[]"))}


def check():
    manifest = json.loads((HERE / "controls.json").read_text())
    problems = []
    if sha256(GATE) != manifest["gate"]["dist_sha256"]:
        raise SystemExit("unexpected Gate bundle; run setup.sh")
    for name in ("policy", "trust"):
        if sha256(HERE / "config" / f"{name}.json") != manifest[f"{name}_sha256"]:
            problems.append(f"config/{name}.json changed")
    traces = {}
    for line in subprocess.run(["node", str(HERE / "trace.cjs")], check=True,
                               capture_output=True, text=True).stdout.splitlines():
        row = json.loads(line)
        traces[row["id"]] = row["rows"]
    cases = sorted(p.name for p in (HERE / "cases").iterdir())
    listed = sorted(c["id"] for c in manifest["controls"])
    if cases != listed:
        problems.append(f"cases on disk {cases} differ from controls listed {listed}")
    for control in manifest["controls"]:
        cid = control["id"]
        case = HERE / "cases" / cid
        if sha256(case / "signed-rows.json") != control["input_sha256"]:
            problems.append(f"{cid}: input changed")
            continue
        expected_by_class = EXPECTED_CLASS_DECISION.get(control["class"])
        if expected_by_class and control["gate_v1_1_0"]["decision"] != expected_by_class:
            problems.append(f"{cid}: manifest records {control['gate_v1_1_0']['decision']} for a {control['class']} control")
        if control["class"] == "gap" and not control.get("tracking"):
            problems.append(f"{cid}: gap without tracking")
        actual = run_gate(case)
        if actual != control["gate_v1_1_0"]:
            problems.append(f"{cid}: expected {control['gate_v1_1_0']}, got {actual}")
        if traces.get(cid) != control["independent_trace"]:
            problems.append(f"{cid}: trace {traces.get(cid)} differs from {control['independent_trace']}")
        failing = [t for t in control["independent_trace"] if t != "ok"]
        print(f"{control['class']:7} {cid:38} {actual['decision']:5} {actual['verification_status'] or '-':8} "
              f"{'; '.join(failing) or 'all rows ok'}")
    if problems:
        print("\n".join(["", "DRIFT:"] + problems), file=sys.stderr)
        raise SystemExit(1)
    gaps = sum(c["class"] == "gap" for c in manifest["controls"])
    print(f"\nAll {len(manifest['controls'])} controls matched; {gaps} are recorded gaps with tracking.")


if __name__ == "__main__":
    check()
