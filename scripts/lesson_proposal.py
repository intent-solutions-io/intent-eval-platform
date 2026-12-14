#!/usr/bin/env python3
"""Build a Brain lesson proposal, or refuse it, before anything leaves this box.

A lesson is a verified engineering finding proposed to the governed Brain
through ``brain_capture``. This script is the deterministic gate in front of
that call. It reads a lesson spec (JSON), checks it, and prints the
``brain_capture`` arguments: a title, the content with a fixed header, and the
``filePaths`` and ``subjects`` lists. It never calls the Brain or a model.

The header follows the intent-os content-header contract (repo, commit,
source refs, problem, verified cause, fix, tests, applicable policy, scope,
limitations, supersedes), so revision and provenance travel in the content
until the capture schema carries them natively.

A proposal is refused when:

- the repo is not the umbrella or a member listed in ``ecosystem.json``;
- the commit is not a full 40-character SHA;
- a required field is empty;
- a cited path is absolute, escapes the repo, or matches
  ``lesson-exclusions.json`` (common entries plus the repo's own);
- with ``--verify-tracked``, a cited path does not exist in the repo at that
  commit, which also rules out every git-ignored, private local file;
- any text contains a partner name (pattern from the Lab partner-name guard,
  or ``--partner-pattern-file``), a credential-shaped string, a local home
  path, or an IPv4 address.

Usage:
    python3 scripts/lesson_proposal.py SPEC.json [--verify-tracked]
        [--members-root DIR] [--partner-pattern-file FILE]

Exit 0 with the proposal as JSON on stdout; 1 with one finding per line on
stderr; 2 on unreadable input or a missing partner pattern (fail closed).
"""

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
UMBRELLA = "intent-eval-platform"
LAB_GUARD = Path(".github/workflows/partner-name-guard.yml")

HEADER_FIELDS = (
    ("repo", "Repo"),
    ("commit", "Commit"),
    ("source_refs", "Source refs"),
    ("problem", "Problem"),
    ("verified_cause", "Verified cause"),
    ("fix", "Fix"),
    ("tests", "Tests"),
    ("applicable_policy", "Applicable policy"),
    ("scope", "Scope"),
    ("limitations", "Limitations"),
    ("supersedes", "Supersedes"),
)
REQUIRED = ("title", "repo", "commit", "source_refs", "problem", "verified_cause",
            "fix", "tests", "scope", "lesson")
OPTIONAL_TEXT = ("applicable_policy", "limitations", "supersedes")

