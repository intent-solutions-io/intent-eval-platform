"""Check Gate v1.0.0 against the dated study and the separate metadata control."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "release-decisions-2026-12-04"
sys.path.insert(0, str(STUDY / "gate"))
from arm import DIST, DIST_SHA256, action_outputs


def decision(case, config, policy):
    with tempfile.TemporaryDirectory() as workspace:
        output = Path(workspace) / "outputs"
        output.touch()
        subprocess.run(
            ["node", str(DIST)], cwd=workspace, check=True, timeout=40, stdout=subprocess.DEVNULL,
            env={
                "PATH": os.environ["PATH"], "HOME": workspace, "GITHUB_OUTPUT": str(output),
                "INPUT_BUNDLE-PATH": str(case / "signed-rows.json"),
                "INPUT_VERIFICATION-POLICY-JSON": (config / "trust.json").read_text(),
                "INPUT_POLICY-JSON": policy.read_text(), "INPUT_FAIL-ON-BLOCK": "false",
            },
        )
        return action_outputs(output.read_text())["decision"]


def check():
    if hashlib.sha256(DIST.read_bytes()).hexdigest() != DIST_SHA256:
        raise ValueError("unexpected Action distribution")
    owner_policy = HERE / "policy.json"
    control = STUDY / "metadata-control"
    for name in ("baseline", "optional-stub"):
        for policy, expected in [(control / "config/policy.json", "allow" if name == "baseline" else "block"),
                                 (owner_policy, "allow")]:
            actual = decision(control / name, control / "config", policy)
            if actual != expected:
                raise ValueError(f"{name}, {policy}: expected {expected}, got {actual}")
            print(f"{name} | {policy.relative_to(HERE.parent)} | {actual}")
    rows = json.loads((STUDY / "truth.json").read_text())["cases"]
    for row in rows:
        actual = decision(STUDY / "cases" / row["id"], STUDY / "config", owner_policy)
        if actual != row["expected"]:
            raise ValueError(f"{row['id']}: expected {row['expected']}, got {actual}")
    print(f"Matched all {len(rows)} original owner decisions under the explicit policy.")


if __name__ == "__main__":
    check()
