"""Run the preregistered two rounds. Does not open the answer key."""

import argparse
import hashlib
import json
import os
import random
import re
import subprocess
import time
from pathlib import Path

ARMS = ("intent", "promptfoo", "deepeval")
ROOT = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sandbox(arm, source, packet, config):
    cmd = [
        "bwrap", "--unshare-all", "--die-with-parent", "--new-session",
        "--clearenv", "--setenv", "HOME", "/tmp/home", "--setenv", "PATH", "/usr/bin:/bin",
        "--setenv", "LANG", "C.UTF-8", "--setenv", "TZ", "UTC",
        "--setenv", "H2H_CONFIG", "/config", "--ro-bind", "/usr", "/usr",
        "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--dir", "/tmp/home",
    ]
    for name in ("bin", "lib", "lib64", "sbin"):
        path = Path("/") / name
        if path.is_symlink():
            cmd += ["--symlink", os.readlink(path), str(path)]
        elif path.is_dir():
            cmd += ["--ro-bind", str(path), str(path)]
    cmd += [
        "--ro-bind", str(source), "/arm", "--ro-bind", str(source), str(source),
        "--ro-bind", str(packet), "/case", "--ro-bind", str(config), "/config",
        "--chdir", "/tmp", "--", "/usr/bin/time", "-q", "-f", "\nH2H_CPU %U %S", "/bin/sh", f"/arm/run-{arm}.sh", "/case",
    ]
    return cmd


def measure(cmd):
    cpu_user = cpu_system = None
    start = time.perf_counter_ns()
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=120)
        status = proc.returncode
        message = proc.stderr.decode(errors="replace")
        message, _, metrics = message.rstrip().rpartition("\n")
        fields = metrics.split()
        if len(fields) == 3 and fields[0] == "H2H_CPU":
            cpu_user, cpu_system = map(float, fields[1:])
        verdict = {b"allow": "allow", b"block": "block"}.get(proc.stdout.removesuffix(b"\n"))
        if status != 0 or verdict is None:
            verdict = "error"
    except subprocess.TimeoutExpired:
        status, verdict, message = None, "error", "120 second timeout"
    elapsed = (time.perf_counter_ns() - start) / 1e9
    result = dict(verdict=verdict, exit=status, wall_seconds=elapsed,
                  cpu_user_seconds=cpu_user, cpu_system_seconds=cpu_system)
    if verdict == "error":
        result["diagnostic"] = message[-600:]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cases", type=Path, default=ROOT / "cases")
    parser.add_argument("--config", type=Path, default=ROOT / "config")
    parser.add_argument("--intent", type=Path, default=ROOT / "gate")
    parser.add_argument("--alternatives", type=Path, default=ROOT / "alternatives")
    args = parser.parse_args()
    config = args.config.resolve()
    inputs = sorted(args.cases.resolve().iterdir())
    if len(inputs) != 24 or not all(re.fullmatch(r"[\w-]+", p.name) and
            {x.name for x in p.iterdir()} == {"signed-rows.json"} for p in inputs):
        parser.error("expected 24 opaque directories each containing only signed-rows.json")
    manifest = json.loads((ROOT / "freeze.json").read_text())
    for path in inputs:
        if digest(path / "signed-rows.json") != manifest["cases"].get(path.name):
            parser.error("input differs from preregistered digest")
    for name in ("policy.json", "trust.json"):
        if digest(config / name) != manifest["config"][name]:
            parser.error("protected config differs from preregistered digest")
    sources = {"intent": args.intent.resolve(), "promptfoo": args.alternatives.resolve(),
               "deepeval": args.alternatives.resolve()}
    for relative, expected in manifest["sources"].items():
        prefix, _, name = relative.partition("/")
        directory = {"gate": sources["intent"], "alternatives": sources["promptfoo"]}.get(prefix)
        source = directory / name if directory else ROOT / relative
        if digest(source) != expected:
            parser.error(f"source drift: {relative}")
    with args.output.open("x") as out:
        for round_id, seed in enumerate((271828, 271829), 1):
            order = inputs.copy()
            random.Random(seed).shuffle(order)
            for i, packet in enumerate(order):
                for j in range(3):
                    arm = ARMS[(i + j + round_id - 1) % 3]
                    row = measure(sandbox(arm, sources[arm], packet, config))
                    row.update(arm=arm, case=packet.name, round=round_id,
                               packet_sha256=manifest["cases"][packet.name])
                    out.write(json.dumps(row) + "\n")
                    out.flush()


if __name__ == "__main__":
    main()
