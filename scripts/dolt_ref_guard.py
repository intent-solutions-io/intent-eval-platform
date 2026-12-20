#!/usr/bin/env python3
"""Report Dolt data refs on platform repos and whether the Beads remote is publicly readable.

Beads stores task history in Dolt. A `bd dolt push` to a git remote writes
`refs/dolt/data` plus a `__dolt_remote_info__` branch into that repository, and
on a public repository that publishes the whole task store. This script lists
those refs on the umbrella and every member repo in `ecosystem.json`, and can
check that the configured Beads remote refuses an unauthenticated read.

It is report-only by default (exit 0). With `--strict` it exits 1 when any repo
carries a Dolt ref or the Beads remote is readable without credentials, which is
the form the store cutover runbook uses as a gate before the first push.

The Beads remote URL is passed on the command line (for example from
`bd dolt remote list`) and is never stored in this repository. Reports name only
the remote's host, never its path.

Stdlib only. Network access: `git ls-remote` against GitHub, and one HTTPS GET
for a DoltHub remote.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path

UMBRELLA = "intent-solutions-io/intent-eval-platform"
DOLT_REF_PREFIXES = ("refs/dolt/",)
DOLT_BRANCH = "refs/heads/__dolt_remote_info__"
DOLTHUB_REMOTE_HOST = "doltremoteapi.dolthub.com"
DOLTHUB_API = "https://www.dolthub.com/api/v1alpha1/"

LsRemote = Callable[[str], "tuple[int, str]"]
HttpGet = Callable[[str], int]


def platform_repos(manifest: Path) -> list[str]:
    """Return the umbrella plus every member repo named in ecosystem.json."""
    data = json.loads(manifest.read_text())
    repos = [UMBRELLA]
    for entry in data["repos"]:
        name = entry["gh"]
        if name not in repos:
            repos.append(name)
    return repos


def _no_credential_env() -> dict[str, str]:
    env = dict(os.environ)
    env.update({"GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "/bin/false", "SSH_ASKPASS": "/bin/false"})
    return env


def git_ls_remote(url: str) -> tuple[int, str]:
    """Run an anonymous `git ls-remote` (no credential helper, no prompt)."""
    proc = subprocess.run(
        ["git", "-c", "credential.helper=", "ls-remote", url],
        capture_output=True,
        text=True,
        env=_no_credential_env(),
        timeout=60,
        check=False,
    )
    return proc.returncode, proc.stdout


def http_get_status(url: str) -> int:
    """Return the HTTP status of an unauthenticated GET, 0 on a network failure."""
    request = urllib.request.Request(url, headers={"User-Agent": "dolt-ref-guard"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status
    except urllib.error.HTTPError as err:
        return err.code
    except (urllib.error.URLError, TimeoutError):
        return 0


def dolt_refs(ls_remote_output: str) -> list[str]:
    """Pick Dolt refs out of `git ls-remote` output."""
    found = []
    for line in ls_remote_output.splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        ref = parts[1]
        if ref.startswith(DOLT_REF_PREFIXES) or ref == DOLT_BRANCH:
            found.append(ref)
    return sorted(found)


def scan_repo(repo: str, ls_remote: LsRemote) -> dict:
    code, out = ls_remote(f"https://github.com/{repo}.git")
    if code != 0:
        # Unreadable is not clean: the check cannot say the refs are gone.
        return {"repo": repo, "status": "unverified", "dolt_refs": []}
    refs = dolt_refs(out)
    return {"repo": repo, "status": "dolt-refs-present" if refs else "clean", "dolt_refs": refs}


def check_remote(remote_url: str, http_get: HttpGet, ls_remote: LsRemote) -> dict:
    """Try to read the Beads remote without credentials."""
    parsed = urllib.parse.urlparse(remote_url)
    host = parsed.hostname or ""
    if host == DOLTHUB_REMOTE_HOST:
        path = parsed.path.strip("/")
        if path.count("/") != 1:
            return {"host": host, "status": "unverified", "detail": "unrecognised DoltHub remote path"}
        status = http_get(DOLTHUB_API + path)
        if status == 200:
            return {"host": host, "status": "publicly-readable", "detail": "DoltHub API returned 200 without credentials"}
        if status == 0:
            return {"host": host, "status": "unverified", "detail": "DoltHub API unreachable"}
        return {"host": host, "status": "refused", "detail": f"DoltHub API returned {status} without credentials"}
    code, _ = ls_remote(remote_url)
    if code == 0:
        return {"host": host, "status": "publicly-readable", "detail": "anonymous git ls-remote succeeded"}
    return {"host": host, "status": "refused", "detail": "anonymous git ls-remote failed"}


def build_report(repos: list[str], remote_url: str | None, ls_remote: LsRemote, http_get: HttpGet) -> dict:
    results = [scan_repo(repo, ls_remote) for repo in repos]
    remote = check_remote(remote_url, http_get, ls_remote) if remote_url else {"status": "not-checked"}
    findings = [f"{r['repo']}: {r['status']}" for r in results if r["status"] != "clean"]
    if remote["status"] != "refused":
        findings.append(f"beads remote: {remote['status']}")
    return {
        "schema": "iep-dolt-ref-guard/v1",
        "repos": results,
        "beads_remote": remote,
        "findings": findings,
        "pass": not findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--manifest", type=Path, default=Path(__file__).resolve().parent.parent / "ecosystem.json")
    parser.add_argument("--beads-remote", help="Beads Dolt remote URL to probe without credentials")
    parser.add_argument("--strict", action="store_true", help="exit 1 on any finding, including an unchecked remote")
    args = parser.parse_args(argv)

    report = build_report(platform_repos(args.manifest), args.beads_remote, git_ls_remote, http_get_status)
    json.dump(report, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 1 if args.strict and not report["pass"] else 0


if __name__ == "__main__":
    sys.exit(main())
