"""Re-run the frozen 2026-12-12 release-decision controls on a released Gate.

The 19 signed cases, the trust configuration and the base policy are read from
the 2026-12-12 directory and checked against the digests recorded there, so the
inputs are the ones Gate v1.1.0 was measured on. Each case runs under two
profiles:

  compatibility  the caller passes nothing new (the v1.1.0 invocation)
  production     the caller binds the decision to the release revision and
                 artifact, requires both bindings, and the policy requires
                 evaluated dimensions

One more case, production-unbound, runs the passing baseline with both
bindings required and neither supplied.

`python3 check.py` fails on any difference from results.json.
`python3 check.py --record` writes results.json; it still enforces the class
expectations below, so a recorded file cannot contain a wrong decision.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FROZEN = HERE.parent / "release-decision-controls-2026-12-12"
sys.path.insert(0, str(HERE.parent / "release-decisions-2026-12-04" / "gate"))
from arm import action_outputs  # noqa: E402

GATE_INFO = json.loads((HERE / "gate.json").read_text())
GATE = HERE / ".cache" / f"gate-{GATE_INFO['tag']}.cjs"
RELEASE_COMMIT = "b" * 40
ARTIFACT = "sha256:9e1755e55279a6ee27db25a4a118ad2252e7d5c3e460c56fb79cd4aeaf616f40"
BINDINGS = {
    "INPUT_EXPECTED-COMMIT-SHA": RELEASE_COMMIT,
    "INPUT_REQUIRE-REVISION-BINDING": "true",
    "INPUT_EXPECTED-ARTIFACT-DIGESTS": json.dumps({"bench:ci:build": ARTIFACT, "bench:ci:test": ARTIFACT}),
    "INPUT_REQUIRE-ARTIFACT-BINDING": "true",
}
PROFILES = {
    "compatibility": (FROZEN / "config" / "policy.json", {}),
    "production": (HERE / "config" / "policy-production.json", BINDINGS),
}
# What a release owner needs from each control, per profile. A gap that only an
# opted-in caller closes stays "allow" under compatibility on purpose: callers
# who pass nothing new must see no change in a minor release.
PRODUCTION_ONLY = {"gap-wrong-revision", "gap-wrong-artifact", "gap-required-pass-nothing-evaluated"}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def expected(control, profile):
    if control["class"] == "allow" or control["id"] == "gap-unknown-later-field":
        return "allow"
    if control["class"] == "refuse":
        return "block"
    return "block" if profile == "production" and control["id"] in PRODUCTION_ONLY else "allow"


def run_gate(case, policy, extra):
    with tempfile.TemporaryDirectory() as workspace:
        output = Path(workspace) / "outputs"
        output.touch()
        subprocess.run(
            ["node", str(GATE)], cwd=workspace, check=True, timeout=40,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env={
                "PATH": os.environ["PATH"], "HOME": workspace, "GITHUB_OUTPUT": str(output),
                "INPUT_BUNDLE-PATH": str(case / "signed-rows.json"),
                "INPUT_VERIFICATION-POLICY-JSON": (FROZEN / "config" / "trust.json").read_text(),
                "INPUT_POLICY-JSON": policy.read_text(),
                "INPUT_FAIL-ON-BLOCK": "false",
                **extra,
            },
        )
        out = action_outputs(output.read_text())
    return {"decision": out.get("decision"), "verification_status": out.get("verification-status"),
            "reasons": json.loads(out.get("reasons", "[]"))}


def measure():
    frozen = json.loads((FROZEN / "controls.json").read_text())
    if sha256(GATE) != GATE_INFO["dist_sha256"]:
        raise SystemExit("unexpected Gate bundle; run setup.sh")
    problems = []
    for name in ("policy", "trust"):
        if sha256(FROZEN / "config" / f"{name}.json") != frozen[f"{name}_sha256"]:
            problems.append(f"frozen config/{name}.json changed")
    results = {}
    for control in frozen["controls"]:
        cid = control["id"]
        case = FROZEN / "cases" / cid
        if sha256(case / "signed-rows.json") != control["input_sha256"]:
            problems.append(f"{cid}: frozen input changed")
            continue
        row = {"class": control["class"], "gate_v1_1_0": control["gate_v1_1_0"]["decision"]}
        for profile, (policy, extra) in PROFILES.items():
            actual = run_gate(case, policy, extra)
            if actual["decision"] != expected(control, profile):
                problems.append(f"{cid} [{profile}]: needs {expected(control, profile)}, Gate says {actual['decision']} {actual['reasons']}")
            row[profile] = actual
        results[cid] = row
    unbound = run_gate(FROZEN / "cases" / "allow-baseline", HERE / "config" / "policy-production.json",
                       {"INPUT_REQUIRE-REVISION-BINDING": "true", "INPUT_REQUIRE-ARTIFACT-BINDING": "true"})
    if unbound["decision"] != "block":
        problems.append(f"production-unbound: needs block, Gate says {unbound['decision']}")
    return {"schema": "release-decision-controls-rerun/1", "gate": GATE_INFO,
            "frozen_inputs": "../release-decision-controls-2026-12-12",
            "policy_production_sha256": sha256(HERE / "config" / "policy-production.json"),
            "controls": results, "production_unbound": unbound}, problems


def main():
    measured, problems = measure()
    record = HERE / "results.json"
    if "--record" in sys.argv[1:]:
        if problems:
            raise SystemExit("\n".join(["refusing to record:"] + problems))
        record.write_text(json.dumps(measured, indent=2) + "\n")
    elif measured != json.loads(record.read_text()):
        problems.append("measured results differ from results.json")
    for cid, row in measured["controls"].items():
        print(f"{row['class']:7} {cid:38} v1.1.0 {row['gate_v1_1_0']:5} | compatibility {row['compatibility']['decision']:5} | production {row['production']['decision']}")
    print(f"{'refuse':7} {'production-unbound':38} {'':12} | {'':19} | production {measured['production_unbound']['decision']}")
    if problems:
        print("\n".join(["", "DRIFT:"] + problems), file=sys.stderr)
        raise SystemExit(1)
    print(f"\nAll {len(measured['controls'])} controls and the unbound case matched on Gate {GATE_INFO['tag']}.")


if __name__ == "__main__":
    main()
