#!/usr/bin/env python3
"""Build a Brain lesson proposal, or refuse it, before anything leaves this box.

A lesson is a verified engineering finding proposed to the governed Brain
through ``brain_capture``. This script is the deterministic gate in front of
that call. It reads a lesson spec (JSON), checks it, and prints the
``brain_capture`` arguments: a title, the content with a fixed header, and the
``filePaths`` and ``subjects`` lists. It never calls the Brain or a model.

``subjects`` are not tags. ``brain_capture`` treats each one as a supersession
key: a promoted memory supersedes older memories that declare the same
subject. Leave ``subjects`` empty unless the lesson is the current source of
truth for that key. Each subject must be a lowercase dot or hyphen slug of at
most 96 characters, and a lesson may declare at most 8.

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

``--screen-text`` applies the same text screens (partner name, credential
shape, home path, IPv4) to text read from stdin, for callers that send
something other than a lesson to the Brain, such as a search query. It prints
nothing to stdout and never echoes the text.

Usage:
    python3 scripts/lesson_proposal.py SPEC.json [--verify-tracked]
        [--members-root DIR] [--partner-pattern-file FILE]
    python3 scripts/lesson_proposal.py --screen-text [--label NAME]
        [--members-root DIR] [--partner-pattern-file FILE] < TEXT

Exit 0 with the proposal as JSON on stdout (nothing, for ``--screen-text``);
1 with one finding per line on stderr; 2 on unreadable input or a missing
partner pattern (fail closed).
"""

import argparse
import fnmatch
import json
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlparse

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
LIST_FIELDS = ("source_refs", "file_paths", "subjects", "supersedes")
SUBJECT = re.compile(r"^[a-z0-9]+(?:[.-][a-z0-9]+)*$")
MAX_SUBJECTS = 8
MAX_SUBJECT_LENGTH = 96

SHA = re.compile(r"^[0-9a-f]{40}$")
SUSPECT_SHAPES = (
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
                prefixes = ["/".join(parts[:i]) for i in range(1, len(parts) + 1)]
                stems = {stem, stem.replace("**/", "")}
                if any(fnmatch.fnmatchcase(p, s) for p in prefixes for s in stems):
                    return pattern
            elif stem in parts:
                return pattern
        elif fnmatch.fnmatchcase(path, pattern) or fnmatch.fnmatchcase(name, pattern) or "**/" in pattern and fnmatch.fnmatchcase(path, pattern.replace("**/", "")):
            return pattern
    return None


DRIVE = re.compile(r"^[A-Za-z]:")


def normalize(path: str):
    """Return (repo-relative POSIX path, None) or (None, finding)."""
    if not path or path.startswith(("/", "~")) or DRIVE.match(path):
        return None, f"path {path!r} must be repo-relative"
    if "\\" in path:
        return None, f"path {path!r} must be a POSIX path inside the repo"
    clean = posixpath.normpath(path)
    if clean in (".", "") or clean == ".." or clean.startswith("../"):
        return None, f"path {path!r} must be a POSIX path inside the repo"
    return clean, None


def path_findings(path: str, patterns: list) -> list:
    clean, problem = normalize(path)
    if problem:
        return [problem]
    hit = excluded_by(clean, patterns)
    return [f"path {path!r} is excluded by {hit!r}"] if hit else []


GITHUB_FILE = re.compile(r"^/[^/]+/[^/]+/(?:blob|raw|tree)/[^/]+/(.+)$")
RAW_FILE = re.compile(r"^/[^/]+/[^/]+/[^/]+/(.+)$")


def ref_paths(ref: str) -> list:
    """Paths named by a source ref, as (path, from_url) pairs.

    PR and issue refs carry no path. GitHub blob, raw and tree URLs name a
    repository file, so their path is screened like a bare path (but not
    checked against the commit, because the URL names its own revision).
    """
    if DRIVE.match(ref) or "\\" in ref:
        return [(ref, False)]
    if re.match(r"^[a-z][a-z0-9+.-]*://", ref, re.IGNORECASE):
        url = urlparse(ref)
        host = (url.hostname or "").lower()
        pattern = GITHUB_FILE if host == "github.com" else RAW_FILE if host == "raw.githubusercontent.com" else None
        match = pattern.match(url.path) if pattern else None
        return [(unquote(match.group(1)), True)] if match else []
    if re.match(r"^[\w.-]+/[\w.-]+#\d+$", ref) or ref.startswith("#"):
        return []
    path = re.sub(r":\d+(?:-\d+)?$", "", ref.split("#", 1)[0])
    return [(path, False)]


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
    for kind, shape in SUSPECT_SHAPES:
        if shape.search(value):
            findings.append(f"{field}: contains a {kind}")
    if HOME_PATH.search(value):
        findings.append(f"{field}: contains a local home path")
    if IPV4.search(value):
        findings.append(f"{field}: contains an IPv4 address")
    return findings


MAX_SCREEN_TEXT = 4000
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def screen_text(label: str, value: str, partners) -> list:
    """Findings for free text that is about to leave this machine."""
    if not value.strip():
        return [f"{label}: empty"]
    if len(value) > MAX_SCREEN_TEXT:
        return [f"{label}: longer than {MAX_SCREEN_TEXT} characters"]
    findings = text_findings(label, value, partners)
    if CONTROL.search(value):
        findings.append(f"{label}: contains a control character")
    return findings


def tracked(checkout: Path, commit: str, path: str) -> bool:
    # Inherited GIT_DIR, GIT_WORK_TREE and friends would override -C.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    result = subprocess.run(
        ["git", "-C", str(checkout), "cat-file", "-e", f"{commit}:{path}"],
        capture_output=True, check=False, env=env)
    return result.returncode == 0