SHA = re.compile(r"^[0-9a-f]{40}$")
SECRET_PATTERNS = (
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("API key", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{16,}")),
    ("AWS key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("npm token", re.compile(r"\bnpm_[A-Za-z0-9]{30,}")),
    ("age secret key", re.compile(r"AGE-SECRET-KEY-1[0-9A-Z]{20,}")),
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("bearer credential", re.compile(r"(?i)\b(?:authorization|bearer)\s*[:=]?\s*[A-Za-z0-9._~+/-]{24,}")),
)
HOME_PATH = re.compile(r"(?:/home/|/Users/|C:\\Users\\)[A-Za-z0-9._-]+")
IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
PATTERN_LINE = re.compile(r"""^\s*PATTERN='([^']+)'\s*$""", re.MULTILINE)


def known_repos(root: Path) -> dict:
    """Map repo name -> checkout dir relative to the members root."""
    manifest = json.loads((root / "ecosystem.json").read_text(encoding="utf-8"))
    repos = {UMBRELLA: "."}
    for entry in manifest["repos"]:
        repos[entry["name"]] = entry.get("checkout_dir") or entry["name"]
    return repos


def load_exclusions(root: Path, repo: str) -> list:
    config = json.loads((root / "lesson-exclusions.json").read_text(encoding="utf-8"))
    if config.get("schema") != "iep/lesson-exclusions/v1":
        raise ValueError("lesson-exclusions.json has an unknown schema")
    return list(config["common"]) + list(config["repos"].get(repo, []))


def excluded_by(path: str, patterns: list):
    """Return the first exclusion that matches a repo-relative POSIX path."""
    parts = PurePosixPath(path).parts
    name = parts[-1] if parts else path
    for pattern in patterns:
        if pattern.endswith("/"):
            stem = pattern.rstrip("/")
            if "/" in stem or "*" in stem:
                # Anchored at the repo root, as in .gitignore; "**/" may match no directory.
                prefixes = ["/".join(parts[:i]) for i in range(1, len(parts))]
                stems = {stem, stem.replace("**/", "")}
                if any(fnmatch.fnmatchcase(p, s) for p in prefixes for s in stems):
                    return pattern
            elif stem in parts[:-1] or stem == path:
                return pattern
        elif fnmatch.fnmatchcase(path, pattern) or fnmatch.fnmatchcase(name, pattern) or "**/" in pattern and fnmatch.fnmatchcase(path, pattern.replace("**/", "")):
            return pattern
    return None


def path_findings(path: str, patterns: list) -> list:
    if not path or path.startswith(("/", "~")) or re.match(r"^[A-Za-z]:[\\/]", path):
        return [f"path {path!r} must be repo-relative"]
    if "\\" in path or ".." in PurePosixPath(path).parts:
        return [f"path {path!r} must be a POSIX path inside the repo"]
    hit = excluded_by(path, patterns)
    return [f"path {path!r} is excluded by {hit!r}"] if hit else []


def ref_paths(ref: str) -> list:
    """Repo-relative paths named by a source ref (URLs and bare #N refs carry none)."""
    if re.match(r"^[a-z]+://", ref) or re.match(r"^[\w.-]+/[\w.-]+#\d+$", ref) or ref.startswith("#"):
        return []
    return [ref.split("#", 1)[0].split(":", 1)[0]]


def partner_pattern(args, root: Path):
    if args.partner_pattern_file:
        text = Path(args.partner_pattern_file).read_text(encoding="utf-8").strip()
        return re.compile(text, re.IGNORECASE) if text else None
    lab = Path(args.members_root or root) / known_repos(root)["intent-eval-lab"] / LAB_GUARD
    if not lab.is_file():
        return None
    match = PATTERN_LINE.search(lab.read_text(encoding="utf-8"))
    return re.compile(match.group(1), re.IGNORECASE) if match else None


def text_findings(field: str, value: str, partners) -> list:
    findings = []
    if partners.search(value):
        findings.append(f"{field}: contains a partner name")
    for label, pattern in SECRET_PATTERNS:
        if pattern.search(value):
            findings.append(f"{field}: contains a {label}")
    if HOME_PATH.search(value):
        findings.append(f"{field}: contains a local home path")
    if IPV4.search(value):
        findings.append(f"{field}: contains an IPv4 address")
    return findings


def tracked(checkout: Path, commit: str, path: str) -> bool:
    result = subprocess.run(
        ["git", "-C", str(checkout), "cat-file", "-e", f"{commit}:{path}"],
        capture_output=True, check=False)
    return result.returncode == 0


def as_list(value) -> list:
    if value is None:
        return []
    return [value] if isinstance(value, str) else list(value)


def check(spec: dict, partners, root: Path, members_root=None, verify_tracked=False) -> list:
    findings = []
    for field in REQUIRED:
        value = spec.get(field)
        if value is None or (isinstance(value, (str, list)) and not value):
            findings.append(f"{field}: required")
    repos = known_repos(root)
    repo = spec.get("repo", "")
    if repo and repo not in repos:
        findings.append(f"repo: {repo!r} is not the umbrella or a platform member")
    commit = spec.get("commit", "")
    if commit and not SHA.match(commit):
        findings.append("commit: must be a full 40-character lowercase SHA")
    if findings:
        return findings

    patterns = load_exclusions(root, repo)
    cited = as_list(spec.get("file_paths"))
    for ref in as_list(spec.get("source_refs")):
        cited.extend(ref_paths(ref))
    for path in dict.fromkeys(cited):
        findings.extend(path_findings(path, patterns))

    for field in REQUIRED + OPTIONAL_TEXT + ("file_paths", "subjects"):
        for value in as_list(spec.get(field)):
            findings.extend(text_findings(field, str(value), partners))

    if verify_tracked and not findings:
        checkout = Path(members_root or root) / repos[repo] if repo != UMBRELLA else root
        for path in dict.fromkeys(cited):
            if not tracked(checkout, commit, path):
                findings.append(f"path {path!r} is not tracked in {repo} at {commit[:12]}")
    return findings


def render(spec: dict) -> dict:
    lines = []
    for key, label in HEADER_FIELDS:
        value = as_list(spec.get(key))
        lines.append(f"{label}: {'; '.join(value) if value else 'none'}")
    content = "\n".join(lines) + "\n\n" + spec["lesson"].strip() + "\n"
    subjects = list(dict.fromkeys([spec["repo"], *as_list(spec.get("subjects"))]))
    return {
        "title": spec["title"],
        "content": content,
        "filePaths": as_list(spec.get("file_paths")),
        "subjects": subjects,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("spec", help="lesson spec JSON file, or - for stdin")
    parser.add_argument("--verify-tracked", action="store_true",
                        help="require every cited path to exist in the repo at the commit")
    parser.add_argument("--members-root", help="directory holding the member checkouts")
    parser.add_argument("--partner-pattern-file",
                        help="regex file; default reads the Lab partner-name guard")
    args = parser.parse_args(argv)
    try:
        raw = sys.stdin.read() if args.spec == "-" else Path(args.spec).read_text(encoding="utf-8")
        spec = json.loads(raw)
        if not isinstance(spec, dict):
            raise TypeError("spec must be a JSON object")
    except (OSError, ValueError, TypeError) as error:
        print(f"lesson-proposal: unreadable spec: {error}", file=sys.stderr)
        return 2
    partners = partner_pattern(args, ROOT)
    if partners is None:
        print("lesson-proposal: no partner-name pattern found; refusing (fail closed)", file=sys.stderr)
        return 2
    findings = check(spec, partners, ROOT, args.members_root, args.verify_tracked)
    if findings:
        for finding in findings:
            print(f"lesson-proposal: REFUSE {finding}", file=sys.stderr)
        return 1
    json.dump(render(spec), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
