"""Keep independent member checkouts outside the umbrella Git index."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


def git(root, *args):
    return subprocess.check_output(["git", "-C", root, *args])


def boundary_errors(root, members):
    paths = git(root, "ls-files", "-z").split(b"\0")
    return [os.fsdecode(path) for path in paths if os.fsdecode(path.split(b"/", 1)[0]) in members]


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

    def test_forced_member_and_gitlink_are_visible_in_index(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            git(root, "init", "-q")
            (root / "member").mkdir()
            (root / "member/forced.txt").write_text("fixture")
            (root / ".gitignore").write_text("/member/\n/other/\n")
            (root / "local-link").symlink_to(".gitignore")
            git(root, "add", ".gitignore", "local-link")
            git(root, "-c", "user.name=fixture", "-c", "user.email=fixture@example.org",
                "commit", "-qm", "fixture")
            git(root, "add", "-f", "member/forced.txt")
            (root / "member/forced.txt").unlink()
            commit = git(root, "rev-parse", "HEAD").decode().strip()
            git(root, "update-index", "--add", "--cacheinfo", f"160000,{commit},other")
            self.assertEqual(boundary_errors(root, {"member", "other"}), ["member/forced.txt", "other"])