def as_list(value) -> list:
    if value is None:
        return []
    return [value] if isinstance(value, str) else list(value)


def check(spec: dict, partners, root: Path, members_root=None, verify_tracked=False) -> list:
    findings = []
    for field in dict.fromkeys(REQUIRED + OPTIONAL_TEXT + LIST_FIELDS):
        value = spec.get(field)
        allowed_list = field in LIST_FIELDS
        if value is None:
            if field in REQUIRED:
                findings.append(f"{field}: required")
            continue
        items = value if (allowed_list and isinstance(value, list)) else [value]
        if not all(isinstance(item, str) for item in items):
            kind = "text or a list of text" if allowed_list else "text"
            findings.append(f"{field}: must be {kind}")
        elif field in REQUIRED and not any(item.strip() for item in items):
            findings.append(f"{field}: required")
    repos = known_repos(root)
    repo = spec.get("repo", "")
    if isinstance(repo, str) and repo and repo not in repos:
        findings.append(f"repo: {repo!r} is not the umbrella or a platform member")
    commit = spec.get("commit", "")
    if isinstance(commit, str) and commit and not SHA.fullmatch(commit):
        findings.append("commit: must be a full 40-character lowercase SHA")
    if findings:
        return findings

    patterns = load_exclusions(root, repo)
    cited = [(path, False) for path in as_list(spec.get("file_paths"))]
    for ref in as_list(spec.get("source_refs")):
        cited.extend(ref_paths(ref))
    at_commit = []
    for path, from_url in dict.fromkeys(cited):
        problems = path_findings(path, patterns)
        findings.extend(problems)
        if not problems and not from_url:
            at_commit.append(normalize(path)[0])

    subjects = as_list(spec.get("subjects"))
    if len(subjects) > MAX_SUBJECTS:
        findings.append(f"subjects: at most {MAX_SUBJECTS} supersession keys")
    for subject in subjects:
        if len(subject) > MAX_SUBJECT_LENGTH or not SUBJECT.fullmatch(subject):
            findings.append(f"subjects: {subject!r} is not a lowercase dot or hyphen slug of at most "
                            f"{MAX_SUBJECT_LENGTH} characters")

    for field in REQUIRED + OPTIONAL_TEXT + ("file_paths", "subjects"):
        for value in as_list(spec.get(field)):
            findings.extend(text_findings(field, str(value), partners))

    if verify_tracked and not findings:
        checkout = Path(members_root or root) / repos[repo] if repo != UMBRELLA else root
        for path in dict.fromkeys(at_commit):
            if not tracked(checkout, commit, path):
                findings.append(f"path {path!r} is not tracked in {repo} at {commit[:12]}")
    return findings


