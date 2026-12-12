#!/usr/bin/env python3
"""Fail when a signing tool or action in a GitHub Actions workflow is not pinned.

The platform's evidence is only as trustworthy as the toolchain that signs and
verifies it. A movable action tag (``@v3``) or an installer that picks its own
cosign version lets that toolchain change without review.

Policy, applied to every step and reusable-workflow job:

1. A signing action is pinned to a full 40-character commit SHA. Signing
   actions are anything under ``sigstore/`` or ``slsa-framework/``, and the
   ``actions/attest*`` family.
2. ``sigstore/cosign-installer`` sets ``with.cosign-release`` to an exact
   ``vMAJOR.MINOR.PATCH`` version.

Usage:
    python3 scripts/signing_pins.py --path .          # this checkout
    python3 scripts/signing_pins.py --members         # every member repo's main

``--members`` reads the repo list from ecosystem.json and fetches workflows from
the GitHub API (set GITHUB_TOKEN to raise the rate limit). Exit 0 when clean,
1 on any finding, 2 on a fetch or parse error.
"""

import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SHA = re.compile(r"^[0-9a-f]{40}$")
EXACT_VERSION = re.compile(r"^v\d+\.\d+\.\d+$")
SIGNING_PREFIXES = ("sigstore/", "slsa-framework/", "actions/attest")


def is_signing(action):
    return action.startswith(SIGNING_PREFIXES)


def check_node(node, where):
    """Return findings for one step or job node."""
    uses = node.get("uses")
    if not isinstance(uses, str) or uses.startswith(("./", "docker://")):
        return []
    raw_action, _, ref = uses.partition("@")
    # GitHub resolves owner and repository names case-insensitively, so
    # compare a lower-cased copy; the ref is kept exactly as written.
    action = raw_action.lower()
    if not is_signing(action):
        return []
    findings = []
    if not SHA.match(ref):
        findings.append(f"{where}: {raw_action} is pinned to '{ref}', not a commit SHA")
    if action == "sigstore/cosign-installer":
        release = (node.get("with") or {}).get("cosign-release")
        if not isinstance(release, str) or not EXACT_VERSION.match(release):
            findings.append(
                f"{where}: sigstore/cosign-installer has no exact cosign-release "
                f"(got {release!r})"
            )
    return findings


def check_workflow(text, label):
    """Return findings for one workflow file's text."""
    doc = yaml.safe_load(text) or {}
    findings = []
    for job_id, job in (doc.get("jobs") or {}).items():
        if not isinstance(job, dict):
            continue
        findings += check_node(job, f"{label} job {job_id}")
        for index, step in enumerate(job.get("steps") or []):
            if isinstance(step, dict):
                name = step.get("name") or f"step {index + 1}"
                findings += check_node(step, f"{label} job {job_id} / {name}")
    return findings


def local_workflows(root):
    folder = Path(root) / ".github" / "workflows"
    for path in sorted(folder.glob("*.y*ml")):
        yield f"{path.relative_to(root)}", path.read_text(encoding="utf-8")


def fetch(url):
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def member_workflows(manifest):
    repos = json.loads(Path(manifest).read_text(encoding="utf-8"))["repos"]
    for repo in repos:
        slug = repo["gh"]
        listing = json.loads(
            fetch(f"https://api.github.com/repos/{slug}/contents/.github/workflows?ref=main")
        )
        for entry in sorted(listing, key=lambda item: item["name"]):
            if entry["type"] == "file" and entry["name"].endswith((".yml", ".yaml")):
                yield f"{slug}:{entry['path']}", fetch(entry["download_url"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--path", help="scan .github/workflows under this checkout")
    source.add_argument("--members", action="store_true", help="scan every member repo's main")
    parser.add_argument("--manifest", default=str(ROOT / "ecosystem.json"))
    args = parser.parse_args(argv)

    findings = []
    scanned = 0
    if args.path and not Path(args.path).is_dir():
        print(f"signing-pins: {args.path} is not a directory", file=sys.stderr)
        return 2
    try:
        workflows = local_workflows(args.path) if args.path else member_workflows(args.manifest)
        for label, text in workflows:
            scanned += 1
            findings += check_workflow(text, label)
    except (OSError, ValueError, KeyError, yaml.YAMLError) as error:
        print(f"signing-pins: could not scan workflows: {error}", file=sys.stderr)
        return 2

    if args.members and scanned == 0:
        print("signing-pins: no member workflows were read", file=sys.stderr)
        return 2
    for finding in findings:
        print(f"::error::{finding}")
    print(f"signing-pins: {scanned} workflows scanned, {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
