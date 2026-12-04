#!/usr/bin/env python3
"""Execute the published release entry. Stdout is reserved for its verdict."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

DIST_SHA256 = "4a9328d9af1a2cfc4e65127ad5efc44544277619b67934e6f740342a32bd9f92"
DIST = Path(__file__).resolve().parent / ".cache/gate-v1.0.0.cjs"


def action_outputs(raw):
    lines = iter(raw.splitlines())
    outputs = {}
    for line in lines:
        name, marker, delimiter = line.partition("<<")
        if not marker or not name or not delimiter:
            raise ValueError("invalid GitHub Action output header")
        fields = []
        for value in lines:
            if value == delimiter:
                break
            fields.append(value)
        else:
            raise ValueError("incomplete GitHub Action output")
        if name == "decision" and name in outputs:
            raise ValueError("duplicate decision output")
        outputs[name] = "\n".join(fields)
    return outputs


def main():
    if len(sys.argv) != 2 or not os.environ.get("H2H_CONFIG"):
        raise ValueError("usage: H2H_CONFIG=PROTECTED_DIR python3 arm.py CASEDIR")
    case = Path(sys.argv[1]).resolve(strict=True)
    config = Path(os.environ["H2H_CONFIG"]).resolve(strict=True)
    if not case.is_dir() or not config.is_dir() or config == case or case in config.parents:
        raise ValueError("protected configuration must be outside the producer case directory")
    policy_text = (config / "policy.json").read_text(encoding="utf-8")
    trust_text = (config / "trust.json").read_text(encoding="utf-8")
    policy = json.loads(policy_text)
    trust = json.loads(trust_text)
    if policy != {"required_gates": ["bench:ci:build", "bench:ci:test"], "forbid_decisions": ["fail", "error"]}:
        raise ValueError("protected config does not contain the registered release policy")
    if not isinstance(trust, dict) or trust.get("kind") != "key" or not trust.get("publicKeyPem") or not trust.get("keyHint"):
        raise ValueError("protected signer configuration is missing its synthetic public-key identity")
    if hashlib.sha256(DIST.read_bytes()).hexdigest() != DIST_SHA256:
        raise ValueError("published release executable checksum mismatch")
    node = shutil.which("node")
    if not node:
        raise ValueError("Node runtime unavailable")
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "action-output"
        output.touch()
        env = {
            "PATH": os.environ.get("PATH", os.defpath),
            "HOME": tmp,
            "GITHUB_OUTPUT": str(output),
            "INPUT_BUNDLE-PATH": str(case / "signed-rows.json"),
            "INPUT_VERIFICATION-POLICY-JSON": trust_text,
            "INPUT_POLICY-JSON": policy_text,
            "INPUT_FAIL-ON-BLOCK": "false",
        }
        result = subprocess.run([node, str(DIST)], env=env, cwd=tmp,
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=40)
        if result.returncode:
            raise ValueError("Action process failed before returning a usable result")
        details = action_outputs(output.read_text(encoding="utf-8"))
        decision = details.get("decision")
        if decision not in ("allow", "block"):
            raise ValueError("missing or invalid Action verdict")
        print(decision)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"Gate adapter error: {error}", file=sys.stderr)
        sys.exit(2)