def render(spec: dict) -> dict:
    lines = []
    for key, label in HEADER_FIELDS:
        value = as_list(spec.get(key))
        text = "; ".join(" ".join(item.split()) for item in value)
        lines.append(f"{label}: {text or 'none'}")
    content = "\n".join(lines) + "\n\n" + spec["lesson"].strip() + "\n"
    # Subjects are supersession keys: pass through only what the author declared.
    subjects = list(dict.fromkeys(as_list(spec.get("subjects"))))
    return {
        "title": spec["title"],
        "content": content,
        "filePaths": as_list(spec.get("file_paths")),
        "subjects": subjects,
    }


def screen_main(args) -> int:
    if args.spec is not None or args.verify_tracked:
        print("lesson-proposal: --screen-text takes its text from stdin and no spec", file=sys.stderr)
        return 2
    if not re.fullmatch(r"[a-z][a-z0-9 _-]{0,31}", args.label):
        print("lesson-proposal: --label must be a short lowercase name", file=sys.stderr)
        return 2
    try:
        value = sys.stdin.read()
        partners = partner_pattern(args, ROOT)
        if partners is None:
            print("lesson-proposal: no partner-name pattern found; refusing (fail closed)", file=sys.stderr)
            return 2
        findings = screen_text(args.label, value, partners)
    except (OSError, ValueError, KeyError, re.error) as error:
        print(f"lesson-proposal: configuration error: {error}; refusing (fail closed)", file=sys.stderr)
        return 2
    for finding in findings:
        print(f"lesson-proposal: REFUSE {finding}", file=sys.stderr)
    return 1 if findings else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("spec", nargs="?", help="lesson spec JSON file, or - for stdin")
    parser.add_argument("--screen-text", action="store_true",
                        help="screen text from stdin with the lesson text screens; print nothing to stdout")
    parser.add_argument("--label", default="text",
                        help="name used for the screened text in findings (default: text)")
    parser.add_argument("--verify-tracked", action="store_true",
                        help="require every cited path to exist in the repo at the commit")
    parser.add_argument("--members-root", help="directory holding the member checkouts")
    parser.add_argument("--partner-pattern-file",
                        help="regex file; default reads the Lab partner-name guard")
    args = parser.parse_args(argv)
    if args.screen_text:
        return screen_main(args)
    if args.spec is None:
        parser.error("a lesson spec is required unless --screen-text is given")
    try:
        raw = sys.stdin.read() if args.spec == "-" else Path(args.spec).read_text(encoding="utf-8")
        spec = json.loads(raw)
        if not isinstance(spec, dict):
            raise TypeError("spec must be a JSON object")
    except (OSError, ValueError, TypeError) as error:
        print(f"lesson-proposal: unreadable spec: {error}", file=sys.stderr)
        return 2
    try:
        partners = partner_pattern(args, ROOT)
        if partners is None:
            print("lesson-proposal: no partner-name pattern found; refusing (fail closed)", file=sys.stderr)
            return 2
        findings = check(spec, partners, ROOT, args.members_root, args.verify_tracked)
    except (OSError, ValueError, KeyError, re.error) as error:
        print(f"lesson-proposal: configuration error: {error}; refusing (fail closed)", file=sys.stderr)
        return 2
    if findings:
        for finding in findings:
            print(f"lesson-proposal: REFUSE {finding}", file=sys.stderr)
        return 1
    json.dump(render(spec), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
