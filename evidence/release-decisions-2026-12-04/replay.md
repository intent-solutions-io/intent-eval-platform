# Reproduce the release decisions

Use a separate x86-64 Linux environment and record the Git revision you check out. The original host had eight logical AMD EPYC CPUs, Linux 6.8.0-147-generic, bubblewrap 0.9.0, GNU time, Python 3.12.3, uv 0.9.8, Node 22.23.1 and npm 12.0.1. The runner invokes tools under /usr inside isolated namespaces. Install system Python 3.12 and Node under /usr, GNU time at /usr/bin/time, and bubblewrap with working unprivileged user namespaces. Use a fresh checkout and install the locked dependencies before scoring.

```sh
git clone https://github.com/intent-solutions-io/intent-eval-platform.git
cd intent-eval-platform
git rev-parse HEAD
cd evidence/release-decisions-2026-12-04
python3 -B verify.py
sh gate/setup.sh
sh gate/preflight.sh
UV_NO_MANAGED_PYTHON=1 UV_PYTHON_DOWNLOADS=never sh alternatives/setup.sh
test "$(readlink -f alternatives/.venv/bin/python)" = "$(readlink -f /usr/bin/python3.12)"
bwrap --unshare-all --ro-bind / / -- /usr/bin/time -q /usr/bin/true
python3 -B run.py external.jsonl
python3 -B verify.py --score external.jsonl
```

The first verification checks the published inputs, sources, original raw records and scorecard. The second compares the replayed verdict, exit status and packet hash for every observation. The interpreter check confirms the virtual environment resolves inside the mounted system tree. The bubblewrap preflight exposes host namespace and GNU time diagnostics directly. An early sandbox launch failure can lose the final stderr line in the frozen recorder. Preserve terminal output when reporting such a failure. Measurement includes startup, so timings will vary by host. Installations require network access. Scored processes run offline. The runner requires a fresh output path and writes one JSON line after each process exits. Preserve a partial output if interrupted and identify it as incomplete.

For an outside reproduction, return the machine-generated JSONL, tested Git revision, host and tool versions, and an attestation that you had no role in designing these cases, configuring the arms or producing the original results. State whether the verifier passed and include any failures. The protocol accepts a complete first round (72 observations) or both rounds (144). File the return on the [benchmark pull request](https://github.com/intent-solutions-io/intent-eval-platform/pull/43) or supply it directly to the study organizer.
