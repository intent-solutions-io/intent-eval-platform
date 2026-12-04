"""Keep independent member checkouts outside the umbrella Git index."""

import json
import os
import posixpath
import subprocess
import tempfile
import unittest
from pathlib import Path


def git(root, *args):
    return subprocess.check_output(["git", "-C", root, *args])


def boundary_errors(root, members):
    errors = []
    for record in git(root, "ls-files", "--stage", "-z").split(b"\0"):
        if not record:
            continue
        metadata, name = record.split(b"\t", 1)
        path = os.fsdecode(name)
        mode, blob, _stage = metadata.split()
        if path.split("/", 1)[0] in members:
            errors.append(f"{path}: member checkout is in the umbrella index")
        elif mode == b"120000":
            target = os.fsdecode(git(root, "cat-file", "blob", blob))
            resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
            if (posixpath.isabs(resolved) or resolved.split("/", 1)[0] in members | {".."}):
                errors.append(f"{path}: symlink leaves the umbrella or enters a member checkout")
    return errors


class CheckoutBoundaries(unittest.TestCase):
    def test_current_index(self):
        root = Path(__file__).resolve().parents[1]
        repos = json.loads((root / "ecosystem.json").read_text())["repos"]
        members = {name for repo in repos for name in
                   (repo["gh"].split("/")[-1], repo.get("checkout_dir", repo["name"]))}
        for name in sorted(members):
            with self.subTest(member=name):
                git(root, "check-ignore", "--no-index", "--quiet", "--", name + "/example")
        self.assertEqual(boundary_errors(root, members), [])

    def test_staged_contents_and_link_targets(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            git(root, "init", "-q")
            (root / "member").mkdir()
            (root / "member/forced.txt").write_text("fixture")
            (root / ".gitignore").write_text("/member/\n")
            (root / "docs").mkdir()
            for name, target in [("local", "../.gitignore"), ("external", "../../another-project"),
                                 ("member-link", "../member/source")]:
                (root / "docs" / name).symlink_to(target)
            git(root, "add", ".")
            git(root, "add", "-f", "member/forced.txt")
            # The index remains the source of truth if the working tree changes.
            (root / "docs/external").unlink()
            (root / "docs/external").symlink_to("../.gitignore")
            self.assertEqual([error.split(":")[0] for error in boundary_errors(root, {"member"})],
                             ["docs/external", "docs/member-link", "member/forced.txt"])
